import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import httpx
import jwt
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from app.enterprise import api

BASE = "http://127.0.0.1:8100/api/v1"
BODY = {"name":"Synthetic pier","kind":"Port","lat":14,"lon":81}
OWNER = create_engine(os.environ["MIGRATION_URL"])
KEY = Path(os.environ["TEST_KEY"]).read_bytes()


def token(sub="a", **options):
    claims = {"sub":sub,"iss":os.environ["OIDC_ISSUER"],"aud":os.environ["OIDC_AUDIENCE"],"exp":int(time.time())+900}
    return jwt.encode({**claims,**options},KEY,algorithm="RS256")


def auth(subject="a", **extra):
    return {"Authorization":"Bearer "+token(subject),**extra}


@pytest.fixture(scope="module")
def tenants():
    a,b = uuid4(),uuid4()
    with OWNER.begin() as conn:
        for org in (a,b):
            conn.execute(text("INSERT INTO organizations VALUES (:id,'Fixture')"),{"id":org})
        for sub,org,role in [("a",a,"owner"),("b",b,"analyst"),("v",a,"viewer")]:
            user = conn.scalar(text("INSERT INTO users(issuer,subject) VALUES (:iss,:sub) RETURNING id"),
                               {"iss":os.environ["OIDC_ISSUER"],"sub":sub})
            conn.execute(text("INSERT INTO organization_memberships VALUES(:o,:u,:r)"),{"o":org,"u":user,"r":role})
    Path(os.environ["TEST_KEY"]+".token").write_text(token())
    return str(a),str(b)


def test_authentication(tenants):
    with httpx.Client(base_url=BASE) as client:
        assert client.get("/me").status_code == 401
        for bad in (token(exp=1),token(iss="invalid"),token(aud="other"),token()+"invalid","bogus"):
            result = client.get("/me",headers={"Authorization":"Bearer "+bad})
            assert result.status_code == 401 and result.json()["request_id"] == result.headers["x-request-id"]
        assert client.get("/assets",headers=auth("unknown")).status_code == 403
        assert client.post("/assets",headers=auth("v"),json=BODY).status_code == 403
        assert client.get("/organizations/"+tenants[1],headers=auth()).status_code == 404
        assert client.get("/assets",headers=auth(**{"X-Organization":tenants[1]})).status_code == 403
        assert client.get("/organizations",headers=auth()).json()[0]["id"] == tenants[0]
        assert client.get("/me",headers=auth()).json()["organizations"][0]["role"]=="owner"


def test_crud(tenants):
    with httpx.Client(base_url=BASE,headers=auth()) as client:
        for invalid in ({"lat":91},{"lon":181},{"name":" "},{"kind":"Unknown"},{"org_id":tenants[1]},{"lat":"NaN"}):
            assert client.post("/assets",json={**BODY,**invalid}).status_code == 422
        assert client.get("/assets?limit=101").status_code == 422
        created = client.post("/assets",json=BODY)
        assert created.status_code==201, created.text
        target = "/assets/"+created.json()["id"]
        assert client.get(target,headers=auth("v")).json()["lat"] == 14
        tag = {"If-Match":'"1"'}
        assert client.patch(target,headers=tag,json={"lat":0}).json()["version"] == 2
        assert client.delete(target,headers=tag).status_code == 412
        assert client.delete(target,headers={"If-Match":'"2"'}).status_code == 204
        assert client.get(target).status_code==404
        with OWNER.connect() as conn:
            for table in ("audit_logs","asset_versions"):
                assert conn.scalar(text(f"SELECT count(*) FROM {table} WHERE asset_id=:id"),{"id":created.json()["id"]})==3


def test_isolation(tenants):
    with httpx.Client(base_url=BASE) as client:
        for sub in ("a","b"):
            for i in range(2):
                result = client.post("/assets",headers=auth(sub),json=dict(BODY,name=f"Fixture {sub}{i}"))
                assert result.status_code==201
        target = "/assets/"+result.json()["id"]
        tag = auth(**{"If-Match":'"1"'})
        assert client.get(target,headers=tag).status_code==404
        assert client.patch(target,headers=tag,json={"name":"Changed"}).status_code==404
        assert client.delete(target,headers=tag).status_code==404
        assert client.get("/assets?q=b1",headers=tag).json()["items"] == []
        def read(sub):
            page = client.get("/assets?limit=1&offset=0",headers=auth(sub)).json()
            assert page["more"] and page["items"][0]["org_id"] == tenants[int(sub=="b")]
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(read,"ab"*15))
    with api.engine.begin() as conn:
        assert conn.scalar(text("SELECT row_security_active('assets')"))
        assert not conn.scalar(text("SELECT rolbypassrls OR rolsuper FROM pg_roles WHERE rolname=current_user"))
        assert conn.scalar(text("SELECT count(*) FROM assets"))==0
        conn.execute(text("SELECT set_config('app.iss',:iss,true),set_config('app.sub','a',true),set_config('app.org',:b,true)"),
                     {"iss":os.environ["OIDC_ISSUER"],"b":tenants[1]})
        assert conn.scalar(text("SELECT count(*) FROM assets"))==0
    with api.engine.connect() as conn:
        assert not conn.scalar(text("SELECT current_setting('app.org',true)"))


def test_constraints(tenants):
    with OWNER.connect() as conn:
        assert conn.scalar(text("SELECT postgis_version()"))
        assert conn.scalar(text("SELECT count(*) FROM pg_indexes WHERE indexname IN ('assets_geo','observations_geo','forecast_points_geo') AND indexdef ILIKE '%gist%'"))==3
    for org,lat in [(uuid4(),12),(tenants[0],91),(tenants[0],float("nan"))]:
        with pytest.raises(IntegrityError), OWNER.begin() as conn:
            conn.execute(text("INSERT INTO assets(org_id,name,kind,lat,lon) VALUES (:o,'Rollback','Port',0,0)"),{"o":tenants[0]})
            conn.execute(text("INSERT INTO assets(org_id,name,kind,lat,lon) VALUES (:o,'Invalid','Port',:lat,0)"),{"o":org,"lat":lat})
    with OWNER.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM assets WHERE name='Rollback'"))==0
