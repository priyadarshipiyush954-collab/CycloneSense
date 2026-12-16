"""Pinned retrospective input and capped GDACS event search. No advisory inference."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import re
import time
from urllib.parse import urlsplit

import httpx

MAX = 2_000_000
PIN = "aca23d8217aec30f4fe404adb18e843701a779ea90fb71b55ca9264992fe3a89"
GDACS = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"


class Reject(ValueError):
    """Only internal reason codes may be passed here."""


def utc():
    return datetime.now(timezone.utc)


def timestamp(raw, historical=False):
    if raw is None and not historical:
        return None
    if not isinstance(raw,str) or not re.match(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d", raw):
        raise Reject("invalid_timestamp")
    try:
        value = datetime.fromisoformat(raw)
        if value.tzinfo is None:
            if not historical:
                raise Reject("timezone_missing")
            value = value.replace(tzinfo=timezone.utc)  # Pinned archive declares UTC.
        return value.astimezone(timezone.utc)
    except (ValueError,OverflowError):
        raise Reject("invalid_timestamp") from None


def number(value, low, high):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value):
        raise Reject("invalid_number")
    if not low <= value <= high:
        raise Reject("outside_provisional_bounds")
    return float(value)


def wind(value, unit):
    if value is None:
        return None,None
    if isinstance(value,str):
        value = float(value)
    original = number(value,0,math.inf)
    u = (unit or "").strip().lower()
    if u in ("kn","kt","kts","knot","knots"):
        canonical = original
    elif u in ("km/h","kmh","kph"):
        canonical = original / 1.852
    elif u == "m/s":
        canonical = original * 3600 / 1852
    else:
        return original,None
    return original,number(canonical,0,300)


def point(external, name, lat, lon, intensity, unit, **meta):
    if not isinstance(name,str) or not name.strip() or len(name)>200 or not external:
        raise Reject("invalid_identity")
    if unit is not None and (not isinstance(unit,str) or len(unit)>40):
        raise Reject("invalid_units")
    original,kt = wind(intensity,unit)
    return dict(external=external,name=name,lat=number(lat,-90,90),lon=number(lon,-180,180),
                original=original,unit=unit,kt=kt,qc="unknown_unit" if original is not None and kt is None else "provisional",
                **meta)


def historical(data):
    if data["scientificSource"]["sourceClass"] != "historical_best_track" or not data["storms"]:
        raise Reject("invalid_archive")
    for storm in data["storms"]:
        for row in storm["fixes"]:
            observed = timestamp(row["time"],True)
            pressure = row.get("pressure_hpa")
            if pressure is not None:
                pressure = number(pressure,700,1100)
            yield point(storm["id"],storm["name"],row["lat"],row["lon"],row.get("wind_kt"),"kt",
                        basin=storm["basin"],observed=observed,issued=None,modified=None,record=observed.isoformat(),
                        ref="public/demo-storms.json",revision=PIN,averaging="1 minute",pressure=pressure)


def gdacs(data):
    if data.get("type")!="FeatureCollection" or not isinstance(data.get("features"),list):
        raise Reject("invalid_schema")
    for feature in data["features"]:
        props,geo = feature["properties"],feature["geometry"]
        if feature["type"]!="Feature" or props["eventtype"]!="TC":
            raise Reject("invalid_feature")
        if not isinstance(geo.get("coordinates"),list):
            raise Reject("invalid_geometry")
        if geo["type"]!="Point" or props.get("Class","Point_Centroid")!="Point_Centroid":
            if geo["type"] not in ("Point","LineString","MultiLineString","Polygon","MultiPolygon"):
                raise Reject("invalid_geometry")
            continue
        active = str(props.get("iscurrent")).lower()
        if active == "false":
            continue
        if active != "true":
            if "iscurrent" in props or not props.get("todate"):
                raise Reject("unknown_activity")
            if timestamp(props["todate"]) < utc():
                continue
        external = str(props["eventid"])
        if not re.fullmatch("[0-9]{1,12}",external):
            raise Reject("invalid_event")
        lon,lat = geo["coordinates"][:2]
        severity = props.get("severitydata") or {}
        urls = props.get("url") or {}
        link = urlsplit(urls.get("report") or urls.get("details") or GDACS)
        if link.hostname not in ("gdacs.org","www.gdacs.org") or link.scheme not in ("https","http") or link.username:
            raise Reject("invalid_source_reference")
        updated = timestamp(props.get("datemodified"))
        revision = props.get("episodeid")
        if revision is not None and not re.fullmatch("[0-9]{1,12}",str(revision)):
            raise Reject("invalid_revision")
        yield point(external,props.get("eventname") or props.get("name") or "Unnamed system",lat,lon,
                    severity.get("severity"),severity.get("severityunit"),basin=None,observed=None,
                    issued=timestamp(props.get("issued_at")),modified=updated,record="centroid",
                    ref=link._replace(query="",fragment="").geturl(),revision=None if revision is None else str(revision),
                    averaging=None,pressure=None)


def normalize(code, raw):
    if len(raw)>MAX:
        raise Reject("oversize")
    try:
        data = json.loads(raw, parse_constant=lambda _: number(float("nan"),0,0))
        records = list((historical if code=="ibtracs" else gdacs)(data))
        if code=="ibtracs" and sha256(raw).hexdigest()!=PIN:
            raise Reject("archive_checksum")
        unique = {}
        for row in records:
            key = row["external"],row["record"]
            row["digest"] = sha256(json.dumps(row,sort_keys=True,default=str).encode()).hexdigest()
            if key in unique and row != unique[key]:
                raise Reject("conflicting_records")
            unique[key] = row
        return list(unique.values())
    except Reject:
        raise
    except (json.JSONDecodeError, UnicodeError):
        raise Reject("invalid_json") from None
    except (KeyError,TypeError,ValueError,IndexError,AttributeError,OverflowError,RecursionError):
        raise Reject("invalid_schema") from None


def download(client, sleep=time.sleep):
    params = {"eventlist":"TC","alertlevel":"green;orange;red","pagesize":100,
              "fromdate":(utc()-timedelta(days=10)).date().isoformat()}
    for attempt in range(3):
        delay = 2**attempt + random.random()
        try:
            with client.stream("GET",GDACS,params=params,timeout=8,headers={"Accept-Encoding":"identity"}) as response:
                if response.status_code==200:
                    if response.headers.get("content-encoding","identity")!="identity":
                        raise Reject("unsupported_encoding")
                    buf = bytearray()
                    start = time.monotonic()
                    for chunk in response.iter_raw():
                        if time.monotonic()-start>20:
                            raise Reject("provider_timeout")
                        if len(buf)+len(chunk)>MAX:
                            raise Reject("oversize")
                        buf.extend(chunk)
                    return bytes(buf)
                if response.status_code not in (429,500,502,503,504):
                    raise Reject("provider_http")
                reason = "provider_http"
                retry = response.headers.get("retry-after")
                if retry:
                    try:
                        delay = max(delay,float(retry) if retry.isdigit() else (parsedate_to_datetime(retry)-utc()).total_seconds())
                    except (ValueError,TypeError,OverflowError):
                        raise Reject("invalid_retry_after") from None
                    if delay>20:
                        raise Reject("retry_later")
        except httpx.TimeoutException:
            reason = "provider_timeout"
        except httpx.HTTPError:
            reason = "network_error"
        if attempt==2:
            raise Reject(reason)
        sleep(delay)


def fetch(code, path=None):
    if code=="gdacs" and path is None:
        with httpx.Client(follow_redirects=False) as client:
            return download(client)
    if code=="ibtracs" and path is None:
        path = "public/demo-storms.json"
    if code not in ("gdacs-demo","ibtracs") or not path:
        raise Reject("invalid_source")
    with Path(path).open("rb") as file:
        return file.read(MAX+1)
