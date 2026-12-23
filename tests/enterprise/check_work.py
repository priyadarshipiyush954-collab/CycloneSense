from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import time
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import create_engine, text

from app.enterprise import delivery, worker
from check_assets import BASE, OWNER, BODY, auth


def test_adapters():
    for address in ("127.0.0.1","169.254.169.254","10.0.0.1","::1","fd00::1","fe80::1","::ffff:127.0.0.1"):
        with pytest.raises(ValueError):
            delivery.destination(delivery.TEST_URL,["8.8.8.8",address])
    for url in ("http://sink.invalid/events","https://user@sink.invalid/events","https://other.invalid"):
        with pytest.raises(ValueError):
            delivery.destination(url,["8.8.8.8"])
    payload = dict(id=str(uuid4()),distance_km=12,classification="historical_best_track")
    key = os.urandom(32)
    def send(ip,host,path,headers,raw,**opts):
        assert ip=="8.8.8.8" and not opts["redirects"]
        assert headers["X-Signature"]==hmac.new(key,b"123."+raw,hashlib.sha256).hexdigest()
        seen=set()
        assert delivery.verify_test_receipt(headers,raw,key,123,seen)
        assert not delivery.verify_test_receipt(headers,raw,key,123,seen)
        assert not delivery.verify_test_receipt(headers,raw,key,424,set())
        return 204,b""
    delivery.webhook(payload,123,send,["8.8.8.8"],key)
    with pytest.raises(ValueError):
        delivery.webhook(payload,123,lambda *a,**kw:(302,b""),["8.8.8.8"],key)
    delivery.email(payload,"pilot@example.invalid",delivery.Sink)
    with pytest.raises(ValueError):
        delivery.email(payload,"malformed",delivery.Sink)


def test_automation():
    with httpx.Client(base_url=BASE,headers=auth(),timeout=15) as c:
        site = c.post("/assets",json=dict(BODY,name="Synthetic automation")).json()
        storm = c.get("/predictions").json()[0]["storm_id"]
        request = dict(asset_id=site["id"],storm_id=storm,kind="historical")
        a = c.post("/assessments",json=request).json()
        rule = dict(name="Replay only",asset=site["id"],storm=storm,kind="historical",threshold=500)
        assert c.post("/alert-rules",headers=auth("b"),json=rule).status_code==422
        assert c.post("/alert-rules",json=dict(rule,kind="current")).status_code==422
        assert c.post("/alert-rules",json=rule).status_code==200
        start = time.perf_counter()
        with ThreadPoolExecutor(6) as pool:
            responses = list(pool.map(lambda i:c.post("/evaluate"),range(8)))
        print("Eight concurrent evaluations ms",1000*(time.perf_counter()-start))
        assert sum(r.json()["created"] for r in responses)==1
        event = c.get("/alerts").json()[0]
        assert event["delivery"]=="inbox" and event["assessment"]==a["id"]
        assert event["evidence"]["classification"]=="historical_best_track"
        path = "/alerts/"+event["id"]
        assert c.get(path,headers=auth("b")).status_code==404
        assert c.post(path+"/acknowledge",headers=auth("v")).status_code==403
        assert c.post(path+"/acknowledge").status_code==200
        assert c.get(path).json()["status"]=="acknowledged"
        assert c.post("/evaluate").json()["created"]==0
        channel = dict(kind="email-test",enabled=True)
        assert c.post("/notification-channels",json=channel).status_code==200
        assert c.post("/notification-channels",json=channel,headers=auth("b")).status_code==403
        assert len(c.get("/notification-channels",headers=auth("b")).json())==1
        assert c.post("/alert-rules",json=dict(rule,channel="email-test")).status_code==200
        with OWNER.begin() as db:
            actor = db.scalar(text("INSERT INTO users(issuer,subject) VALUES('urn:worker','fixture') RETURNING id"))
            db.execute(text("INSERT INTO worker_assignments VALUES(:org,:actor)"),dict(org=site["org_id"],actor=actor))
        engine = create_engine(os.environ["WORKER_URL"])
        now = datetime.now(timezone.utc)
        start = time.perf_counter()
        with ThreadPoolExecutor(4) as pool:
            assert sum(pool.map(lambda i:worker.tick(engine,now,300),range(4)))==1
        print("Four worker ticks ms",1000*(time.perf_counter()-start))
        assert c.get("/jobs").json()[0]["status"]=="succeeded"
        with engine.begin() as db:
            db.execute(text("SELECT set_config('app.org',:org,true)"),dict(org=c.get("/organizations",headers=auth("b")).json()[0]["id"]))
            assert db.scalar(text("SELECT count(*) FROM assets"))==0
        recent = c.get("/alerts").json()[0]
        assert recent["delivery"]=="test_received"
        with OWNER.connect() as db:
            x = dict(org=site["org_id"],actor=actor,rid=uuid4(),principal=None)
            db.execute(text("DELETE FROM attempts WHERE delivery IN (SELECT id FROM outbox WHERE alert=:id)"),recent)
            db.execute(text("UPDATE outbox SET status='pending',attempts=0,due=:now WHERE alert=:id"),dict(recent,now=now))
            def timeout(*args):
                raise TimeoutError("private transport detail")
            for step in range(3):
                clock = now+timedelta(minutes=step*2)
                assert delivery.process(db,x,clock,timeout)==1
                assert delivery.process(db,x,clock,timeout)==0
            row = db.execute(text("SELECT status,failure FROM outbox WHERE alert=:id"),recent).first()
            assert tuple(row)==("failed","transport_unavailable")
        with OWNER.connect() as db:
            db.execute(text("UPDATE feed_health SET snapshot_id=NULL WHERE snapshot_id=:snapshot_id"),a)
            from app.enterprise.automation import supersede
            supersede(db,dict(org=site["org_id"]))
            assert db.scalar(text("SELECT status FROM alerts WHERE id=:id"),recent)=="superseded"
        assert c.post("/alerts/"+recent["id"]+"/resolve").status_code==200
        assert c.patch("/assets/"+site["id"],headers={"If-Match":'"1"'},json=dict(lat=16)).status_code==200
        assert c.get(path).json()["status"]=="superseded"
        base = c.get("/predictions").json()[0]
        assert c.post("/assessments",json=dict(request,kind="prediction",prediction_id=base["id"])).status_code==201
        assert c.post("/alert-rules",json=dict(rule,kind="prediction",threshold=2000)).status_code==200
        assert c.post("/evaluate").json()["created"]==1
        assert c.get("/alerts").json()[0]["evidence"]["classification"]=="experimental_prediction"
