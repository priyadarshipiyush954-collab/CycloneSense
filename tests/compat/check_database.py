"""Disposable Linux CI only. Fixture admin is separate from migration and API identities."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import ssl
import statistics
import subprocess
import time

from cryptography.fernet import Fernet
import httpx
import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from check_assets import auth, BASE, BODY, OWNER


def test_tls_and_roles():
    url=make_url(os.environ["DATABASE_URL"])
    assert url.host=="127.0.0.1" and url.database=="cyclone" and url.query["sslmode"]=="verify-full"
    with OWNER.connect() as c:
        assert c.scalar(text("SHOW server_version_num")).startswith("16")
        assert c.scalar(text("SELECT postgis_lib_version()"))=="3.4.6"
        assert c.scalar(text("SELECT version_num FROM alembic_version"))=="006"
        assert c.scalar(text("SELECT count(*) FROM pg_proc WHERE prosecdef AND proowner='cyclone_identity'::regrole"))==5
        assert c.scalar(text("SELECT bool_and(relforcerowsecurity) FROM pg_class WHERE relrowsecurity AND relnamespace='public'::regnamespace"))
        assert c.scalar(text("SELECT count(*) FROM pg_roles WHERE rolname IN ('migrator','cyclone_identity','cyclone_api') AND NOT rolsuper AND NOT rolbypassrls"))==3
    with create_engine(url).connect() as c:
        assert c.scalar(text("SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()"))
        assert not c.scalar(text("""SELECT rolcreaterole OR rolcreatedb OR
             has_schema_privilege('public','CREATE') OR pg_has_role('cyclone_identity','MEMBER')
             FROM pg_roles WHERE rolname=current_user"""))
    for change in [dict(host="wrong.invalid",hostaddr="127.0.0.1"),dict(sslrootcert=os.environ["BAD_CA"])]:
        args=dict(url.translate_connect_args(username="user",database="dbname"),**url.query)
        args.update(change)
        with pytest.raises(psycopg.OperationalError,match="certificate|does not match"):
            psycopg.connect(**args,connect_timeout=3)


def reuse(url):
    engine=create_engine(url,pool_size=1,max_overflow=0)
    pid=None
    with OWNER.connect() as db:
        orgs=dict(db.execute(text("""SELECT subject,org_id FROM users JOIN organization_memberships
            ON users.id=user_id WHERE subject IN ('a','b')""")).all())
    for sub,commit in [("a",True),("b",False),("a",False),("b",True),("a",True)]:
        with engine.connect() as c:
            current=c.scalar(text("SELECT pg_backend_pid()"))
            assert pid is None or pid==current
            pid=current
            for setting in ("app.iss","app.org","app.sub"):
                assert not c.scalar(text("SELECT current_setting(:key,true)"),dict(key=setting))
            assert not c.scalar(text("SELECT count(*) FROM assets"))
            c.execute(text("""SELECT set_config('app.iss',:iss,true),set_config('app.sub',:sub,true),
                set_config('app.org',:org,true)"""),dict(iss=os.environ["OIDC_ISSUER"],sub=sub,org=str(orgs[sub])))
            assert set(c.scalars(text("SELECT org_id FROM assets")))=={orgs[sub]}
            assert set(c.scalars(text("SELECT org_id FROM reports")))<= {orgs[sub]}
            c.commit() if commit else c.rollback()
    engine.dispose()


def test_synthetic_pilot():
    with httpx.Client(base_url=BASE,headers=auth(),timeout=10) as c:
        storm,=c.get("/storms").raise_for_status().json()
        assert storm["code"]=="synthetic" and not storm["eligible"]
        site=c.post("/assets",json=dict(BODY,lon=180,lat=0)).raise_for_status().json()
        body=dict(asset_id=site["id"],storm_id=storm["id"],kind="historical")
        assessment=c.post("/assessments",json=body).raise_for_status().json()
        assert assessment["distance_km"]<0.001 and not assessment["evidence"]["eligible"]
        c.post("/alert-rules",json=dict(name="Synthetic",asset=site["id"],storm=storm["id"],
               threshold=50,kind="historical")).raise_for_status()
        assert c.post("/evaluate").json()["created"]==1
        assert c.post("/evaluate").json()["created"]==0
        alert,=c.get("/alerts").json()
        assert alert["delivery"]=="inbox"
        c.post("/alerts/"+alert["id"]+"/acknowledge").raise_for_status()
        for fmt in ("csv","pdf"):
            report=c.post("/reports",json=dict(kind="screening",format=fmt,assessment=assessment["id"])).raise_for_status().json()
            path="/reports/"+report["id"]+"/download"
            assert sha256(c.get(path).raise_for_status().content).hexdigest()==report["checksum"]
            assert c.get(path,headers=auth("b")).status_code in (403,404)
        assert c.get("/audit-logs?action=report.create").json()
        assert c.get("/metrics",headers=auth("v")).status_code==403
        assert c.get("/metrics").json()["db"]
        assert c.get("/ready").json()["database"]
    reuse(os.environ["DATABASE_URL"])


def test_bounded_proxy_load():
    tls=ssl.create_default_context(cafile=os.environ["PGSSLROOTCERT"])
    with httpx.Client(verify=tls,headers=auth(),timeout=8,trust_env=False) as c:
        def get(_):
            start=time.monotonic()
            assert c.get("https://127.0.0.1:18443/api/v1/assets").raise_for_status().json()["items"]
            return (time.monotonic()-start)*1000
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(get,range(32)))
        print("TLS asset GET n=32 clients=4 median_ms",statistics.median(results),"max_ms",max(results))


def test_recovery():
    container=os.environ["COMPAT_PG"]
    assert container.startswith("compat-pg-") and os.environ["GITHUB_ACTIONS"]=="true"
    def run(*cmd,data=None):
        return subprocess.run(["docker","exec","-i",container,*cmd],input=data,stdout=subprocess.PIPE,
                              check=True,timeout=90).stdout
    key=Fernet(Fernet.generate_key())
    archive=key.encrypt(run("pg_dump","-U","postgres","-Fc","cyclone"))
    run("createdb","-U","postgres","recovered")
    run("pg_restore","-U","postgres","-d","recovered","--exit-on-error",data=key.decrypt(archive))
    restored=create_engine(OWNER.url.set(database="recovered"))
    with restored.begin() as db:
        db.execute(text("DELETE FROM sessions"))
        db.execute(text("UPDATE machine_keys SET revoked=true"))
        rows=db.execute(text("SELECT content,checksum FROM reports")).all()
        assert len(rows)==2 and all(sha256(data).hexdigest()==digest for data,digest in rows)
        assert db.scalar(text("SELECT count(*) FROM alerts WHERE status='acknowledged'"))==1
        assert db.scalar(text("SELECT bool_and(ST_IsValid(position)) FROM assets"))
    reuse(make_url(os.environ["DATABASE_URL"]).set(database="recovered"))
