"""Level 1 WGS84 screening. No exposure or loss model."""
from datetime import datetime, timedelta, timezone
import json
import math
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import text

from . import access, catalog, predictions


class Screen(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    asset_id: UUID
    storm_id: UUID
    kind: Literal["current", "historical", "prediction"]
    prediction_id: UUID | None = None
    radius_km: float = Field(default=250, ge=1, le=2000)


class HazardLayer(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    product: Literal["wind", "rainfall", "surge", "flood", "wave"]
    provider: str
    revision: str
    bounds: tuple[float, float, float, float] | None
    valid_at: AwareDatetime
    resolution_m: float = Field(gt=0)
    units: str
    datum: str | None
    nodata: str
    sha256: str = Field(pattern="^[a-f0-9]{64}$")
    authorization: Literal["synthetic", "pending", "denied"]
    eligible: Literal[False] = False

    crs: Literal["EPSG:4326"] = "EPSG:4326"
    quality: Literal["unknown","rejected","reviewed"] = "unknown"
    expires: AwareDatetime | None = None

    def metadata_ready(self,when):
        units = {"wind":{"kt","m/s"},"rainfall":{"mm"},"wave":{"m"},"surge":{"m"},"flood":{"m"}}
        return bool(self.provider.strip() and self.revision.strip() and self.nodata.strip()
                    and self.quality=="reviewed" and self.units in units[self.product]
                    and self.expires and self.valid_at<=when<self.expires
                    and (self.product not in ("surge","flood") or self.datum)
                    and self.bounds and self.coverage(*self.bounds[:2])=="covered")

    def coverage(self, lon, lat, missing=False):
        if not self.bounds:
            return "unknown"
        w, s, e, n = self.bounds
        if not (-180 <= w <= e <= 180 and -90 <= s <= n <= 90):
            return "unknown"
        if not (w <= lon <= e and s <= lat <= n):
            return "outside"
        return "unknown" if missing else "covered"


def parts(points):
    if not points or len(points) > 400:
        raise HTTPException(422, "track_empty_or_too_long")
    geometries, segments = [], []
    previous = None
    for i, point in enumerate(points):
        lon, lat, when = point["lon"], point["lat"], point["time"]
        if (not isinstance(when, datetime) or when.tzinfo is None or
                not all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= bound
                        for v, bound in ((lon, 180), (lat, 90)))):
            raise HTTPException(422, "invalid_position")
        xy = [lon, lat]
        geometries.append(dict(type="Point", coordinates=xy))
        if previous:
            delta = when - previous
            if delta <= timedelta(0):
                raise HTTPException(422, "ambiguous_chronology")
            prior = geometries[i-1]["coordinates"]
            arc = abs((lon - prior[0] + 180) % 360 - 180)
            if (delta <= timedelta(hours=6) and (arc or lat != prior[1])
                    and not (abs(lat) == 90 and prior[1] == lat)):
                if lat == -prior[1] and (arc == 180 or abs(lat) == 90):
                    raise HTTPException(422, "ambiguous_segment")
                segments.append(dict(type="LineString", coordinates=[prior, xy], end=i))
        previous = when
    return geometries + segments


# Evaluate samples and short segments separately, preferring samples on ties.
GEOMETRIES = """WITH pieces AS (
  SELECT ord, part, ST_SetSRID(ST_GeomFromGeoJSON((part-'end')::text),4326)::geography AS g
  FROM jsonb_array_elements(CAST(:pieces AS jsonb)) WITH ORDINALITY AS p(part,ord)) """


def closest(conn, lon, lat, pieces, radius):
    return conn.execute(text(GEOMETRIES + """
      SELECT ord-1 AS idx, part->>'end' AS segment_end,
        ST_Distance(site,g,true)/1000 AS km, ST_DWithin(site,g,:radius*1000,true) AS inside
      FROM pieces CROSS JOIN (SELECT ST_SetSRID(ST_MakePoint(:lon,:lat),4326)::geography AS site) s
      ORDER BY km,ord LIMIT 1"""), dict(lon=lon, lat=lat, pieces=json.dumps(pieces), radius=radius)).mappings().one()


def track(conn, ctx, storm, kind, prediction_id):
    source = catalog.storm(conn, storm)
    if access.cognito() and (source.code != "synthetic" or source.classification != "synthetic" or kind != "historical"):
        raise HTTPException(403, "synthetic_only")
    if (kind == "prediction") != bool(prediction_id):
        raise HTTPException(422, "prediction_selection_required")
    health = next(h for h in catalog.health(conn) if h.code == source.code)
    snapshot = health.snapshot_id
    info = dict(source=source.code, storm=source.name, classification=source.classification,
                feed=health.state, retrieved=health.last_success, deadline=health.deadline)
    if prediction_id:
        pred = predictions.one(conn, "model_predictions", prediction_id, ctx)
        if pred["storm_id"] != storm:
            raise HTTPException(422, "storm_mismatch")
        data = pred["evidence"]
        snapshot = UUID(data["snapshot"])
        info.update(classification=data["classification"], method=pred["method"],
                    forecast_generated=pred["generated_at"], reference=data["reference"],
                    limitation=data["limitation"], version=str(pred["version_id"]))
        points = [dict(lat=p["lat"], lon=p["lon"], time=datetime.fromisoformat(p["validAt"]),
                       lead=p["forecast_hour"]) for p in data["points"]]
    else:
        current = kind == "current"
        if current:
            if source.classification != "provider_reported" or health.state != "healthy":
                raise HTTPException(503, "current_position_unavailable")
        elif source.code != "ibtracs" and not (source.code=="synthetic" and source.classification=="synthetic"):
            raise HTTPException(422, "historical_source_required")
        rows = conn.execute(text("""SELECT o.id,o.lat,o.lon,o.revision,o.observed_at AS time
          FROM snapshot_observations m JOIN observations o ON o.id=m.observation_id
          WHERE m.snapshot_id=:snapshot AND o.storm_id=:storm
          ORDER BY o.observed_at,o.id LIMIT 401"""), dict(snapshot=snapshot, storm=storm)).mappings()
        points = [dict(r) for r in rows]
        if current:
            now = datetime.now(timezone.utc)
            if (not points or len(points)>400 or not points[-1]["time"]
                    or not now-timedelta(minutes=30) < points[-1]["time"] <= now
                    or len(points)>1 and points[-2]["time"] == points[-1]["time"]):
                raise HTTPException(503, "current_position_unavailable")
            points = points[-1:]
            info["deadline"] = min(health.deadline, points[0]["time"]+timedelta(minutes=30))
    pieces = parts(points)
    gaps = [i for i in range(1,len(points)) if points[i]["time"]-points[i-1]["time"] > timedelta(hours=6)]
    info.update(points=points, gaps=gaps, coverage="partial" if gaps or len(points)==1 and kind!="current" else "covered",
                eligible=False, calculation="WGS84 geography v1", hazard_coverage="unavailable",
                physical_hazard=None, vulnerability=None, loss=None,
                limits="Distance only. No impact time, calibrated probability or hazard estimate.")
    return snapshot, info, pieces


def assess(conn, ctx, body):
    args = dict(ctx, **body.model_dump())
    site = conn.execute(text("""SELECT version,lon,lat FROM assets
      WHERE org_id=:org AND id=:asset_id AND NOT archived FOR SHARE"""), args).mappings().first()
    if not site:
        raise HTTPException(404, "asset_not_found")
    snapshot, info, pieces = track(conn, ctx, body.storm_id, body.kind, body.prediction_id)
    hit = closest(conn, site.lon, site.lat, pieces, body.radius_km)
    info.update(site=dict(site), inside=hit.inside, sample=None if hit.segment_end else hit.idx,
                segment_end=int(hit.segment_end) if hit.segment_end else None)
    id = conn.scalar(text("""INSERT INTO risk_assessments(org_id,actor,request_id,asset_id,asset_version,
      storm_id,snapshot_id,prediction_id,kind,radius_km,distance_km,evidence)
      VALUES(:org,:actor,:rid,:asset_id,:version,:storm_id,:snapshot,:prediction_id,:kind,:radius_km,:km,
      CAST(:data AS jsonb)) RETURNING id"""),
      dict(args, version=site.version, snapshot=snapshot, km=hit.km, data=json.dumps(info, default=str)))
    return history(conn, ctx, 1, 0, id=id)[0]


def history(conn, ctx, limit, offset, id=None, asset=None):
    where = (" AND r.id=:id" if id else "") + (" AND r.asset_id=:asset" if asset else "")
    rows = conn.execute(text("""SELECT r.*, CASE
      WHEN a.archived OR r.asset_version<>a.version OR r.snapshot_id IS DISTINCT FROM h.snapshot_id THEN 'superseded'
      WHEN r.kind='current' AND (h.failure IS NOT NULL OR NOT h.complete OR h.deadline IS NULL
        OR h.deadline<=now() OR CAST(r.evidence->>'deadline' AS timestamptz)<=now()) THEN 'stale'
      WHEN r.kind='current' THEN 'current'
      WHEN r.kind='prediction' THEN 'retrospective prediction'
      ELSE 'historical' END AS freshness
      FROM risk_assessments r JOIN assets a ON a.org_id=r.org_id AND a.id=r.asset_id
      JOIN storms s ON s.id=r.storm_id LEFT JOIN feed_health h ON s.source_id=h.source_id
      WHERE r.org_id=:org""" + where + " ORDER BY r.generated_at DESC,r.id LIMIT :n OFFSET :offset"),
      dict(ctx, id=id, asset=asset, n=limit, offset=offset)).mappings()
    result = [dict(r) for r in rows]
    if id and not result:
        raise HTTPException(404, "assessment_not_found")
    return result


def nearby(conn, ctx, storm, kind, prediction_id, radius, limit, offset):
    snapshot, info, pieces = track(conn, ctx, storm, kind, prediction_id)
    conn.execute(text("SET LOCAL statement_timeout = 5000"))
    rows = conn.execute(text(GEOMETRIES + """
        SELECT a.id,a.version,min(ST_Distance(a.position::geography,g,true))/1000 AS distance_km
        FROM pieces JOIN assets a ON ST_DWithin(a.position::geography,g,:radius*1000,true)
        WHERE a.org_id=:org AND NOT a.archived GROUP BY a.id,a.version
        ORDER BY distance_km,a.id LIMIT :n OFFSET :offset"""),
        dict(ctx, pieces=json.dumps(pieces), radius=radius, n=limit, offset=offset)).mappings()
    return dict(snapshot_id=snapshot, classification=info["classification"], coverage=info["coverage"],
                radius_km=radius, eligible=False, items=[dict(r) for r in rows])
