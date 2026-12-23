from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
import os
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine, text

from app.enterprise.adapters import MAX, Reject, download, normalize, utc
from app.enterprise.catalog import classify
from app.enterprise.ingest import Local, run
from app.enterprise import ingest

DB = create_engine(os.environ["INGESTION_URL"])
BASE = "http://127.0.0.1:8100/api/v1"
# Reserve event 100 for the CLI smoke test that runs after this suite.
RAW = Path("tests/enterprise/gdacs.json").read_bytes().replace(b'"eventid":100', b'"eventid":101')
CODE = "gdacs-demo"


def fixture(**changes):
    body = json.loads(RAW)
    body["features"][0]["properties"].update(changes)
    return json.dumps(body).encode()


def status():
    data = httpx.get(BASE+"/feed-health")
    assert data.status_code==200, data.text
    return next(s for s in data.json() if s["code"]==CODE)


def test_transport():
    delays = []
    def timeout(request):
        raise httpx.ReadTimeout("timeout")
    with httpx.Client(transport=httpx.MockTransport(timeout)) as client:
        with pytest.raises(Reject,match="provider_timeout"):
            download(client,delays.append)
    assert len(delays)==2
    responses = iter([httpx.Response(429,headers={"Retry-After":"4"}),
                      httpx.Response(200,stream=httpx.ByteStream(RAW))])
    with httpx.Client(transport=httpx.MockTransport(lambda req: next(responses))) as client:
        assert download(client,delays.append)==RAW and delays[-1]>=4


@pytest.mark.parametrize("raw",[b"{",b"{}",b"x"*(MAX+1),fixture(datemodified="bad"),
    RAW.replace(b"[88,17]",b"[188,17]"),RAW.replace(b"[88,17]",b"[88,NaN]"),
    RAW.replace(b"[88,17]",b"[Infinity,17]"),fixture(severitydata={"severity":301,"severityunit":"kt"})],ids=["json","schema","size","time","position","nan","infinity","wind"])
def test_rejection(raw):
    with pytest.raises(Reject):
        normalize(CODE,raw)


def test_normalization():
    event = normalize(CODE,fixture(datemodified=None,severitydata={"severity":12,"severityunit":"other"}))[0]
    assert event["kt"] is None and event["original"]==12 and event["modified"] is None
    assert normalize(CODE,RAW)[0]["kt"]==pytest.approx(50)
    now = utc()
    row = dict(last_success=now,failure=None,deadline=now+timedelta(seconds=1),complete=True,absence=True,last_count=0)
    assert classify(row,now)==("healthy",0)
    assert classify(dict(row,absence=False),now)==("healthy",None)
    assert classify(dict(row,failure="offline"),now)==("degraded",None)
    assert classify(row,now+timedelta(minutes=1))==("stale",None)


def test_storage(tmp_path):
    store = Local(tmp_path)
    path = tmp_path/store.put(RAW)
    assert path.read_bytes()==RAW
    path.write_bytes(b"tampered")
    with pytest.raises(Reject,match="snapshot_integrity"):
        store.put(RAW)


def test_history():
    store = Local(os.environ["SNAPSHOT_DIR"])
    first = run(DB,"ibtracs",store)
    assert first["inserted"]==160,first
    assert run(DB,"ibtracs",store)["inserted"]==0
    with pytest.raises(Reject,match="archive_checksum"):
        normalize("ibtracs",Path("public/demo-storms.json").read_bytes()+b" ")


def test_publication(tmp_path,monkeypatch):
    store = Local(os.environ["SNAPSHOT_DIR"])
    def submit(raw):
        return run(DB,CODE,store,retrieve=lambda *_:raw)
    def failed(*args):
        raise Reject("provider_timeout")
    assert status()["state"]=="unknown"
    run(DB,CODE,store,retrieve=failed)
    assert status()["state"]=="unavailable"
    assert submit(b'{"type":"FeatureCollection","features":[]}')["failure"] is None
    assert status()["last_count"]==0 and status()["current_count"] is None
    with ThreadPoolExecutor(3) as pool:
        result = list(pool.map(submit,[RAW]*3))
        assert sorted(r["inserted"] for r in result)==[0,0,1],result
    correction = fixture(episodeid=2,datemodified="2026-01-02T12:00:00Z",eventname="Correction")
    assert submit(correction)["inserted"]==1
    accepted = status()
    assert accepted["state"]=="degraded" and accepted["current_count"] is None
    assert submit(RAW)["failure"]=="older_revision"
    assert submit(b"{}")["failure"]=="invalid_schema"
    run(DB,CODE,store,retrieve=failed)
    for key in ("last_count","snapshot_id","last_success"):
        assert status()[key]==accepted[key]
    assert status()["failure"]=="provider_timeout"
    assert submit(correction)["inserted"]==0 and status()["failure"] is None
    original = ingest.publish
    def broken(conn,params,rows):
        original(conn,params,rows)
        conn.execute(text("SELECT 1/0"))
    monkeypatch.setattr(ingest,"publish",broken)
    assert submit(fixture(episodeid=3,datemodified="2026-01-03T12:00:00Z"))["failure"]=="publication_error"
    with DB.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM observations o JOIN storms s ON s.id=o.storm_id WHERE external_id='101'"))==2
    assert status()["snapshot_id"]==accepted["snapshot_id"]
    monkeypatch.setattr(ingest,"publish",original)
    assert submit(correction)["failure"] is None


def test_consumer():
    headers = {"Authorization":"Bearer "+Path(os.environ["TEST_KEY"]+".token").read_text()}
    with httpx.Client(base_url=BASE,headers=headers) as client:
        assert len(client.get("/sources").json())==7
        storms = client.get("/storms").json()
        assert len(storms)==7
        for event in storms:
            url = "/storms/"+event["id"]
            assert client.get(url).json()==event
            rows = client.get(url+"/observations?limit=100").json()
            assert client.get(url+"/forecasts").json()==[]
            if event["code"]=="ibtracs":
                assert rows[0]["classification"]=="historical_best_track" and rows[0]["observed_at"]
            else:
                assert len(rows)==2 and rows[0]["classification"]=="synthetic_example"
                assert rows[0]["observed_at"] is None and rows[0]["wind_unit"]=="km/h"
