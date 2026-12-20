"""Bounded replay forecasts from database fixes, via the existing research API."""
from datetime import datetime, timedelta
import json
import os
from uuid import UUID

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime
from sqlalchemy import text


class Replay(BaseModel):
    model_config = ConfigDict(extra="forbid")
    storm_id: UUID
    observation_id: UUID


class Point(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    lat: float = Field(ge=-90,le=90)
    lon: float = Field(ge=-180,le=180)
    forecast_hour: int
    validAt: AwareDatetime
    wind_kt: float = Field(ge=0,le=300)
    pressure_hpa: float = Field(ge=700,le=1100)
    uncertainty_radius_km: float = Field(ge=0)


def research(payload):
    url = os.getenv("RESEARCH_URL")
    if not url:
        raise HTTPException(503,"research_unconfigured")
    with httpx.stream("POST",url.rstrip("/")+"/predict/trajectory",json=payload,
                      headers={"Accept-Encoding":"identity"},timeout=8,trust_env=False) as response:
        response.raise_for_status()
        data = bytearray()
        for part in response.iter_raw():
            data.extend(part)
            if len(data)>262144:
                raise ValueError()
        return json.loads(data)


def predict(conn,ctx,body):
    args = dict(ctx,storm=body.storm_id,fix=body.observation_id)
    rows = conn.execute(text("""SELECT o.* FROM observations o JOIN storms s ON s.id=o.storm_id
      JOIN data_sources d ON d.id=s.source_id JOIN observations anchor ON anchor.id=:fix AND anchor.storm_id=s.id
      WHERE d.code='ibtracs' AND s.id=:storm AND s.basin='NI' AND o.snapshot_id=anchor.snapshot_id
      AND o.observed_at<=anchor.observed_at ORDER BY o.observed_at DESC LIMIT 4"""),args).mappings().all()[::-1]
    if len(rows)!=4 or any(b.observed_at-a.observed_at != timedelta(hours=6) for a,b in zip(rows,rows[1:])):
        raise HTTPException(422,"four_consecutive_historical_fixes_required")
    inputs = [dict(lat=r.lat,lon=r.lon,timestamp=r.observed_at.isoformat(),wind_kt=r.wind_kt,
                   pressure_hpa=r.pressure_hpa,inputSource="ibtracs") for r in rows]
    try:
        result = research({"cyclone_id":str(body.storm_id),"observations":inputs})
        meta = result["provenance"]
        method = result["source"]
        learned = method=="trained-sequence-model"
        kind = "experimental_prediction" if learned else "heuristic_estimate"
        runtime = result["runtime"] if learned else "motion"
        if (method not in ("trained-sequence-model","physics-extrapolation") or meta["sourceClass"]!=kind
                or learned and runtime not in ("numpy","torch") or result["cyclone_id"]!=str(body.storm_id)
                or result["status"]!="success" or result["observations_used"]!=4):
            raise ValueError()
        model = conn.execute(text("SELECT * FROM model_versions WHERE code=:code"),{"code":runtime}).mappings().one()
        if model.artifact_sha256 != meta.get("artifactSha256"):
            raise ValueError()
        generated = datetime.fromisoformat(result["forecast_generated_at"])
        points = [Point.model_validate(p) for p in result["waypoints"]]
        if generated.tzinfo is None or [p.forecast_hour for p in points]!=list(range(6,49,6)) or any(
                p.validAt!=rows[-1].observed_at+timedelta(hours=p.forecast_hour) for p in points):
            raise ValueError()
    except (httpx.HTTPError,KeyError,ValueError,TypeError,AttributeError,OverflowError):
        raise HTTPException(503,"trajectory_unavailable_or_invalid") from None
    evidence = dict(classification=kind,source="ibtracs",reference=inputs[-1]["timestamp"],
                    snapshot=str(rows[-1].snapshot_id),inputs=[str(r.id) for r in rows],
                    runtime=runtime,artifact=model.artifact_sha256,units=["degrees","kt","hPa","km","hours"],
                    points=[p.model_dump(mode="json") for p in points],eligible=False,
                    limitation="Retrospective experiment. Radius uncalibrated. No official forecast.",
                    fallback=None if learned else "learned_method_unavailable")
    return conn.execute(text("""INSERT INTO model_predictions(org_id,storm_id,version_id,actor,request_id,method,generated_at,evidence)
        VALUES(:org,:storm,:version,:actor,:rid,:method,:generated,CAST(:data AS jsonb)) RETURNING *"""),
        dict(args,version=model.id,method=method,generated=generated,data=json.dumps(evidence))).mappings().one()


def one(conn,table,id,ctx=None):
    query = f"SELECT * FROM {table} WHERE id=:id" + (" AND org_id=:org" if ctx else "")
    row = conn.execute(text(query),dict(ctx or {},id=id)).mappings().first()
    if not row:
        raise HTTPException(404,"not_found")
    return dict(row)
