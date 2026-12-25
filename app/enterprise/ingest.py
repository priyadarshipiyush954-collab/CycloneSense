"""Manually invoked importer. No public trigger or scheduler."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from .adapters import MAX, Reject, fetch, normalize, utc


class Storage(Protocol):
    def put(self, raw: bytes) -> str: ...


class Local:
    def __init__(self, directory):
        self.root = Path(directory)
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077:
            raise Reject("unsafe_snapshot_directory")

    def put(self, raw):
        if len(raw)>MAX:
            raise Reject("oversize")
        checksum = sha256(raw).hexdigest()
        path = self.root / checksum
        try:
            fd = os.open(path,os.O_CREAT | os.O_EXCL | os.O_WRONLY,0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd,"wb") as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
        with os.fdopen(os.open(path,os.O_RDONLY | os.O_NOFOLLOW),"rb") as file:
            if sha256(file.read(MAX+1)).hexdigest()!=checksum:
                raise Reject("snapshot_integrity")
        return checksum


def publish(conn, params, rows):
    new = 0
    for row in rows:
        args = {**params,**row}
        storm = conn.scalar(text("""INSERT INTO storms(source_id,external_id,name,basin)
            VALUES(:source,:external,:name,:basin)
            ON CONFLICT(source_id,external_id) DO UPDATE SET name=excluded.name RETURNING id"""),args)
        args["storm"] = storm
        conn.execute(text("INSERT INTO storm_aliases VALUES(:storm,:name) ON CONFLICT DO NOTHING"),args)
        prior = conn.execute(text("""SELECT provider_updated_at,revision,fingerprint FROM observations
           WHERE storm_id=:storm AND record_key=:record ORDER BY accepted_at DESC LIMIT 1"""),args).first()
        if prior and prior.fingerprint != row["digest"]:
            if prior.provider_updated_at and (not row["modified"] or row["modified"] < prior.provider_updated_at):
                raise Reject("older_revision")
            if prior.revision and prior.revision.isdigit():
                if not row["revision"] or (row["revision"].isdigit() and int(row["revision"])<int(prior.revision)):
                    raise Reject("older_revision")
            if prior.provider_updated_at == row["modified"] and prior.revision == row["revision"]:
                raise Reject("ambiguous_revision")
            if conn.scalar(text("SELECT 1 FROM observations WHERE storm_id=:storm AND fingerprint=:digest"),args):
                raise Reject("superseded_revision")
        observation = conn.scalar(text("""INSERT INTO observations
          (storm_id,snapshot_id,record_key,revision,fingerprint,source_ref,observed_at,issued_at,provider_updated_at,accepted_at,
           lat,lon,wind_original,wind_unit,averaging,wind_kt,pressure_hpa,pressure_original,pressure_unit,qc)
          VALUES (:storm,:snapshot,:record,:revision,:digest,:ref,:observed,:issued,:modified,clock_timestamp(),
           :lat,:lon,:original,:unit,:averaging,:kt,:pressure,:pressure,:pressure_unit,:qc)
          ON CONFLICT DO NOTHING RETURNING id"""),dict(args,pressure_unit="hPa" if row["pressure"] is not None else None))
        if observation:
            new += 1
        else:
            observation = conn.scalar(text("""SELECT id FROM observations WHERE storm_id=:storm
              AND record_key=:record AND fingerprint=:digest"""),args)
        conn.execute(text("INSERT INTO snapshot_observations VALUES(:snapshot,:obs) ON CONFLICT DO NOTHING"),
                     dict(args,obs=observation))
    return new


def run(engine, code, store: Storage, path=None, *, retrieve=fetch):
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:code))"),{"code":code})
        source = conn.scalar(text("SELECT id FROM data_sources WHERE code=:code"),{"code":code})
        if not source or code not in ("gdacs","gdacs-demo","ibtracs"):
            raise Reject("invalid_source")
        args = dict(source=source,run=uuid4(),attempt=utc(),snapshot=None,failure=None,
                    accepted=0,rejected=0,policy="historical-v1" if code=="ibtracs" else "gdacs-retrieval-v1")
        conn.execute(text("INSERT INTO ingestion_runs(id,source_id,attempted_at) VALUES(:run,:source,:attempt)"),args)
        inserted = 0
        try:
            rows = []
            raw = retrieve(code,path)
            args.update(received=utc(),checksum=store.put(raw))
            conn.execute(text("""INSERT INTO source_snapshots(source_id,checksum,content_type,received_at)
                VALUES(:source,:checksum,'application/json',:received) ON CONFLICT DO NOTHING"""),args)
            args["snapshot"] = conn.scalar(text("SELECT id FROM source_snapshots WHERE source_id=:source AND checksum=:checksum"),args)
            rows = normalize(code,raw)
            with conn.begin_nested():
                inserted = publish(conn,args,rows)
                args.update(count=len({row["external"] for row in rows}))
                conn.execute(text("""INSERT INTO feed_health(source_id,last_attempt,last_success,deadline,snapshot_id,last_count,policy)
                    SELECT :source,:attempt,:received,CAST(:received AS timestamptz)+ttl_minutes*interval '1 minute',:snapshot,:count,:policy
                    FROM data_sources WHERE id=:source
                    ON CONFLICT(source_id) DO UPDATE SET last_attempt=excluded.last_attempt,last_success=excluded.last_success,
                    deadline=excluded.deadline,snapshot_id=excluded.snapshot_id,last_count=excluded.last_count,failure=NULL"""),args)
            args["accepted"] = len(rows)
        except (Reject,OSError,SQLAlchemyError) as error:
            inserted = 0
            args["failure"] = str(error) if isinstance(error,Reject) else (
                "storage_error" if isinstance(error,OSError) else "publication_error")
            args["rejected"] = max(1,len(rows)) if args["snapshot"] is not None else 0
            conn.execute(text("""INSERT INTO feed_health(source_id,last_attempt,failure,policy)
                VALUES(:source,:attempt,:failure,:policy) ON CONFLICT(source_id)
                DO UPDATE SET last_attempt=excluded.last_attempt,failure=excluded.failure"""),args)
        conn.execute(text("""UPDATE ingestion_runs SET ended_at=clock_timestamp(),failure=:failure,snapshot_id=:snapshot,
            accepted=:accepted,rejected=:rejected WHERE id=:run"""),args)
    return {"source":code,"run_id":str(args["run"]),"accepted":args["accepted"],"inserted":inserted,
            "rejected":args["rejected"],"failure":args["failure"]}


def main():
    if os.getenv("COGNITO_DOMAIN"):
        raise SystemExit("private demo ingestion disabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["run","status"])
    parser.add_argument("--source",choices=["gdacs","gdacs-demo","ibtracs"])
    parser.add_argument("--input")
    parser.add_argument("--dry-run",action="store_true")
    options = parser.parse_args()
    if options.action=="run" and not options.source:
        parser.error("--source required")
    try:
        if options.dry_run:
            rows = normalize(options.source,fetch(options.source,options.input))
            print(json.dumps({"validated":len(rows),"published":False}))
            return 0
        engine = create_engine(os.environ["INGESTION_URL"],hide_parameters=True,connect_args={"connect_timeout":5})
        if options.action=="status":
            with engine.connect() as conn:
                rows = conn.execute(text("""SELECT code,last_attempt,last_success,failure,last_count,deadline
                    FROM data_sources s LEFT JOIN feed_health h ON h.source_id=s.id ORDER BY code"""))
                print(json.dumps([dict(r._mapping) for r in rows],default=str))
            return 0
        result = run(engine,options.source,Local(os.environ["SNAPSHOT_DIR"]),options.input)
        print(json.dumps(result))
        return int(result["failure"] is not None)
    except (SQLAlchemyError,OSError,KeyError,ValueError) as exc:
        print(json.dumps({"failure":str(exc) if isinstance(exc,Reject) else "configuration_or_storage_error"}))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
