"""Disposable CI cluster only. Never accept a target supplied over HTTP."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
import time

from cryptography.fernet import Fernet
import httpx
from sqlalchemy import create_engine, text

sys.path.insert(0,"tests/enterprise")
from check_assets import BASE, OWNER, auth, BODY
from check_models import replay
from app.enterprise.worker import tick

DC = ["docker","compose"]
PG = DC+["exec","-T","postgres"]
TABLES = "organizations assets asset_versions source_snapshots model_predictions risk_assessments alerts outbox reports events audit_logs".split()


def run(*args,data=None):
    return subprocess.run(args,input=data,stdout=subprocess.PIPE,check=True,timeout=90).stdout


def sample():
    containers = run(*DC,"ps","-q").decode().split()
    print("Resources",run("docker","stats","--no-stream","--format","{{.Name}} {{.CPUPerc}} {{.MemUsage}}",*containers).decode())


def load():
    with httpx.Client(base_url=BASE,headers=auth(),timeout=25,trust_env=False) as c:
        body = replay(c)
        site = c.post("/assets",json=dict(BODY,name="Load fixture")).raise_for_status().json()
        key = c.post("/api-keys",json=dict(scopes=["assets:read"])).raise_for_status().json()
        other = auth("b")
        methods = [
            lambda:c.get("http://127.0.0.1:3000/api/health",headers={"Authorization":""}),
            lambda:c.get("/assets"),
            lambda:c.get("/assets",headers={"Authorization":"Bearer "+key["secret"]}),
            lambda:c.post("/assessments",json=dict(asset_id=site["id"],storm_id=body["storm_id"],kind="historical")),
            lambda:c.post("/predictions/trajectory",json=body),
            lambda:c.post("/evaluate"),
            lambda:c.post("/reports",json=dict(kind="summary",format="pdf")),
            lambda:c.post("/reports",json=dict(kind="summary",format="csv")),
            lambda:c.get("/assets/"+site["id"],headers=other)]
        def request(i):
            index = i%len(methods)
            start = time.monotonic()
            r = methods[index]()
            assert r.status_code in ((404,) if index==8 else (200,201)),(index,r.status_code)
            return (time.monotonic()-start)*1000
        with ThreadPoolExecutor(1) as observer:
            for n in (1,5,10,20):
                start = time.monotonic()
                with ThreadPoolExecutor(n) as pool:
                    work = [pool.submit(request,i) for i in range(36)]
                    if n==20:
                        resources = observer.submit(sample)
                    with OWNER.connect() as db:
                        used = db.scalar(text("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()"))
                    samples = [task.result() for task in work]
                    ms = sorted(samples)
                duration = time.monotonic()-start
                print("MEDIANS ms clients",n,{name:round(statistics.median(samples[i::len(methods)]),2)
                      for i,name in enumerate(("health","assets","key","assessment","inference","evaluate","pdf","csv","denial"))})
                print("LOAD clients=%d requests=36 validated=36 unexpected=0 seconds=%.3f median_ms=%.2f p95_ms=%.2f rps=%.2f connections=%d" %
                      (n,duration,statistics.median(ms),ms[math.ceil(.95*len(ms))-1],36/duration,used))
            resources.result()
        c.delete("/api-keys/"+key["id"]).raise_for_status()


def inventory(db):
    with db.connect() as c:
        result = {table:c.scalar(text("SELECT count(*) FROM "+table)) for table in TABLES}
        assert all(result.values())
        assert c.scalar(text("SELECT postgis_version()"))
        assert c.scalar(text("SELECT bool_and(ST_IsValid(position)) FROM assets"))
        for content,digest in c.execute(text("SELECT content,checksum FROM reports")):
            assert sha256(content).hexdigest()==digest
        return result


def backup(root,cipher):
    start = time.monotonic()
    stamp = datetime.now(timezone.utc)
    raw = run(*PG,"pg_dump","-U","postgres","-Fc","-d","cyclone")
    manifest = dict(at=stamp.isoformat(),revision=run("git","rev-parse","HEAD").decode().strip(),
        secret_version="ephemeral-ci",retention_days=1,schema="006",counts=inventory(OWNER),
        database=sha256(raw).hexdigest(),objects=[])
    (root/"database.enc").write_bytes(cipher.encrypt(raw))
    with OWNER.connect() as c:
        assert c.scalar(text("SELECT version_num FROM alembic_version"))==manifest["schema"]
        for digest in c.scalars(text("SELECT DISTINCT checksum FROM source_snapshots")):
            assert re.fullmatch("[a-f0-9]{64}",digest)
            path = Path(os.environ["SNAPSHOT_DIR"])/digest
            blob = path.read_bytes() if path.is_file() else run(*DC,"run","--rm","--no-deps","-T",
                 "--entrypoint","cat","importer","/snapshots/raw/"+digest)
            assert sha256(blob).hexdigest()==digest
            (root/digest).write_bytes(cipher.encrypt(blob))
            manifest["objects"].append(digest)
    (root/"manifest.enc").write_bytes(cipher.encrypt(json.dumps(manifest).encode()))
    print("BACKUP seconds",round(time.monotonic()-start,3),"bytes",len(raw),"objects",len(manifest["objects"]))


def restore(root,cipher):
    start = time.monotonic()
    meta = json.loads(cipher.decrypt((root/"manifest.enc").read_bytes()))
    assert meta["revision"]==run("git","rev-parse","HEAD").decode().strip()
    raw = cipher.decrypt((root/"database.enc").read_bytes())
    assert sha256(raw).hexdigest()==meta["database"]
    dest = root/"restored"
    dest.mkdir(mode=0o700)
    for digest in meta["objects"]:
        assert re.fullmatch("[a-f0-9]{64}",digest)
        blob = cipher.decrypt((root/digest).read_bytes())
        assert sha256(blob).hexdigest()==digest
        (dest/digest).write_bytes(blob)
    run(*PG,"createdb","-U","postgres","rehearsal")
    run(*PG,"pg_restore","-U","postgres","--exit-on-error","-d","rehearsal",data=raw)
    db = create_engine(os.environ["MIGRATION_URL"].removesuffix("cyclone")+"rehearsal",hide_parameters=True)
    with db.begin() as c:
        c.execute(text("DELETE FROM sessions"))
        c.execute(text("DELETE FROM login_flows"))
        c.execute(text("UPDATE machine_keys SET revoked=true"))
        c.execute(text("UPDATE invites SET closed=true"))
    assert inventory(db)==meta["counts"]
    with db.connect() as c:
        assert c.scalar(text("SELECT count(*) FROM sessions"))==0
    print("RESTORE seconds",round(time.monotonic()-start,3),meta["counts"])
    os.environ["DATABASE_URL"]=os.environ["DATABASE_URL"].replace("127.0.0.1:15432/cyclone","postgres/rehearsal")
    assert os.environ["DATABASE_URL"].endswith("@postgres/rehearsal")
    id = run(*DC,"run","--no-deps","-d","-p","127.0.0.1:18100:8100","-e","DATABASE_URL","enterprise").decode().strip()
    assert re.fullmatch("[a-f0-9]{12,64}",id)
    try:
        with httpx.Client(base_url=BASE.replace("8100","18100"),headers=auth(),trust_env=False) as c:
            for _ in range(50):
                try:
                    if c.get("/ready").status_code==200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(.5)
            c.get("/ready").raise_for_status()
            evidence = c.get("/reports").raise_for_status().json()[0]
            path = "/reports/"+evidence["id"]+"/download"
            assert sha256(c.get(path).content).hexdigest()==evidence["checksum"]
            assert c.get(path,headers=auth("b")).status_code==404
            assert c.get("/audit-logs").json()
            assert c.get("/approvals").json()==httpx.get(BASE+"/approvals").json()
            worker = create_engine(os.environ["WORKER_URL"].removesuffix("cyclone")+"rehearsal")
            now = datetime.now(timezone.utc).replace(microsecond=0)+timedelta(minutes=5)
            assert tick(worker,now,73)==1
            assert tick(worker,now,73)==0
            assert c.get("/jobs").json()[0]["status"]=="succeeded"
            c.post("/evaluate").raise_for_status()
            assert c.post("/evaluate").json()["created"]==0
            print("Recovered runtime verified seconds",round(time.monotonic()-start,3))
    finally:
        run("docker","stop",id)


if __name__=="__main__":
    if (os.getenv("GITHUB_ACTIONS")!="true" or not re.fullmatch("cyclone_ci_[0-9]+_[0-9]+",os.environ["COMPOSE_PROJECT_NAME"])
            or not os.environ["MIGRATION_URL"].endswith("@127.0.0.1:15432/cyclone") or not __debug__):
        raise SystemExit("Dedicated CI project required")
    load()
    with OWNER.begin() as c:
        c.execute(text("INSERT INTO sessions VALUES('recovery-fixture','fixture','fixture','fixture',now()+interval '1 hour')"))
    with tempfile.TemporaryDirectory() as temp:
        cipher = Fernet(Fernet.generate_key())
        backup(Path(temp),cipher)
        restore(Path(temp),cipher)
