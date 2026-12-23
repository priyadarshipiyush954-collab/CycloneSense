"""Independent ASGI entry point. No ML imports or startup migrations."""
from time import monotonic
from urllib.parse import urlencode
from fastapi.responses import RedirectResponse
from . import runtime
import os
import hmac
import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter
from . import access, saas, automation, reports
from . import catalog, predictions, spatial
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

hosted = runtime.validate() in ("staging","production")
origin_key = os.getenv("DEMO_ORIGIN_KEY", "")
if hosted and not re.fullmatch("[0-9a-f]{64}", origin_key):
    raise ValueError("private origin authentication required")
app = FastAPI(title="CycloneSense Enterprise", version="1",
    docs_url=None if hosted else "/docs",redoc_url=None,openapi_url=None if hosted else "/openapi.json",
    description="Use a signed bearer access token or an expiring scoped machine key. Select membership with X-Organization. Managed cookie writes require X-CSRF. Pages default to 25 and cap at 100 where supported. Read-only machine scopes are assets:read, storms:read, assessments:read, predictions:read and reports:read. Alerts and writes require user access. Check /usage for UTC allowances. Rate limits depend on RATE_PER_MINUTE. Read /sources and /feed-health before use. See docs/enterprise/batch-05-production-launch/04_PRODUCT_ONBOARDING_DOCUMENTATION_AND_PILOT.md for requests. Screening is geometric. Consult /approvals for source restrictions.",
    responses={code:{"description":summary,"content":{"application/json":{"example":{"code":"request_error","request_id":"UUID"}}}}
        for code,summary in ((401,"Authentication required"),(403,"Role or scope denied"),(404,"No visible record"),
        (422,"Invalid input"),(429,"Rate or quota exceeded. Inspect Retry-After and usage."),(503,"Capability unavailable"))})
prefix = "/api/v1"
origins = [x.strip() for x in os.getenv("ALLOWED_ORIGINS", "").split(",") if x.startswith(("https://","http://localhost:", "http://127.0.0.1:"))]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET","POST","PATCH","DELETE"],
                   allow_headers=["Authorization","Content-Type","If-Match","X-Organization"])
url = os.getenv("DATABASE_URL")
engine = create_engine(url, pool_size=4, max_overflow=2, pool_pre_ping=True, hide_parameters=True,
                       connect_args={"connect_timeout": 4, "options":"-c timezone=UTC -c statement_timeout=5000"}) if url else None


limiter = create_engine(url,hide_parameters=True,pool_size=3,max_overflow=2,pool_pre_ping=True,connect_args={"connect_timeout":4}) if url else None

def error(request, status, code):
    return JSONResponse(headers={"Retry-After":"60"} if status==429 else {},content={"code":code, "request_id":str(request.state.rid)}, status_code=status)


@app.middleware("http")
async def request_id(request: Request, call_next):
    start = monotonic()
    request.state.rid = uuid4()
    try:
        if hosted and not (request.method == "GET" and request.url.path == prefix+"/health"):
            supplied = request.headers.getlist("x-demo-origin")
            if len(supplied) != 1 or not hmac.compare_digest(
                supplied[0].encode("latin-1"), origin_key.encode("ascii")
            ):
                raise HTTPException(403, "origin_denied")
        if hosted and access.cognito() and request.method != "GET" and request.url.path.startswith(
                (prefix+"/predictions",prefix+"/invitations",prefix+"/notification-channels")):
            raise HTTPException(403,"demo_disabled")
        if request.method in ("POST","PATCH","DELETE"):
            size = request.headers.get("content-length","0")
            if not size.isdigit() or int(size)>65536 or "transfer-encoding" in request.headers:
                raise HTTPException(413,"request_too_large")
        if request.url.path not in (prefix+"/health",prefix+"/ready"):
            from starlette.concurrency import run_in_threadpool
            await run_in_threadpool(access.rate,limiter,"peer:"+request.client.host,4 if "/auth/" in request.url.path else 1)
        response = await call_next(request)
    except HTTPException as exc:
        response = error(request,exc.status_code,exc.detail)
    except SQLAlchemyError:
        response = error(request,503,"database_unavailable")
    except Exception:
        response = error(request, 500, "internal_error")
    response.headers["X-Request-ID"] = str(request.state.rid)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Cache-Control"] = "no-store"
    if hosted:
        response.headers["Strict-Transport-Security"]="max-age=31536000"
    runtime.record(request,response,start)
    return response


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(request, exc.status_code, exc.detail)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(request, 422, "invalid_input")


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return error(request, 409, "constraint_conflict") if isinstance(exc, IntegrityError) else error(request,503,"database_unavailable")


