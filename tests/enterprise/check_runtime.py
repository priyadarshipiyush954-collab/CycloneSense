import io
import os
from uuid import uuid4

import httpx
import pytest

from app.enterprise import runtime
from app.enterprise.objects import PrivateManifests
from check_assets import BASE, auth


def test_profiles(monkeypatch):
    for mode in ("development","test","demonstration"):
        monkeypatch.setenv("APP_PROFILE",mode)
        assert runtime.validate()==mode
    monkeypatch.setenv("APP_PROFILE","production")
    with pytest.raises((ValueError,KeyError)):
        runtime.validate()
    for k in ("MIGRATION_URL","INGESTION_URL","OIDC_PUBLIC_KEY"):
        monkeypatch.delenv(k,None)
    for k,v in dict(DATABASE_URL=os.environ["DATABASE_URL"]+"?sslmode=verify-full",
            PUBLIC_ORIGIN="https://app.invalid",OIDC_CLIENT_ID="browser",
            OIDC_REDIRECT_URI="https://app.invalid/api/v1/auth/callback",
            OIDC_CLIENT_SECRET=str(uuid4())).items():
        monkeypatch.setenv(k,v)
    assert runtime.validate()=="production"
    monkeypatch.setenv("OIDC_REDIRECT_URI","https://wrong.invalid/api/v1/auth/callback")
    with pytest.raises(ValueError):
        runtime.validate()


def test_objects():
    class Fixture:
        def put_object(self,**args):
            self.args=args
        def get_object(self,**args):
            assert self.args["Key"]==args["Key"] and self.args["IfNoneMatch"]=="*"
            return dict(Body=io.BytesIO(self.args["Body"]),ServerSideEncryption=self.args["ServerSideEncryption"])
    org,key = uuid4(),uuid4()
    store = PrivateManifests(Fixture(),"isolated",org,7)
    digest = store.put(org,key,b"{}")
    assert store.read(org,key,digest)==b"{}"
    with pytest.raises(PermissionError):
        store.read(uuid4(),key,digest)
    with pytest.raises(PermissionError):
        store.put(org,"../",b"{}")
    with pytest.raises(ValueError):
        store.put(org,key,b"x"*262145)
    with pytest.raises(ValueError):
        store.read(org,key,"wrong")


def test_release():
    release = httpx.get(BASE+"/release").json()
    assert release["commit"]==os.environ["RELEASE_SHA"] and release["schema"]=="006"
    assert release["lock"]==runtime.identity()["lock"] and release["built"]
    assert httpx.get(BASE+"/metrics").status_code==401
    assert httpx.get(BASE+"/metrics",headers=auth("v")).status_code==403
    assert httpx.get(BASE+"/metrics",headers=auth()).json()["db"]
    paths = httpx.get(BASE.replace("/api/v1","/openapi.json")).json()["paths"]
    assert "/api/v1/metrics" not in paths
    for key in ("assets","storms","assessments","predictions/{id}","alerts","reports/{id}/download"):
        assert "/api/v1/"+key in paths
