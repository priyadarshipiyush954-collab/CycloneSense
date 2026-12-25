"""No hosted discovery or DB sockets. Fixture keys have process lifetime only."""
import base64
import certifi
from hashlib import sha256
import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient
import jwt
import pytest

from app.enterprise import access, api, runtime

ISS = "https://cognito-idp.ap-south-1.amazonaws.com/ap-south-1_Test"
DOMAIN = "https://fixture.auth.ap-south-1.amazoncognito.com"
AUD = "https://demo.invalid/api"
FRONT = "https://private.invalid"


@pytest.fixture
def pool(monkeypatch):
    for k in ("MIGRATION_URL","INGESTION_URL","OIDC_PUBLIC_KEY","RESEARCH_URL","ALLOWED_ORIGINS"):
        monkeypatch.delenv(k,raising=False)
    for k,v in dict(OIDC_CLIENT_ID="browser",OIDC_CLIENT_SECRET="fixture",OIDC_ISSUER=ISS,
                    OIDC_REDIRECT_URI=FRONT+"/api/v1/auth/callback",PUBLIC_ORIGIN=FRONT,
                    COGNITO_DOMAIN=DOMAIN,OIDC_AUDIENCE=AUD).items():
        monkeypatch.setenv(k,v)
    keys = [rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(2)]
    selected = [0]
    def sign(**overrides):
        now=int(time.time())
        claims=dict(iss=ISS,sub="a",client_id="browser",token_use="access",exp=now+600,iat=now,aud=AUD)
        claims.update(overrides)
        i=selected[0]
        return jwt.encode(claims,keys[i],algorithm="RS256",headers={"kid":str(i)})
    doc=dict(access.endpoints(),issuer=ISS)
    def fetch(url,**kwargs):
        if url==ISS+"/.well-known/openid-configuration":
            return doc
        assert url==ISS+"/.well-known/jwks.json"
        i=selected[0]
        return {"keys":[dict(jwt.algorithms.RSAAlgorithm.to_jwk(keys[i].public_key(),as_dict=True),kid=str(i))]}
    access.cache.clear()
    monkeypatch.setattr(access,"fetch",fetch)
    yield sign,selected,doc,fetch
    access.cache.clear()


@pytest.mark.parametrize("field",["issuer","authorization_endpoint","jwks_uri","token_endpoint"])
def test_exact_discovery(pool,field):
    doc=pool[2]
    for suffix in ("/extra","?next=evil","#fragment",".invalid"):
        original=doc[field]
        doc[field]+=suffix
        with pytest.raises(ValueError):
            access.provider()
        doc[field]=original


def test_rotation_and_claims(pool):
    sign,selected,_,_=pool
    assert access.verify(sign(),AUD)["sub"]=="a"
    selected[0]=1
    access.cache["at"]-=5
    assert access.verify(sign(),AUD)["sub"]=="a"
    for change in (dict(iss=ISS+"/"),dict(client_id="other"),dict(aud="browser"),
                   dict(aud=[AUD,"other"]),dict(exp=1),dict(token_use="id"),dict(token_use=None)):
        with pytest.raises((ValueError,jwt.PyJWTError)):
            access.verify(sign(**change),AUD)
    for change in (dict(nonce="other"),dict(token_use="access"),dict(azp="other")):
        with pytest.raises(ValueError):
            access.verify(sign(**dict(dict(nonce="n",token_use="id",aud="browser"),**change)),"browser","n")


