import copy
from datetime import datetime
import json
import os
from pathlib import Path
import time

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app import evaluation as ev
from app.enterprise import api
from app.enterprise.register import register
from check_assets import BASE, auth


def test_fixture():
    data = json.loads(Path("public/demo-storms.json").read_text())
    ev.validate(data)
    storms = data["storms"]
    split = ev.split(storms)
    assert len(split["held"])==2 and not set(split["held"]) & set(split["train"])
    later = ev.split(storms,"2020-01-01")
    for s in storms:
        if s["id"] in later["train"]:
            assert s["fixes"][-1]["time"]<"2020-01-01"
    crossing = ev.split(storms,storms[0]["fixes"][10]["time"][:10])
    assert storms[0]["id"] in crossing["excluded"]
    with pytest.raises(ValueError):
        ev.split([storms[0],dict(storms[0],provenance="held-out")])
    for changes in (dict(lat=float("nan")),dict(time="bad"),dict(time=storms[0]["fixes"][1]["time"]),dict(wind_kt=None)):
        broken = copy.deepcopy(data)
        broken["storms"][0]["fixes"][0].update(changes)
        with pytest.raises(ValueError):
            ev.validate(broken)
    with pytest.raises(ValueError):
        ev.validate(dict(data,storms=storms+storms))
    assert ev.distance((0,0),(0,1))==pytest.approx(111.19508,abs=.001)
    assert ev.metrics([-3,4])==dict(n=2,mean=.5,median=.5,mae=3.5,rmse=3.5355)


def test_registry():
    register(os.environ["EVAL_FILE"])
    versions = httpx.get(BASE+"/models").json()
    assert len(versions)==5 and not any(m["eligible"] for m in versions)
    assert next(m for m in versions if m["code"]=="wind")["artifact_sha256"] is None
    model = next(m for m in versions if m["code"]=="numpy")
    result = httpx.get(BASE+"/models/"+model["id"]+"/evaluations").json()[0]["evidence"]
    assert result["artifact"]==model["artifact_sha256"]
    assert {v["overall"]["n"] for v in result["metrics"].values()}=={304}  # (36 - 11 + 24 - 11) complete windows times eight leads
    with pytest.raises(ProgrammingError),api.engine.begin() as conn:
        conn.execute(text("UPDATE model_versions SET code='changed' WHERE code='numpy'"))


def replay(client):
    event = next(t for t in client.get("/storms").json() if t["name"]=="GAJA")
    rows = client.get("/storms/"+event["id"]+"/observations?limit=100").json()
    return dict(storm_id=event["id"],observation_id=sorted(rows,key=lambda x:x["observed_at"])[3]["id"])


def test_prediction():
    with httpx.Client(base_url=BASE,headers=auth(),timeout=15) as client:
        body = replay(client)
        path = "/predictions/trajectory"
        assert client.post(path,headers=auth("v"),json=body).status_code==403
        assert client.post(path,json=dict(body,model_path="untrusted")).status_code==422
        start = time.perf_counter()
        result = client.post(path,json=body)
        print("Replay POST ms",round((time.perf_counter()-start)*1000,2))
        assert result.status_code==201,result.text
        item = result.json()
        assert item["method"]=="trained-sequence-model" and item["evidence"]["runtime"]=="numpy"
        assert len(item["evidence"]["points"])==8
        assert datetime.fromisoformat(item["evidence"]["points"][0]["validAt"]).tzinfo
        url = "/predictions/"+item["id"]
        assert client.get(url).json()==item
        assert client.get(url,headers=auth("b")).status_code==404
        assert client.get("/predictions",headers=auth("b")).json()==[]
        assert len(client.get("/predictions").json())==1
