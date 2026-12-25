"""Small frozen reports. No filesystem paths and no HTML rendering."""
import csv
from datetime import datetime, timezone
import hashlib
from io import BytesIO, StringIO
import textwrap
import time
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, Query, Response
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from sqlalchemy import text

from . import automation, catalog, saas, spatial


class Report(saas.Input):
    kind: Literal["screening","historical","summary"]
    format: Literal["pdf","csv"]
    assessment: UUID | None = None
    storm: UUID | None = None


def rows(c,x,b):
    if (b.kind=="screening")!=bool(b.assessment) or (b.kind=="historical")!=bool(b.storm):
        raise HTTPException(422,"select_report_evidence")
    yield "Organization",c.scalar(text("SELECT name FROM organizations WHERE id=:org"),x)
    yield "Generated UTC",datetime.now(timezone.utc).isoformat()
    yield "Report",b.kind
    yield "Use","Synthetic pilot | Geometric screening only. No official advisory."
    yield "Unavailable","Physical hazard, vulnerability, financial loss and operational approval"
    for h in catalog.health(c):
        yield "Feed",h.code,h.classification,h.state,"Last retrieval",h.last_success,"Valid until",h.deadline
    if b.assessment:
        a = spatial.history(c,x,1,0,id=b.assessment)[0]
        e = a["evidence"]
        name = c.scalar(text("""SELECT document->>'name' FROM asset_versions
          WHERE org_id=:org AND asset_id=:asset_id AND version=:asset_version"""),dict(a,org=x["org"]))
        yield "Assessment",a["id"],a["generated_at"],a["freshness"]
        yield "Asset",name,a["asset_id"],"version",a["asset_version"]
        yield "Position degrees",e["site"]["lat"],e["site"]["lon"]
        yield "Storm",e["storm"],a["storm_id"],e["source"],e["classification"]
        yield "Snapshot",a["snapshot_id"],"Coverage",e["coverage"],a["kind"]
        yield "Distance km",a["distance_km"],"Filter km",a["radius_km"],e["calculation"]
        yield "Time range",e["points"][0]["time"],e["points"][-1]["time"]
        if a["prediction_id"]:
            yield "Replay",a["prediction_id"],e["forecast_generated"],e["method"],e["limitation"]
        yield "Limits",e["limits"]
    elif b.storm:
        storm = catalog.storm(c,b.storm)
        if storm.code!="ibtracs" and not (storm.code=="synthetic" and storm.classification=="synthetic"):
            raise HTTPException(422,"historical_required")
        yield "Storm",storm.name,storm.external_id,storm.basin,storm.code,storm.classification,b.storm
        data = c.execute(text("""SELECT o.observed_at,o.lat,o.lon,o.wind_original,o.wind_unit,o.averaging,
          o.pressure_original,o.pressure_unit,m.snapshot_id,o.id FROM observations o
          JOIN snapshot_observations m ON o.id=m.observation_id JOIN feed_health h ON h.snapshot_id=m.snapshot_id
          WHERE o.storm_id=:storm ORDER BY o.observed_at LIMIT 401"""),dict(storm=b.storm)).all()
        if not 1<=len(data)<=400:
            raise HTTPException(422,"history_out_of_bounds")
        yield "Observed UTC","Lat degrees","Lon degrees","Wind","Unit","Average","Pressure","Unit","Snapshot","Fix"
        yield from data
    else:
        yield "Scope","Latest 100 active sites, 100 assessments and 100 alert events"
        yield "Models","Experimental trajectories only. Live runtime unknown. Model A unavailable."
        for site in c.execute(text("""SELECT name,id,version FROM assets WHERE org_id=:org
              AND NOT archived ORDER BY updated_at DESC LIMIT 100"""),x):
            yield "Asset",*site
        for a in spatial.history(c,x,100,0):
            yield "Screening",a["id"],a["asset_id"],a["distance_km"],"km",a["freshness"],a["evidence"]["classification"],a["generated_at"]
        for event in c.execute(text("SELECT * FROM alerts WHERE org_id=:org ORDER BY created_at DESC LIMIT 100"),x).mappings():
            yield "Alert",event.id,automation.visible(c,x,dict(event))["status"],event.evidence["classification"],event.created_at


