"""Read-only source metadata and versioned scientific records."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import text


class Source(BaseModel):
    id: UUID
    code: str
    provider: str
    product: str
    scope: str
    classification: str
    method: str
    schema_name: str
    data_types: str
    ttl_minutes: int | None
    rights: str
    authorization_status: str
    eligible: bool


class Health(Source):
    state: str
    last_attempt: datetime | None
    last_success: datetime | None
    source_time: datetime | None
    deadline: datetime | None
    snapshot_id: UUID | None
    complete: bool | None
    absence: bool | None
    last_count: int | None
    failure: str | None
    policy: str | None
    accepted: int | None
    rejected: int | None
    current_count: int | None


def classify(row, now):
    if not row["last_success"]:
        return ("unavailable" if row["failure"] else "unknown"), None
    if row["deadline"] and now >= row["deadline"]:
        return "stale",None
    if row["failure"] or not row["complete"] or not row["deadline"]:
        return "degraded",None
    count = row["last_count"]
    return "healthy",count if count or row["absence"] else None


def health(conn):
    rows = conn.execute(text("""SELECT s.*,h.*,r.accepted,r.rejected FROM data_sources s
      LEFT JOIN feed_health h ON s.id=h.source_id
      LEFT JOIN LATERAL (SELECT accepted,rejected FROM ingestion_runs WHERE source_id=s.id
        ORDER BY attempted_at DESC LIMIT 1) r ON true ORDER BY s.code""")).mappings()
    now = datetime.now(timezone.utc)
    result = []
    for row in rows:
        state,count = classify(row,now)
        result.append(Health(**row,state=state,current_count=count))
    return result


class Storm(BaseModel):
    id: UUID
    external_id: str
    name: str
    basin: str | None
    code: str
    classification: str
    eligible: bool


class Observation(BaseModel):
    id: UUID
    snapshot_id: UUID
    source_ref: str
    revision: str | None
    record_key: str
    observed_at: datetime | None
    issued_at: datetime | None
    provider_updated_at: datetime | None
    accepted_at: datetime
    received_at: datetime
    lat: float
    lon: float
    wind_original: float | None
    wind_unit: str | None
    averaging: str | None
    wind_kt: float | None
    pressure_hpa: float | None
    pressure_original: float | None
    pressure_unit: str | None
    qc: str
    classification: str
    code: str
    eligible: bool


class Forecast(BaseModel):
    id: UUID
    snapshot_id: UUID
    revision: str
    issued_at: datetime | None
    generated_at: datetime | None
    classification: str
    code: str
    eligible: bool


STORMS = "SELECT t.*,s.code,s.classification,s.eligible FROM storms t JOIN data_sources s ON t.source_id=s.id"


def storm(conn,id):
    row = conn.execute(text(STORMS+" WHERE t.id=:id"),{"id":id}).mappings().first()
    if not row:
        raise HTTPException(404,"not_found")
    return Storm.model_validate(row)


def records(conn,id,limit,offset,table):
    storm(conn,id)
    query = f"""SELECT v.*,p.received_at,s.code,s.classification,s.eligible FROM {table} v
      JOIN source_snapshots p ON v.snapshot_id=p.id JOIN data_sources s ON s.id=p.source_id
      WHERE v.storm_id=:id ORDER BY p.received_at DESC,v.id LIMIT :limit OFFSET :offset"""
    return conn.execute(text(query),dict(id=id,limit=limit,offset=offset)).mappings().all()
