"""Tenant-local screening. A missing result never resolves an alert."""
from datetime import datetime, timedelta, timezone
import json
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, Query
from pydantic import Field
from sqlalchemy import text

from . import access, delivery, saas, spatial


class Rule(saas.Input):
    name: str = Field(min_length=1,max_length=80)
    asset: UUID
    storm: UUID
    kind: Literal["historical","current","prediction"]
    threshold: float = Field(ge=1,le=2000,allow_inf_nan=False)
    cooldown: int = Field(default=3600,ge=60,le=604800)
    frequency: int = Field(default=300,ge=60,le=86400)
    channel: Literal["inbox","email-test","webhook-test"] = "inbox"
    enabled: bool = True


class Channel(saas.Input):
    kind: Literal["email-test","webhook-test"]
    enabled: bool


def one(c,x,table,id):
    row = c.execute(text(f"SELECT * FROM {table} WHERE org_id=:org AND id=:id"),dict(x,id=id)).mappings().first()
    if not row:
        raise HTTPException(404,"missing")
    return dict(row)


def save_rule(c,x,body,id=None):
    if access.cognito() and (body.channel != "inbox" or body.kind != "historical"):
        raise HTTPException(403, "demo_inbox_only")
    args = dict(x,id=id,**body.model_dump())
    if body.enabled and (not id or not one(c,x,"alert_rules",id)["enabled"]):
        saas.capacity(c,x,"rules")
    if not c.scalar(text("""SELECT count(*) FROM risk_assessments WHERE org_id=:org
        AND asset_id=:asset AND storm_id=:storm AND kind=:kind"""),args):
        raise HTTPException(422,"matching_assessment_required")
    if id:
        sql = """UPDATE alert_rules SET name=:name,asset=:asset,storm=:storm,kind=:kind,
           threshold=:threshold,cooldown=:cooldown,frequency=:frequency,channel=:channel,
           enabled=:enabled,updated_at=now(),version=version+1,checked=NULL WHERE org_id=:org AND id=:id"""
    else:
        sql = """INSERT INTO alert_rules(org_id,actor,name,asset,storm,kind,threshold,cooldown,frequency,channel,enabled)
           VALUES(:org,:actor,:name,:asset,:storm,:kind,:threshold,:cooldown,:frequency,:channel,:enabled)"""
    result = c.execute(text(sql+" RETURNING *"),args).mappings().first()
    if not result:
        raise HTTPException(404,"rule_missing")
    saas.audit(c,x,"rule.save",result.id)
    return dict(result)


def supersede(c,x):
    c.execute(text("""UPDATE alerts a SET status='superseded' FROM risk_assessments r JOIN assets s
      ON s.org_id=r.org_id AND s.id=r.asset_id JOIN storms t ON t.id=r.storm_id
      LEFT JOIN feed_health h ON h.source_id=t.source_id
      WHERE a.org_id=:org AND a.org_id=r.org_id AND r.id=a.assessment AND a.status IN ('open','acknowledged')
      AND (s.archived OR s.version<>r.asset_version OR h.snapshot_id IS DISTINCT FROM r.snapshot_id
      OR (r.kind='current' AND (h.failure IS NOT NULL OR NOT h.complete OR h.deadline IS NULL OR h.deadline<=now()
          OR CAST(r.evidence->>'deadline' AS timestamptz)<=now())))"""),x)


def visible(c,x,row):
    if row["status"] in ("open","acknowledged"):
        current = spatial.history(c,x,1,0,id=row["assessment"])[0]
        if current["freshness"] in ("superseded","stale"):
            row["status"]="superseded"
    return row


def evaluate(c,x,now):
    supersede(c,x)
    rules = c.execute(text("""SELECT * FROM alert_rules WHERE org_id=:org AND enabled
        AND (checked IS NULL OR checked+make_interval(secs=>frequency)<=:now)
        ORDER BY checked NULLS FIRST,id LIMIT 50 FOR UPDATE SKIP LOCKED"""),dict(x,now=now)).mappings().all()
    created = 0
    for r in rules:
        args = dict(x,rule=r.id,asset=r.asset,storm=r.storm,kind=r.kind,now=now,cooldown=r.cooldown)
        c.execute(text("UPDATE alert_rules SET checked=:now WHERE org_id=:org AND id=:rule"),args)
        id = c.scalar(text("""SELECT id FROM risk_assessments WHERE org_id=:org AND asset_id=:asset
          AND storm_id=:storm AND kind=:kind ORDER BY generated_at DESC,id LIMIT 1"""),args)
        if not id:
            continue
        a = spatial.history(c,x,1,0,id=id)[0]
        e = a["evidence"]
        if a["freshness"] in ("superseded","stale") or e["coverage"] not in ("partial","covered") or a["distance_km"]>r.threshold:
            continue
        if c.scalar(text("""SELECT count(*) FROM alerts WHERE org_id=:org AND rule=:rule
            AND created_at+make_interval(secs=>:cooldown)>:now"""),args):
            continue
        data = dict(asset=r.asset,asset_version=a["asset_version"],storm=r.storm,kind=r.kind,threshold=r.threshold,
                    distance_km=a["distance_km"],classification=e["classification"],coverage=e["coverage"],
                    snapshot=a["snapshot_id"],source=e["source"],eligible=False,limits=e["limits"],
                    prediction=a["prediction_id"],valid_time=e["points"][-1]["time"])
        fingerprint = access.digest(json.dumps(data,default=str,sort_keys=True))
        event = c.scalar(text("""INSERT INTO alerts(org_id,rule,version,assessment,evidence,fingerprint,created_at)
          VALUES(:org,:rule,:version,:id,CAST(:data AS jsonb),:fingerprint,:now)
          ON CONFLICT DO NOTHING RETURNING id"""),dict(args,version=r.version,id=id,
          data=json.dumps(data,default=str),fingerprint=fingerprint))
        if event:
            c.execute(text("INSERT INTO outbox(org_id,alert,channel,due) VALUES(:org,:event,:channel,:now)"),
                      dict(args,event=event,channel=r.channel))
            saas.audit(c,x,"alert.open",event)
            created += 1
    return created