def test_redirect_and_tls(pool,monkeypatch):
    monkeypatch.setenv("OIDC_REDIRECT_URI","https://other.invalid/api/v1/auth/callback")
    assert not access.managed()
    monkeypatch.setenv("OIDC_REDIRECT_URI",FRONT+"/api/v1/auth/callback")
    for k,v in dict(APP_PROFILE="staging",RELEASE_SHA="a"*40,BUILD_TIME="2026-12-23T00:00:00Z",
                    DEMO_ORIGIN_KEY="0"*64,PGSSLROOTCERT=certifi.where(),SCHEDULER_ENABLED="false").items():
        monkeypatch.setenv(k,v)
    url="postgresql+psycopg://cyclone_api:fixture@db.invalid/demo?sslmode="
    for mode in ("require","disable","verify-ca","verify-full&hostaddr=127.0.0.1"):
        monkeypatch.setenv("DATABASE_URL",url+mode)
        with pytest.raises(ValueError):
            runtime.validate()
    monkeypatch.setenv("DATABASE_URL",url+"verify-full")
    assert runtime.validate()=="staging"
    for key,value in [("PGSSLROOTCERT",__file__),("PGSSLROOTCERT",""),("DEMO_ORIGIN_KEY","bad"),
                      ("COGNITO_DOMAIN",""),("APP_PROFILE","development"),("RESEARCH_URL",FRONT),
                      ("PUBLIC_ORIGIN",FRONT+"/path"),("DATABASE_URL",url.replace("+psycopg","")+"verify-full")]:
        with monkeypatch.context() as m:
            m.setenv(key,value)
            with pytest.raises(ValueError):
                runtime.validate()
    for key in ("COGNITO_DOMAIN","DEMO_ORIGIN_KEY","PGSSLROOTCERT"):
        with monkeypatch.context() as m:
            m.delenv(key)
            with pytest.raises(ValueError):
                runtime.validate()
    monkeypatch.setenv("COGNITO_DOMAIN",DOMAIN+".evil.invalid")
    assert not access.managed()


def test_pkce_session(pool,monkeypatch):
    sign,_,doc,fetch=pool
    class DB:
        def execute(self,sql,params):
            if "INSERT INTO login_flows" in str(sql):
                self.flow=SimpleNamespace(verifier=params['v'],nonce=params['n'])
            if "INSERT INTO sessions" in str(sql):
                self.session=params
            return self
        def mappings(self):
            return self
        def first(self):
            return self.flow
    db=DB()
    params=parse_qs(urlsplit(access.login(db).headers["location"]).query)
    assert params["resource"]==[AUD]
    state=params["state"][0]
    req=SimpleNamespace(cookies={"__Host-flow":state})
    def exchange(url,**kwargs):
        if url!=doc["token_endpoint"]:
            return fetch(url,**kwargs)
        proof=sha256(kwargs["data"]["code_verifier"].encode()).digest()
        assert base64.urlsafe_b64encode(proof).decode().rstrip("=")==params["code_challenge"][0]
        return dict(id_token=sign(token_use="id",aud="browser",nonce=params["nonce"][0]),access_token=sign())
    monkeypatch.setattr(access,"fetch",exchange)
    with pytest.raises(HTTPException):
        access.callback(req,db,"wrong","code")
    res=access.callback(req,db,state,"code")
    assert res.status_code==303 and 0<db.session["ttl"]<=900
    assert len(res.headers.getlist("set-cookie"))==2
    assert api.signout().headers["location"].startswith(DOMAIN+"/logout?")
    assert parse_qs(urlsplit(api.signout().headers["location"]).query)["logout_uri"]==[FRONT+"/?view=welcome"]


def test_ingress(pool,monkeypatch):
    monkeypatch.setattr(api,"hosted",True)
    monkeypatch.setattr(api,"origin_key","0"*64)
    monkeypatch.setattr(api,"limiter",None)
    monkeypatch.setattr(api,"engine",None)
    with TestClient(api.app) as c:
        assert c.get("/api/v1/health").json()=={"alive":True}
        for path in ["ready","assets","reports/a/download","metrics","approvals","release","auth/login"]:
            for h in [{},{"x-forwarded-for":"127.0.0.1"},{"x-demo-origin":"wrong"},[("x-demo-origin","0"*64)]*2]:
                r=c.get("/api/v1/"+path,headers=h)
                assert r.status_code==403 and r.headers["cache-control"]=="no-store"
        c.headers["x-demo-origin"]="0"*64
        flags=c.get("/api/v1/approvals").json()
        assert len(flags)==9 and not any(i["eligible"] for i in flags)
        for path in ["invitations/accept","predictions/trajectory","notification-channels"]:
            assert c.post("/api/v1/"+path).status_code==403