def database():
    if engine is None:
        raise HTTPException(503,"database_unconfigured")
    with engine.begin() as conn:
        safe = conn.scalar(text("""SELECT current_user='cyclone_api' AND NOT rolsuper AND NOT rolbypassrls
            AND row_security_active('assets') FROM pg_roles WHERE rolname=current_user"""))
        if not safe:
            raise HTTPException(503,"unsafe_database_role")
        yield conn


DB = Depends(database, scope="function")


def identity(request: Request,token: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),conn=DB):
    who = access.authenticate(request,token,conn)
    access.rate(limiter,"subject:"+who[0]+":"+who[1])
    return who


@app.get(prefix+"/auth/login")
def login(conn=DB):
    return access.login(conn)


@app.get(prefix+"/auth/callback")
def callback(request: Request,state:str,code:str,conn=DB):
    return access.callback(request,conn,state,code)


@app.get(prefix+"/auth/session")
def session(request: Request,who=Depends(identity,scope="function"),conn=DB):
    d = access.bind(conn,request.cookies.get(access.cookie,""))
    expiry = conn.scalar(text("SELECT expires FROM sessions WHERE digest=:d"),dict(d=d))
    if not expiry or not hasattr(request.state,"csrf"):
        raise HTTPException(401,"session_required")
    return {"csrf":request.state.csrf,"expires":expiry}


@app.post(prefix+"/auth/logout")
def logout(request: Request,who=Depends(identity,scope="function"),conn=DB):
    conn.execute(text("DELETE FROM sessions WHERE digest=:d"),dict(d=access.bind(conn,request.cookies.get(access.cookie,""))))
    response = (JSONResponse({"signout": "/api/v1/auth/signout"})
                if access.cognito() else Response(status_code=204))
    response.delete_cookie(access.cookie,secure=True,httponly=True)
    return response


@app.get(prefix+"/auth/signout")
def signout():
    if not access.cognito() or not access.managed():
        raise HTTPException(404, "unavailable")
    params = urlencode(dict(client_id=os.environ["OIDC_CLIENT_ID"],
                                   logout_uri=os.environ["PUBLIC_ORIGIN"]+"/?view=welcome"))
    return RedirectResponse(os.environ["COGNITO_DOMAIN"]+"/logout?"+params,303)


def member(who=Depends(identity), conn=DB):
    conn.execute(text("SELECT set_config('app.iss',:iss,true),set_config('app.sub',:sub,true)"),
                 {"iss":who[0], "sub":who[1]})
    rows = conn.execute(text("""SELECT u.id AS actor,o.id,o.name,m.role FROM users u
        JOIN organization_memberships m ON m.user_id=u.id JOIN organizations o ON o.id=m.org_id
        WHERE u.issuer=:iss AND u.subject=:sub ORDER BY o.id LIMIT 101"""), {"iss":who[0],"sub":who[1]}).mappings().all()
    if not rows:
        raise HTTPException(403,"membership_required")
    return rows


class Organization(BaseModel):
    id: UUID
    name: str
    role: str


class Me(BaseModel):
    id: UUID
    organizations: list[Organization]


@app.get(prefix+"/me")
def me(rows=Depends(member, scope="function")) -> Me:
    return Me(id=rows[0].actor, organizations=[Organization.model_validate(r) for r in rows[:100]])


@app.get(prefix+"/organizations")
def organizations(rows=Depends(member, scope="function")) -> list[Organization]:
    return [Organization.model_validate(r) for r in rows[:100]]


