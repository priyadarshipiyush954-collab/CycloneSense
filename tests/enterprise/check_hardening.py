from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

import httpx
from sqlalchemy import text

from app.enterprise import api, access, spatial
from check_assets import BASE, auth


def test_release_security():
    for bad in ("http://id.invalid","https://user@id.invalid","https://127.0.0.1","https://id.invalid/?redirect=x"):
        assert not access.trusted(bad)
    assert not access.trusted("https://id.invalid#redirect")
    web = httpx.get("http://127.0.0.1:3000/")
    assert "frame-ancestors 'none'" in web.headers["content-security-policy"]
    assert web.headers["x-content-type-options"]=="nosniff"
    assert httpx.post(BASE+"/reports",content=b" "*66000).status_code==413
    with httpx.Client(base_url=BASE,headers=auth()) as c:
        other = c.get("/organizations",headers=auth("b")).json()[0]["id"]
        assert c.get("/usage",headers={"X-Organization":other}).status_code==403
        assert c.get("/usage").headers["cache-control"]=="no-store"
        assert not any(r["eligible"] or r["approval_date"] for r in c.get("/approvals").json())
    with api.engine.connect() as c:
        assert not c.scalar(text("""SELECT has_table_privilege('alembic_version','UPDATE')
             OR has_schema_privilege('public','CREATE') OR rolbypassrls OR rolsuper
             FROM pg_roles WHERE rolname=current_user"""))
        assert not c.scalar(text("SELECT count(*) FROM reports"))


def test_science():
    now = datetime.now(timezone.utc)
    layer = spatial.HazardLayer(provider="fixture",product="flood",revision="1",bounds=(70,0,90,25),
        valid_at=now,expires=now+timedelta(hours=1),quality="reviewed",resolution_m=10,units="m",datum=None,
        nodata="NA",authorization="synthetic",sha256="0"*64)
    assert not layer.metadata_ready(now)
    layer.datum="fixture"
    assert layer.metadata_ready(now) and not layer.eligible and not layer.metadata_ready(layer.expires)
    report = json.loads(Path(os.environ["EVAL_FILE"]).read_text())
    assert sorted(len(s["windows"]) for s in report["by_storm"].values())==[13,25]
    print("Storm MAE",[(k,v["methods"]["numpy"]["overall"]["mae"]) for k,v in report["by_storm"].items()])
