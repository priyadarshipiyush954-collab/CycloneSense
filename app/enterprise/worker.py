"""Opt-in fixture ingestion and per-assignment UTC scheduling."""
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import signal
import threading
from uuid import uuid4

from sqlalchemy import create_engine, text

from . import automation, catalog, delivery, ingest

stop = threading.Event()


def tick(db,now,seconds,importer=None):
    slot = (int(now.timestamp())//seconds)*seconds
    with db.begin() as c:
        if not c.scalar(text("SELECT pg_try_advisory_xact_lock(74532788)")):
            return 0
        if not c.scalar(text("""SELECT current_user='cyclone_worker' AND NOT rolsuper AND NOT rolbypassrls
             AND row_security_active('alerts') FROM pg_roles WHERE rolname=current_user""")):
            raise RuntimeError("worker_role")
        assignments = c.execute(text("SELECT * FROM worker_assignments ORDER BY org_id LIMIT 50")).mappings().all()
        total = 0
        ingestion = None
        for row in assignments:
            x = dict(org=row.org_id,actor=row.actor,rid=uuid4(),principal=None,slot=slot,now=now,
                     next=datetime.fromtimestamp(slot+seconds,timezone.utc))
            c.execute(text("SELECT set_config('app.org',:id,true)"),dict(id=str(row.org_id)))
            id = c.scalar(text("""INSERT INTO jobs AS j(org_id,status,started,next_run,slot,attempts)
              VALUES(:org,'running',:now,:next,:slot,1) ON CONFLICT(org_id,slot)
              DO UPDATE SET attempts=j.attempts+1,status='running',started=:now
              WHERE j.status='failed' AND j.attempts<3 AND j.failure='transient' RETURNING id"""),x)
            if not id:
                continue
            status, failure, detail = "succeeded",None,{}
            try:
                with c.begin_nested():
                    if importer is not None and ingestion is None:
                        ingestion = ingest.run(importer,"gdacs-demo",ingest.Local(os.environ["SNAPSHOT_DIR"]),"gdacs.json")
                    detail["fixture"] = ingestion and ingestion["run_id"]
                    if ingestion and ingestion["failure"]:
                        raise ValueError("ingestion")
                    detail["feeds"] = {h.code:h.state for h in catalog.health(c)}
                    detail["created"] = automation.evaluate(c,x,now)
                    detail["processed"] = delivery.process(c,x,now)
            except Exception as exc:
                status = "failed"
                failure = "transient" if isinstance(exc,(OSError,TimeoutError)) else "validation_or_worker_error"
            c.execute(text("""UPDATE jobs SET status=:status,completed=clock_timestamp(),failure=:failure,
              detail=CAST(:detail AS jsonb) WHERE org_id=:org AND id=:id"""),
              dict(x,id=id,status=status,failure=failure,detail=json.dumps(detail,default=str)))
            print(json.dumps(dict(job=str(id),slot=slot,status=status)),flush=True)
            total += 1
        return total


def main():
    if os.getenv("COGNITO_DOMAIN") or os.getenv("SCHEDULER_ENABLED")!="true":
        raise SystemExit("scheduler disabled")
    seconds = int(os.getenv("SCHEDULE_SECONDS","300"))
    if not 10<=seconds<=86400:
        raise ValueError("interval")
    db = create_engine(os.environ["WORKER_URL"],hide_parameters=True,pool_pre_ping=True,
        connect_args={"connect_timeout":4,"options":"-c statement_timeout=5000 -c timezone=UTC"})
    importer = create_engine(os.environ["INGESTION_URL"],hide_parameters=True,pool_pre_ping=True) if os.getenv("FIXTURE_INGESTION")=="true" else None
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    while not stop.is_set():
        try:
            tick(db,datetime.now(timezone.utc),seconds,importer)
            Path("/tmp/heartbeat").touch()
        except Exception:
            print('{"status":"scheduler_unavailable"}',flush=True)
        stop.wait(min(seconds,10))


if __name__=="__main__":
    main()
