from concurrent.futures import ThreadPoolExecutor
import hashlib
import base64
import os
import time
from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from fastapi import HTTPException
import httpx
import jwt
import pytest
from sqlalchemy import text

from app.enterprise import api, access
from check_assets import auth, BASE, OWNER, token


def test_upgrade_and_identity(monkeypatch):
    with OWNER.connect() as c:
        assert c.scalar(text("SELECT count(*) FROM assets WHERE name='Legacy site'"))==1
    issuer = os.environ["OIDC_ISSUER"]
    aud = os.environ["OIDC_AUDIENCE"]
    monkeypatch.setenv("OIDC_CLIENT_ID","browser")
    monkeypatch.setenv("OIDC_REDIRECT_URI","https://app.invalid/api/v1/auth/callback")
    keys = [rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(2)]
    index = 0
    def signed(audience,**kw):
        return jwt.encode(dict(iss=issuer,sub="a",aud=audience,iat=int(time.time()),exp=int(time.time())+600,**kw),
            keys[index],algorithm="RS256",headers={"kid":str(index)})
    def fetch(url,**kw):
        if url.endswith("configuration"):
            return dict(issuer=issuer,jwks_uri=issuer+"/keys",authorization_endpoint=issuer+"/login",token_endpoint=issuer+"/token")
        if url.endswith("keys"):
            return dict(keys=[dict(jwt.algorithms.RSAAlgorithm.to_jwk(keys[index].public_key(),as_dict=True),kid=str(index))])
        verifier = kw["data"]["code_verifier"]
        assert base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")==params["code_challenge"][0]
        return dict(id_token=signed("browser",nonce=params["nonce"][0]))
    monkeypatch.setattr(access,"fetch",fetch)
    with TestClient(api.app,base_url="https://app.invalid/api/v1/",follow_redirects=False) as client:
        params = parse_qs(urlsplit(client.get("auth/login").headers["location"]).query)
        assert client.get("auth/callback?code=a&state=bad").status_code==401
        assert client.get("auth/callback?code=a&state="+params["state"][0]).status_code==303
        assert client.get("me").status_code==200
        assert client.post("auth/logout").status_code==403
        csrf = client.get("auth/session").json()["csrf"]
        assert client.post("auth/logout",headers={"X-CSRF":csrf}).status_code==204
        assert client.get("me").status_code==401
        params = parse_qs(urlsplit(client.get("auth/login").headers["location"]).query)
        assert client.get("auth/callback?code=a&state="+params["state"][0]).status_code==303
        with OWNER.begin() as db:
            db.execute(text("UPDATE sessions SET expires=now()"))
        assert client.get("me").status_code==401
        index = 1
        access.cache["at"]-=5
        assert client.get("me",headers={"Authorization":"Bearer "+signed(aud)}).status_code==200
        for bad in (signed("browser"),signed(aud,nbf=int(time.time())+600),jwt.encode({"sub":"a"},None,algorithm="none")):
            assert client.get("me",headers={"Authorization":"Bearer "+bad}).status_code==401
        access.cache.clear()
        monkeypatch.setattr(access,"fetch",lambda url: {} if url.endswith("keys") else fetch(url))
        assert client.get("me",headers={"Authorization":"Bearer "+signed(aud)}).status_code==401
        monkeypatch.setattr(access,"fetch",lambda *a: (_ for _ in ()).throw(ValueError()))
        assert client.get("auth/login").status_code==503
        assert client.get("me",headers={"Authorization":"Bearer "+signed(aud)}).status_code==401


