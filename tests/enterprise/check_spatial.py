from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import time

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.enterprise import api, spatial as geo
from check_assets import BASE, BODY, OWNER, auth

NOW = datetime.now(timezone.utc)


def fix(x, y, hours=0):
    return dict(lon=x, lat=y, time=NOW+timedelta(hours=hours))


def test_wgs84():
    with OWNER.connect() as conn:
        def hit(x,y,points,r=250):
            return geo.closest(conn,x,y,geo.parts(points),r)
        origin = [fix(0,0)]
        assert hit(0,0,origin).km == 0
        # WGS84 semi-major axis times pi/180. GeographicLib reference for 80N.
        assert hit(1,0,origin).km == pytest.approx(111.319491,abs=.00001)
        assert hit(1,80,[fix(0,80)]).km == pytest.approx(19.39325,abs=.001)
        assert hit(1,0,origin,111.320).inside and not hit(1,0,origin,111.319).inside
        arc = [fix(179,0),fix(-179,0,6)]
        assert hit(180,0,arc).km < .001 and hit(0,0,arc).km > 19000
        assert hit(0,1,[fix(-1,0),fix(1,0,6)]).km == pytest.approx(110.5744,abs=.002)
        assert hit(0,0,[fix(-1,0),fix(1,0,12)]).km > 111


def test_validation():
    for points in ([],[fix(0,0)]*2,[fix(1,1,1),fix(2,2)],[fix(181,0)],[fix(None,0)],
                   [fix(0,float("nan"))],[fix(0,90),fix(1,-90,1)],[dict(fix(0,0),time=None)]):
        with pytest.raises(HTTPException):
            geo.parts(points)
    layer = geo.HazardLayer(product="wind",provider="fixture",revision="test",valid_at=NOW,
        bounds=(70,5,80,20),resolution_m=1000,units="kt",datum=None,nodata="NA",
        authorization="synthetic",sha256="0"*64)
    assert layer.coverage(75,10)=="covered" and not layer.eligible
    assert layer.coverage(75,10,True)=="unknown" and layer.coverage(81,10)=="outside"


def test_screening():
    with httpx.Client(base_url=BASE,headers=auth(),timeout=15) as client:
        pred = client.get("/predictions").json()[0]
        site = client.post("/assets",json=dict(BODY,name="Synthetic screening")).json()
        path = "/assessments"
        target = "/assets/"+site["id"]
        body = dict(asset_id=site["id"],storm_id=pred["storm_id"],kind="historical")
        assert client.get("/hazard-layers").json()["status"]=="unavailable"
        assert client.post(path,json=dict(body,kind="current")).status_code==503
        assert client.post(path,json=dict(body,radius_km=0)).status_code==422
        assert client.post(path,json=body,headers=auth("v")).status_code==403
        assert client.post(path,json=body,headers=auth("b")).status_code==404
        demo = next(s for s in client.get("/storms").json() if s["code"]=="gdacs-demo")
        assert client.post(path,json=dict(body,storm_id=demo["id"])).status_code==422
        start = time.perf_counter()
        result = client.post(path,json=body)
        print("Historical screening POST ms",round((time.perf_counter()-start)*1000,2))
        assert result.status_code==201,result.text
        record = result.json()
        e = record["evidence"]
        print("Synthetic site GAJA km",record["distance_km"],"sample",e["sample"],"segment end",e["segment_end"])
        assert len(e["points"])==36 and e["coverage"]=="covered" and not e["eligible"]
        assert e["physical_hazard"] is e["loss"] is e["vulnerability"] is None
        assert e["classification"]=="historical_best_track"
        url = path+"/"+record["id"]
        assert client.get(url).json()==record
        assert client.get(url,headers=auth("b")).status_code==404
        forecast = dict(body,kind="prediction",prediction_id=pred["id"])
        other = client.get("/assets",headers=auth("b")).json()["items"][0]
        assert client.post(path,json=dict(forecast,asset_id=other["id"]),headers=auth("b")).status_code==404
        replay = client.post(path,json=forecast).json()
        assert replay["freshness"]=="retrospective prediction"
        assert replay["evidence"]["classification"]=="experimental_prediction"
        print("Synthetic site replay km",replay["distance_km"])
        query = "/storms/"+body["storm_id"]+"/nearby-assets?radius_km=2000"
        assert site["id"] in {r["id"] for r in client.get(query).json()["items"]}
        assert site["id"] not in {r["id"] for r in client.get(query,headers=auth("b")).json()["items"]}
        def submit(sub):
            if sub=="a":
                assert client.post(path,json=body).status_code==201
            else:
                assert client.get(path,headers=auth("b")).json()==[]
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(submit,"ab"*6))
        assert len(client.get(target+path).json())==8
        with OWNER.connect() as conn:  # changes rolled back on close
            ctx = dict(org=site["org_id"])
            conn.execute(text("UPDATE feed_health SET snapshot_id=NULL WHERE snapshot_id=:snap"),dict(snap=record["snapshot_id"]))
            assert geo.history(conn,ctx,1,0,id=record["id"])[0]["freshness"]=="superseded"
            conn.rollback()
            conn.execute(text("""DELETE FROM snapshot_observations WHERE observation_id=:fix"""),
                         dict(fix=e["points"][2]["id"]))
            assert geo.track(conn,ctx,body["storm_id"],"historical",None)[1]["coverage"]=="partial"
            conn.execute(text("DELETE FROM risk_assessments WHERE id=:id"),dict(id=record["id"]))
        assert client.get(url).json()==record
        assert client.patch(target,headers={"If-Match":'"1"'},json=dict(lat=15)).status_code==200
        revised = client.get(url).json()
        assert revised["freshness"]=="superseded" and revised["asset_version"]==1
        assert revised["evidence"]==e
    with api.engine.connect() as conn:
        for table in ("risk_assessments","model_predictions"):
            assert conn.scalar(text("SELECT row_security_active(:name)"),dict(name=table))
            assert conn.scalar(text("SELECT count(*) FROM "+table))==0


