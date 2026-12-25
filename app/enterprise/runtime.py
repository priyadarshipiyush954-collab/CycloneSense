"""Release policy for the enterprise ASGI process."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import re
from time import monotonic

from sqlalchemy.engine import make_url
from sqlalchemy import text
from . import access, saas, catalog

counts = Counter()


def validate():
    mode = os.getenv("APP_PROFILE","development")
    if mode not in {"development","test","demonstration","staging","production"}:
        raise ValueError("invalid profile")
    if mode in ("staging","production"):
        db = make_url(os.environ["DATABASE_URL"])
        origin = os.environ["PUBLIC_ORIGIN"]
        if access.cognito() and (not Path(os.getenv("PGSSLROOTCERT", "")).is_file()
                or set(db.query) != {"sslmode"} or os.getenv("RESEARCH_URL")
                or os.getenv("FIXTURE_INGESTION", "false") != "false"):
            raise ValueError("private demo requires a CA and isolated services")
        if not (db.username=="cyclone_api" and db.host and db.database and db.password and
                db.query.get("sslmode")=="verify-full" and access.managed()
                and os.getenv("OIDC_REDIRECT_URI")==origin+"/api/v1/auth/callback"
                and os.getenv("ALLOWED_ORIGINS","") in ("",origin)
                and not os.getenv("OIDC_PUBLIC_KEY") and os.getenv("OIDC_CLIENT_SECRET")
                and not os.getenv("MIGRATION_URL") and not os.getenv("INGESTION_URL")
                and os.getenv("SCHEDULER_ENABLED","false")=="false"
                and re.fullmatch("[0-9a-f]{40}",os.getenv("RELEASE_SHA",""))
                and datetime.fromisoformat(os.environ["BUILD_TIME"]).tzinfo):
            raise ValueError("unsafe hosted configuration")
    return mode


def identity():
    lock = Path("requirements/locks/enterprise-linux.txt")
    return dict(profile=os.getenv("APP_PROFILE","development"),commit=os.getenv("RELEASE_SHA"),
        built=os.getenv("BUILD_TIME"),version=os.getenv("APP_VERSION"),artifact_policy=1,
        schema="006",lock=sha256(lock.read_bytes()).hexdigest())


def record(request,response,start):
    status = response.status_code
    elapsed = round((monotonic()-start)*1000,2)
    counts[str(status)]+=1
    if status>=400 and request.url.path=="/api/v1/reports":
        counts["report_errors"]+=1
    logging.getLogger("uvicorn.error").info(json.dumps(dict(request=str(request.state.rid),
        status=status,duration_ms=elapsed,service="enterprise")))


def install(app,T,DB,engine):
    @app.get("/api/v1/release")
    def release() -> dict:
        return identity()

    @app.get("/api/v1/metrics",include_in_schema=False)
    def metrics(x=T,c=DB) -> dict:
        saas.owner(x)
        row = c.execute(text("""SELECT max(completed) AS heartbeat,
           count(*) FILTER(WHERE status='failed') AS failures FROM jobs
           WHERE org_id=:org AND started>now()-interval '1 day'"""),x).mappings().one()
        pending = c.scalar(text("SELECT count(*) FROM outbox WHERE org_id=:org AND status IN ('pending','retry')"),x)
        return dict(http=dict(counts),pool_used=engine.pool.checkedout(),db=True,worker=dict(row),
                    pending=pending,feeds={h.code:h.state for h in catalog.health(c)},release=identity())