def test_administration():
    with httpx.Client(base_url=BASE,headers=auth()) as c:
        org = c.get("/organizations").json()[0]["id"]
        path = "/organizations/"+org+"/members"
        assert c.get(path,headers=auth("b")).status_code==403
        assert c.get(path,headers=auth("v")).status_code==403
        owner = next(r["member"] for r in c.get(path).json() if r["role"]=="owner")
        assert c.delete(path+"/"+owner).status_code==409
        def invitation():
            return c.post("/invitations",json=dict(subject="fixture-user",role="viewer")).json()["test_token"]
        def accept(secret,user="fixture-user"):
            return c.post("/invitations/accept",headers=auth(user),json=dict(token=secret))
        expired = invitation()
        with OWNER.begin() as db:
            db.execute(text("UPDATE invites SET expires=now() WHERE digest=:d"),dict(d=access.digest(expired)))
        assert accept(expired).status_code==403
        secret = invitation()
        assert accept(secret,"b").status_code==403
        assert accept(secret).status_code==200 and accept(secret).status_code==403
        target = path+"/"+next(r["member"] for r in c.get(path).json() if r["subject"]=="fixture-user")
        assert c.patch(target,headers=auth("fixture-user"),json=dict(role="owner")).status_code==403
        assert c.patch(target,json=dict(role="analyst")).status_code==200
        assert c.delete(target).status_code==200
        assert c.get("/assets",headers=auth("fixture-user")).status_code==403
        assert c.get("/audit-logs?action=invite.accept").json()
        assert c.get("/audit-logs",headers=auth("b")).status_code==403


def test_machine():
    with httpx.Client(base_url=BASE,headers=auth()) as c:
        path = "/api-keys"
        payload = dict(scopes=["assets:read"])
        assert c.post(path,headers=auth("b"),json=payload).status_code==403
        key = c.post(path,json=payload).json()
        url = path+"/"+key["id"]
        h = {"Authorization":"Bearer "+key["secret"]}
        start = time.perf_counter()
        assert c.get("/assets").status_code==200
        print("User ms",1000*(time.perf_counter()-start))
        start = time.perf_counter()
        assert c.get("/assets",headers=h).status_code==200
        print("Key ms",1000*(time.perf_counter()-start))
        assert c.get("/storms",headers=h).status_code==403 and c.get(path,headers=h).status_code==403
        other = c.get("/organizations",headers=auth("b")).json()[0]["id"]
        assert c.get("/assets",headers={**h,"X-Organization":other}).status_code==403
        assert key["secret"] not in c.get(path).text+c.get("/audit-logs").text
        with OWNER.begin() as db:
            assert db.scalar(text("SELECT digest FROM machine_keys WHERE id=:id"),key)==access.digest(key["secret"])
        rotated = c.post(url+"/rotate").json()
        assert c.get("/assets",headers=h).status_code==401
        assert c.delete(path+"/"+rotated["id"]).status_code==200
        assert c.get("/assets",headers={"Authorization":"Bearer "+rotated["secret"]}).status_code==401
        key = c.post(path,json=payload).json()
        with OWNER.begin() as db:
            db.execute(text("UPDATE machine_keys SET expires=now() WHERE id=:id"),key)
        assert c.get("/assets",headers={"Authorization":"Bearer "+key["secret"]}).status_code==401


def test_atomic(monkeypatch):
    monkeypatch.setenv("RATE_PER_MINUTE","3")
    def count(i):
        try:
            access.rate(api.limiter,"test")
            return 1
        except HTTPException as e:
            assert e.status_code==429
            return 0
    with ThreadPoolExecutor(6) as pool:
        assert sum(pool.map(count,range(10)))==3
    with httpx.Client(base_url=BASE,headers=auth()) as c:
        org = c.get("/organizations").json()[0]["id"]
        with OWNER.begin() as db:
            db.execute(text("UPDATE profiles SET limits=jsonb_set(limits,'{keys}','2') WHERE name='Demo'"))
        def create(i):
            return c.post("/api-keys",json=dict(scopes=["assets:read"]))
        with ThreadPoolExecutor(6) as pool:
            responses = list(pool.map(create,range(8)))
        assert sorted(r.status_code for r in responses)==[200]*2+[429]*6
        for r in responses:
            if r.status_code==200:
                c.delete("/api-keys/"+r.json()["id"])
        with OWNER.begin() as db:
            db.execute(text("UPDATE profiles SET limits=jsonb_set(limits,'{keys}','4') WHERE name='Demo'"))
        assert c.get("/usage").json()["used"]["keys"]==0