@app.get(prefix+"/organizations/{org_id}")
def organization(org_id: UUID, rows=Depends(member, scope="function")) -> Organization:
    for row in rows:
        if row.id == org_id:
            return Organization.model_validate(row)
    raise HTTPException(404,"not_found")


def tenant(request: Request, x_organization: UUID | None = Header(None), rows=Depends(member, scope="function"), conn=DB):
    machine = getattr(request.state,"machine",None)
    if machine:
        if x_organization and machine.org!=x_organization:
            raise HTTPException(403,"wrong_organization")
        x_organization = machine.org
        access.rate(limiter,"key:"+str(machine.id))
    if x_organization is None and len(rows)>1:
        raise HTTPException(400,"choose_organization")
    row = next((r for r in rows if x_organization is None or x_organization == r.id),None)
    if not row:
        raise HTTPException(403,"membership_required")
    if request.method != "GET" and row.role not in ("owner","analyst"):
        raise HTTPException(403,"read_only")
    conn.execute(text("SELECT set_config('app.org',:id,true)"),{"id":str(row.id)})
    x = dict(org=row.id,actor=row.actor,rid=request.state.rid,role=row.role,principal=machine.id if machine else None)
    access.rate(limiter,"org:"+str(row.id))
    if machine:
        conn.execute(text("UPDATE machine_keys SET last_used=now() WHERE org_id=:org AND id=:principal"),x)
    metric = request.url.path.split("/")[3]
    if request.method=="POST" and metric in ("assessments","predictions","reports"):
        access.rate(limiter,metric+str(row.id),5)
        saas.consume(conn,x,metric)
    if machine:
        saas.consume(conn,x,"requests")
    return x


Kind = Literal["Port","Warehouse","Logistics terminal","Industrial facility","Coastal infrastructure"]
Name = Annotated[str,Field(min_length=1,max_length=100)]
Lat = Annotated[float,Field(ge=-90,le=90,strict=True)]
Lon = Annotated[float,Field(ge=-180,le=180,strict=True)]