def install(router,T,DB):
    @router.post("/alert-rules")
    def create(body:Rule,x=T,c=DB) -> dict:
        return save_rule(c,x,body)

    @router.patch("/alert-rules/{id}")
    def update(id:UUID,body:Rule,x=T,c=DB) -> dict:
        return save_rule(c,x,body,id)

    @router.post("/evaluate")
    def run(x=T,c=DB) -> dict:
        now = datetime.now(timezone.utc)
        return dict(created=evaluate(c,x,now),processed=delivery.process(c,x,now))

    @router.get("/alert-rules")
    def rules(x=T,c=DB) -> list[dict]:
        return [dict(r) for r in c.execute(text("""SELECT * FROM alert_rules WHERE org_id=:org
          ORDER BY updated_at DESC LIMIT 100"""),x).mappings()]

    @router.get("/alert-rules/{id}")
    def rule(id:UUID,x=T,c=DB) -> dict:
        return one(c,x,"alert_rules",id)

    @router.get("/alerts")
    def alerts(status:str="",limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0,le=100000),x=T,c=DB) -> list[dict]:
        return [visible(c,x,dict(r)) for r in c.execute(text("""SELECT a.*,o.status AS delivery,o.attempts FROM alerts a
            JOIN outbox o ON o.org_id=a.org_id AND o.alert=a.id WHERE a.org_id=:org
            AND (:status='' OR a.status=:status) ORDER BY a.created_at DESC,a.id LIMIT :n OFFSET :offset"""),
            dict(x,status=status,n=limit,offset=offset)).mappings()]

    @router.get("/alerts/{id}")
    def detail(id:UUID,x=T,c=DB) -> dict:
        return visible(c,x,one(c,x,"alerts",id))

    @router.post("/alerts/{id}/{action}")
    def transition(id:UUID,action:Literal["acknowledge","resolve"],x=T,c=DB) -> dict:
        supersede(c,x)
        status = "acknowledged" if action=="acknowledge" else "resolved"
        if not c.scalar(text("""UPDATE alerts SET status=:status WHERE org_id=:org AND id=:id
          AND (status='open' OR (status='acknowledged' AND :status='resolved')) RETURNING id"""),dict(x,id=id,status=status)):
            raise HTTPException(409,"transition_unavailable")
        saas.audit(c,x,"alert."+status,id)
        return {"status":status}

    @router.get("/notification-channels")
    def channels(x=T,c=DB) -> list[dict]:
        return [dict(kind="inbox",enabled=True)]+[dict(r) for r in c.execute(
          text("SELECT * FROM channels WHERE org_id=:org"),x).mappings()]

    @router.post("/notification-channels")
    def configure(body:Channel,x=T,c=DB) -> dict:
        saas.owner(x)
        id = c.scalar(text("""INSERT INTO channels(org_id,kind,enabled) VALUES(:org,:kind,:enabled)
            ON CONFLICT(org_id,kind) DO UPDATE SET enabled=excluded.enabled RETURNING id"""),dict(x,**body.model_dump()))
        saas.audit(c,x,"channel.configure",id)
        return dict(id=id)

    @router.get("/jobs")
    def jobs(x=T,c=DB) -> list[dict]:
        saas.owner(x)
        return [dict(r) for r in c.execute(text("SELECT * FROM jobs WHERE org_id=:org ORDER BY started DESC LIMIT 25"),x).mappings()]

    @router.get("/jobs/{id}")
    def job(id:UUID,x=T,c=DB) -> dict:
        saas.owner(x)
        return one(c,x,"jobs",id)

    @router.get("/scheduler/status")
    def status(x=T,c=DB) -> dict:
        return {"recent":bool(c.scalar(text("SELECT count(*) FROM jobs WHERE org_id=:org AND next_run>now()-interval '1 minute' AND status='succeeded'"),x)),
                "pending":c.scalar(text("SELECT count(*) FROM outbox WHERE org_id=:org AND status IN ('pending','retry')"),x),
                "external":False,"reports":True}