def test_current_position_expiry_and_rollback():
    # Uncommitted synthetic provider contract in a disposable owner transaction.
    with OWNER.connect() as conn:
        source = conn.scalar(text("""INSERT INTO data_sources
          (code,provider,product,scope,classification,method,schema_name,data_types,ttl_minutes)
          VALUES('fixture-current','fixture','test','test','provider_reported','fixture','test','test',30)
          RETURNING id"""))
        args = dict(source=source, digest="0"*64)
        args["snapshot"] = conn.scalar(text("""INSERT INTO source_snapshots(source_id,checksum,content_type,received_at)
            VALUES(:source,:digest,'fixture',now()) RETURNING id"""),args)
        args["storm"] = conn.scalar(text("""INSERT INTO storms(source_id,external_id,name)
            VALUES(:source,'test','Synthetic current') RETURNING id"""),args)
        conn.execute(text("""INSERT INTO feed_health(source_id,last_attempt,last_success,deadline,snapshot_id,complete,policy)
            VALUES(:source,now(),now(),now()+interval '30 minutes',:snapshot,true,'fixture')"""),args)
        args["fix"] = conn.scalar(text("""INSERT INTO observations
            (storm_id,snapshot_id,record_key,fingerprint,observed_at,lat,lon,qc)
            VALUES(:storm,:snapshot,'test',:digest,now(),14,81,'test') RETURNING id"""),args)
        conn.execute(text("INSERT INTO snapshot_observations VALUES(:snapshot,:fix)"),args)
        with httpx.Client(base_url=BASE,headers=auth()) as client:
            site = client.post("/assets",json=dict(BODY,name="Synthetic expiry",lat=15)).json()
        ctx = dict(actor=conn.scalar(text("SELECT id FROM users WHERE subject='a'")),org=site["org_id"],rid=uuid4())
        body = geo.Screen(asset_id=site["id"],storm_id=args["storm"],kind="current")
        first = geo.assess(conn,ctx,body)
        assert first["freshness"]=="current" and 110 < first["distance_km"] < 112
        conn.execute(text("UPDATE feed_health SET deadline=now()-interval '1 hour' WHERE source_id=:source"),args)
        assert geo.history(conn,ctx,1,0,id=first["id"])[0]["freshness"]=="stale"
        with pytest.raises(HTTPException) as exc:
            geo.assess(conn,ctx,body)
        assert exc.value.status_code==503
        conn.rollback()
        assert not conn.scalar(text("SELECT count(*) FROM risk_assessments WHERE id=:id"),dict(id=first["id"]))