def clean(value):
    if value is None:
        return "unknown"
    if isinstance(value,(float,int)):
        return value
    s = " ".join(str(value).split())
    return "'"+s if s.startswith(("=","+","-","@")) else s


def render(dataset,fmt):
    start = time.monotonic()
    pdf,stream = BytesIO(),StringIO(newline="")
    writer = csv.writer(stream)
    canvas = Canvas(pdf,pagesize=A4) if fmt=="pdf" else None
    y = 0
    for row in dataset:
        if time.monotonic()-start>6:
            raise HTTPException(503,"report_timeout")
        values = [clean(v) for v in row]
        if not canvas:
            writer.writerow(values)
            continue
        for line in textwrap.wrap("  |  ".join(map(str,values)),87):
            if y<68:
                if y:
                    canvas.showPage()
                canvas.setFillColor("#10394C")
                canvas.rect(0,756,596,86,fill=1,stroke=0)
                canvas.setFillColorRGB(1,1,1)
                canvas.setFont("Helvetica-Bold",20)
                canvas.drawString(40,797,"CycloneSense")
                canvas.setFont("Helvetica",10)
                canvas.drawString(40,774,"COASTAL INTELLIGENCE    /    EVIDENCE RECORD")
                canvas.setFillColor("#365B69")
                canvas.drawString(40,32,"Pilot evidence    |    No official warning or physical hazard estimate")
                canvas.drawRightString(550,32,str(canvas.getPageNumber()))
                y=726
            canvas.setFont("Courier",9)
            canvas.drawString(40,y,line.encode("latin1","backslashreplace").decode("latin1"))
            y-=14
        y-=6
    if canvas:
        canvas.save()
    result = pdf.getvalue() if canvas else stream.getvalue().encode()
    if len(result)>2000000:
        raise HTTPException(413,"report_too_large")
    return result


FIELDS = "id,org_id,actor,kind,format,assessment,storm,checksum,created_at,octet_length(content) AS bytes,'generated' AS status"


def install(router,T,DB):
    @router.post("/reports")
    def generate(body:Report,x=T,c=DB) -> dict:
        data = render(rows(c,x,body),body.format)
        row = c.execute(text("""INSERT INTO reports(org_id,actor,kind,format,assessment,storm,checksum,content)
          VALUES(:org,:actor,:kind,:format,:assessment,:storm,:checksum,:data) RETURNING """+FIELDS),
          dict(x,**body.model_dump(),checksum=hashlib.sha256(data).hexdigest(),data=data)).mappings().one()
        saas.audit(c,x,"report.create",row.id)
        return dict(row)

    @router.get("/reports")
    def history(limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0,le=100000),x=T,c=DB) -> list[dict]:
        return [dict(r) for r in c.execute(text("SELECT "+FIELDS+""" FROM reports WHERE org_id=:org
            ORDER BY created_at DESC,id LIMIT :limit OFFSET :offset"""),dict(x,limit=limit,offset=offset)).mappings()]

    @router.get("/reports/{id}")
    def detail(id:UUID,x=T,c=DB) -> dict:
        row = c.execute(text("SELECT "+FIELDS+" FROM reports WHERE org_id=:org AND id=:id"),dict(x,id=id)).mappings().first()
        if not row:
            raise HTTPException(404,"report_missing")
        return dict(row)

    @router.get("/reports/{id}/download")
    def download(id:UUID,x=T,c=DB):
        r = automation.one(c,x,"reports",id)
        fmt = r["format"]
        data = bytes(r["content"])
        if (fmt not in ("pdf","csv") or hashlib.sha256(data).hexdigest()!=r["checksum"] or
                (fmt=="pdf" and not data.startswith(b"%PDF")) or (fmt=="csv" and not data.startswith(b"Organization,"))):
            raise HTTPException(503,"invalid_report")
        saas.audit(c,x,"report.download",id)
        return Response(data,media_type="application/pdf" if fmt=="pdf" else "text/csv",
            headers={"Content-Disposition":f'attachment; filename="cyclonesense-{id}.{fmt}"',"X-Content-Type-Options":"nosniff"})