class Changes(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    name: Name | None = None
    kind: Kind | None = None
    lat: Lat | None = None
    lon: Lon | None = None


class Create(Changes):
    name: Name
    kind: Kind
    lat: Lat
    lon: Lon


class Asset(Create):
    id: UUID
    org_id: UUID
    version: int
    created_at: datetime
    updated_at: datetime


class Portfolio(BaseModel):
    items: list[Asset]
    more: bool


FIELDS = "id,org_id,name,kind,lat,lon,version,created_at,updated_at"
WHERE = " WHERE id=:id AND org_id=:org AND NOT archived"
T = Depends(tenant, scope="function")
Limit = Annotated[int,Query(ge=1,le=100)]
Offset = Annotated[int,Query(ge=0,le=100000)]


@app.get(prefix+"/assets")
def assets(q: Annotated[str,Query(max_length=100)]="", kind: Kind | None=None,
           limit: Limit=25, offset: Offset=0, ctx=T, conn=DB) -> Portfolio:
    rows = conn.execute(text(f"""SELECT {FIELDS} FROM assets WHERE org_id=:org AND NOT archived
        AND strpos(lower(name),lower(:q))>0 AND (CAST(:kind AS text) IS NULL OR kind=:kind)
        ORDER BY created_at DESC,id LIMIT :n OFFSET :offset"""),
        dict(ctx,q=q,kind=kind,n=limit+1,offset=offset)).mappings().all()
    return Portfolio(items=[Asset.model_validate(r) for r in rows[:limit]],more=len(rows)>limit)


def get(conn, params, lock=False):
    row = conn.execute(text(f"SELECT {FIELDS} FROM assets"+WHERE+(" FOR UPDATE" if lock else "")),params).mappings().first()
    if row is None:
        raise HTTPException(404,"not_found")
    return Asset.model_validate(row)


@app.get(prefix+"/assets/{id}")
def asset(id: UUID, ctx=T, conn=DB) -> Asset:
    return get(conn,dict(ctx,id=id))


def record(conn, params, action):
    saas.audit(conn,params,"asset."+action,params["id"])
    conn.execute(text("""INSERT INTO asset_versions(org_id,asset_id,actor,version,document)
      SELECT org_id,id,:actor,version,to_jsonb(a)-'position' FROM assets a WHERE id=:id AND org_id=:org"""),params)
    conn.execute(text("""INSERT INTO audit_logs(org_id,asset_id,actor,action,request_id)
      VALUES (:org,:id,:actor,:action,:rid)"""),dict(params,action=action))


@app.post(prefix+"/assets",status_code=201)
def create(body: Create, ctx=T, conn=DB) -> Asset:
    saas.capacity(conn,ctx,"assets")
    params = dict(ctx,id=uuid4(),**body.model_dump())
    conn.execute(text("INSERT INTO assets(id,org_id,name,kind,lat,lon) VALUES(:id,:org,:name,:kind,:lat,:lon)"),params)
    record(conn,params,"create")
    return get(conn,params)


def locked(conn, ctx, id, tag):
    row = get(conn,dict(ctx,id=id),True)
    if tag != f'"{row.version}"':
        raise HTTPException(412,"version_conflict")
    return row


@app.patch(prefix+"/assets/{id}")
def update(id: UUID, body: Changes, if_match: str=Header(), ctx=T, conn=DB) -> Asset:
    changes = body.model_dump(exclude_unset=True)
    if not changes or None in changes.values():
        raise HTTPException(422,"invalid_input")
    params = dict(ctx,**locked(conn,ctx,id,if_match).model_dump())
    params.update(changes)
    conn.execute(text("""UPDATE assets SET name=:name,kind=:kind,lat=:lat,lon=:lon,
        version=version+1,updated_at=now()"""+WHERE),params)
    record(conn,params,"update")
    return get(conn,params)


@app.delete(prefix+"/assets/{id}",status_code=204)
def archive(id: UUID, if_match: str=Header(), ctx=T, conn=DB):
    locked(conn,ctx,id,if_match)
    params = dict(ctx,id=id)
    conn.execute(text("UPDATE assets SET archived=true,version=version+1,updated_at=now()"+WHERE),params)
    record(conn,params,"archive")
    return Response(status_code=204)


@app.get(prefix+"/health")
def health() -> dict[str,bool]:
    return {"alive":True}


@app.get(prefix+"/ready")
def ready(conn=DB) -> dict[str,bool]:
    if conn.scalar(text("SELECT version_num FROM alembic_version")) != "006":
        raise HTTPException(503,"migration_required")
    return {"database":True}


@app.get(prefix+"/capabilities")
def capabilities() -> dict[str,bool]:
    return {"identityConfigured":(all(access.config()) and not os.getenv("OIDC_CLIENT_ID")) or access.managed(),"managed":access.managed(),"databaseConfigured":engine is not None}


@app.get(prefix+"/sources")
def sources(conn=DB) -> list[catalog.Source]:
    return conn.execute(text("SELECT * FROM data_sources ORDER BY code")).mappings().all()


@app.get(prefix+"/feed-health")
def feed_health(conn=DB) -> list[catalog.Health]:
    return catalog.health(conn)


@app.get(prefix+"/storms")
def storms(limit: Limit=25, offset: Offset=0, ctx=T, conn=DB) -> list[catalog.Storm]:
    return conn.execute(text(catalog.STORMS+" ORDER BY t.id LIMIT :n OFFSET :offset"),
                        dict(n=limit,offset=offset)).mappings().all()


@app.get(prefix+"/storms/{id}")
def detail(id: UUID,ctx=T,conn=DB) -> catalog.Storm:
    return catalog.storm(conn,id)


@app.get(prefix+"/storms/{id}/observations")
def observations(id: UUID,limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> list[catalog.Observation]:
    return catalog.records(conn,id,limit,offset,"observations")


@app.get(prefix+"/storms/{id}/forecasts")
def forecasts(id: UUID,limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> list[catalog.Forecast]:
    return catalog.records(conn,id,limit,offset,"forecasts")


@app.get(prefix+"/models")
def registry(conn=DB) -> list[dict]:
    return [dict(r) for r in conn.execute(text("SELECT * FROM model_versions ORDER BY code")).mappings()]


@app.get(prefix+"/models/{id}")
def model(id: UUID,conn=DB) -> dict:
    return predictions.one(conn,"model_versions",id)


@app.get(prefix+"/models/{id}/evaluations")
def evaluations(id: UUID,limit: Limit=10,offset: Offset=0,conn=DB) -> list[dict]:
    model(id,conn)
    return [dict(r) for r in conn.execute(text("""SELECT * FROM model_evaluations WHERE version_id=:id
        ORDER BY created_at DESC LIMIT :n OFFSET :offset"""),dict(id=id,n=limit,offset=offset)).mappings()]


@app.post(prefix+"/predictions/trajectory",status_code=201)
def trajectory(body: predictions.Replay,ctx=T,conn=DB) -> dict:
    result = dict(predictions.predict(conn,ctx,body))
    saas.audit(conn,ctx,"prediction.create",result["id"])
    return result


@app.get(prefix+"/predictions/{id}")
def prediction(id: UUID,ctx=T,conn=DB) -> dict:
    return predictions.one(conn,"model_predictions",id,ctx)


@app.get(prefix+"/predictions")
def prediction_list(limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> list[dict]:
    return [dict(r) for r in conn.execute(text("""SELECT * FROM model_predictions WHERE org_id=:org
      ORDER BY generated_at DESC,id LIMIT :n OFFSET :offset"""),dict(ctx,n=limit,offset=offset)).mappings()]


@app.post(prefix+"/assessments",status_code=201)
def assess(body: spatial.Screen,ctx=T,conn=DB) -> dict:
    result = spatial.assess(conn,ctx,body)
    saas.audit(conn,ctx,"assessment.create",result["id"])
    return result


@app.get(prefix+"/assessments")
def assessments(limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> list[dict]:
    return spatial.history(conn,ctx,limit,offset)


@app.get(prefix+"/assessments/{id}")
def assessment(id: UUID,ctx=T,conn=DB) -> dict:
    return spatial.history(conn,ctx,1,0,id=id)[0]


@app.get(prefix+"/assets/{id}/assessments")
def site_history(id: UUID,limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> list[dict]:
    return spatial.history(conn,ctx,limit,offset,asset=id)


@app.get(prefix+"/storms/{id}/nearby-assets")
def nearby(id: UUID,kind: Literal["current","historical","prediction"]="historical",
           prediction_id: UUID | None=None,radius_km: float=Query(250,ge=1,le=2000,allow_inf_nan=False),
           limit: Limit=25,offset: Offset=0,ctx=T,conn=DB) -> dict:
    return spatial.nearby(conn,ctx,id,kind,prediction_id,radius_km,limit,offset)


@app.get(prefix+"/hazard-layers")
def layers(ctx=T) -> dict:
    return {"status":"unavailable","eligible":False,"layers":[]}


@app.get(prefix+"/approvals")
def approvals() -> list[dict]:
    return [dict(capability=name,engineering=state,scientific="unvalidated",
                 authorization="unresolved",eligible=False,owner=None,approval_date=None,limitation=note,
                 evidence_required="Independent validation and documented source rights for "+name,
                 review="Reassess on source, model, domain or permission change")
            for name,state,note in (
              ("provider monitoring","conditional","Event centroids lack timed fixes"),
              ("historical replay","available","Small retrospective archive"),
              ("experimental trajectory","conditional","Two labeled held-out storms"),
              ("geometric proximity","available","Distance only"),
              ("physical hazard","unavailable","No authorized hazard field"),
              ("vulnerability","unavailable","No validated response model"),
              ("financial loss","unavailable","No economic model"),
              ("operational notifications","disabled","Isolated adapters only"),
              ("commercial source use","blocked","Rights unresolved"))]


router = APIRouter(prefix=prefix)
saas.install(router,T,DB,identity)
automation.install(router,T,DB)
reports.install(router,T,DB)
app.include_router(router)
runtime.install(app,T,DB,engine)
