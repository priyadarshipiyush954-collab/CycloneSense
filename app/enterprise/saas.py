import secrets
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, Depends, Request, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from . import access


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid",str_strip_whitespace=True)


class Profile(Input):
    name: str = Field(min_length=1,max_length=100)
    plan: Literal["Demo","Pilot","Enterprise"]


class Role(Input):
    role: Literal["owner","analyst","viewer"]


class Invite(Role):
    subject: str = Field(min_length=1,max_length=255)


class Accept(Input):
    token: str = Field(min_length=32,max_length=128)


class Key(Input):
    scopes: list[str] = Field(min_length=1,max_length=5)
    days: int = Field(default=30,ge=1,le=90)


def owner(ctx,org=None):
    if ctx["role"]!="owner" or org and org!=ctx["org"] or ctx["principal"]:
        raise HTTPException(403,"owner_required")


def audit(c,x,action,resource):
    c.execute(text("""INSERT INTO events(org_id,actor,action,resource,request_id,principal)
      VALUES(:org,:actor,:action,:resource,:rid,:principal)"""),dict(x,action=action,resource=resource))


def limits(c,x):
    return c.execute(text("""SELECT plan,limits,date_trunc('month',now())+interval '1 month' AS reset_at
      FROM organizations o JOIN profiles p ON o.plan=p.name WHERE o.id=:org"""),x).mappings().one()


def capacity(c,x,metric):
    c.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(CAST(:org AS text),0))"),x)
    tables = {"assets":"assets WHERE NOT archived","keys":"machine_keys WHERE NOT revoked AND expires>now()",
              "rules":"alert_rules WHERE enabled"}
    n = c.scalar(text("SELECT count(*) FROM "+tables[metric]+" AND org_id=:org"),x)
    if n>=limits(c,x).limits[metric]:
        raise HTTPException(429,"quota_"+metric)


def consume(c,x,metric):
    cap = limits(c,x).limits[metric]
    count = c.scalar(text("""INSERT INTO usage_month AS u(org_id,metric,period,used)
      VALUES(:org,:metric,date_trunc('month',now())::date,1)
      ON CONFLICT(org_id,period,metric) DO UPDATE SET used=u.used+1 WHERE u.used<:cap RETURNING used"""),
      dict(x,metric=metric,cap=cap))
    if not count or count>cap:
        raise HTTPException(429,"quota_"+metric)


def issue(c,x,body):
    owner(x)
    if not set(body.scopes)<=access.scopes:
        raise HTTPException(422,"invalid_scope")
    capacity(c,x,"keys")
    prefix = "cs_"+secrets.token_hex(10)
    raw = prefix+"."+secrets.token_urlsafe(40)
    id = c.scalar(text("""INSERT INTO machine_keys(org_id,actor,prefix,digest,scopes,expires)
        VALUES(:org,:actor,:p,:d,:scopes,now()+make_interval(days=>:days)) RETURNING id"""),
        dict(x,p=prefix,d=access.digest(raw),**body.model_dump()))
    audit(c,x,"key.create",id)
    return dict(id=id,secret=raw)


def revoke(c,x,id):
    owner(x)
    row = c.execute(text("""UPDATE machine_keys SET revoked=true WHERE org_id=:org AND id=:id
        AND NOT revoked RETURNING scopes"""),dict(x,id=id)).first()
    if not row:
        raise HTTPException(404,"key_missing")
    audit(c,x,"key.revoke",id)
    return row.scopes


def install(router,T,DB,identity):
    @router.patch("/organizations/{org}")
    def profile(org:UUID,body:Profile,x=T,c=DB) -> dict:
        owner(x,org)
        c.execute(text("UPDATE organizations SET name=:name,plan=:plan WHERE id=:org"),dict(x,**body.model_dump()))
        audit(c,x,"organization.profile_and_plan",org)
        return body.model_dump()

    @router.get("/organizations/{org}/members")
    def members(org:UUID,x=T,c=DB) -> list[dict]:
        owner(x,org)
        return [dict(r,status="active") for r in c.execute(text("SELECT * FROM roster(:org)"),x).mappings()]

    def revise(c,x,org,id,role):
        owner(x,org)
        if not c.scalar(text("SELECT revise_member(:org,:id,:role)"),dict(x,id=id,role=role)):
            raise HTTPException(409,"member_or_last_owner")
        audit(c,x,"member."+str(role or "revoke"),id)
        return {"changed":True}

    @router.patch("/organizations/{org}/members/{id}")
    def assign(org:UUID,id:UUID,body:Role,x=T,c=DB) -> dict:
        return revise(c,x,org,id,body.role)

    @router.delete("/organizations/{org}/members/{id}")
    def remove(org:UUID,id:UUID,x=T,c=DB) -> dict:
        return revise(c,x,org,id,None)

    @router.post("/invitations")
    def invite(body:Invite,x=T,c=DB) -> dict:
        owner(x)
        raw = secrets.token_urlsafe(40)
        id = c.scalar(text("""INSERT INTO invites(org_id,recipient,issuer,digest,role,expires)
          VALUES(:org,:subject,:iss,:digest,:role,now()+interval '1 day') RETURNING id"""),
          dict(x,iss=access.config()[0],digest=access.digest(raw),**body.model_dump()))
        audit(c,x,"invite.create",id)
        return dict(id=id,test_token=raw)

    @router.post("/invitations/accept")
    def accept(body:Accept,request:Request,who=Depends(identity,scope="function"),c=DB) -> dict:
        c.execute(text("SELECT set_config('app.iss',:iss,true),set_config('app.sub',:sub,true)"),dict(iss=who[0],sub=who[1]))
        org = c.scalar(text("SELECT accept_invite(:d,:req)"),dict(d=access.digest(body.token),req=request.state.rid))
        if not org:
            raise HTTPException(403,"invalid_invitation_or_capacity")
        return dict(org=org)

    @router.get("/invitations")
    def invites(x=T,c=DB) -> list[dict]:
        owner(x)
        return [dict(r) for r in c.execute(text("""SELECT id,recipient,role,expires FROM invites
            WHERE org_id=:org AND NOT closed AND expires>now() ORDER BY created_at DESC LIMIT 100"""),x).mappings()]

    @router.delete("/invitations/{id}")
    def cancel(id:UUID,x=T,c=DB) -> dict:
        owner(x)
        if not c.scalar(text("UPDATE invites SET closed=true WHERE org_id=:org AND id=:id AND NOT closed RETURNING id"),dict(x,id=id)):
            raise HTTPException(404,"invite_missing")
        audit(c,x,"invite.revoke",id)
        return {"revoked":True}

    @router.get("/entitlements")
    def entitlements(x=T,c=DB) -> dict:
        return dict(limits(c,x))

    @router.get("/usage")
    def usage(x=T,c=DB) -> dict:
        info = limits(c,x)
        counts = dict(c.execute(text("""SELECT metric,used FROM usage_month WHERE org_id=:org
          AND period=date_trunc('month',now())::date"""),x).all())
        counts["assets"] = c.scalar(text("SELECT count(*) FROM assets WHERE org_id=:org AND NOT archived"),x)
        counts["rules"] = c.scalar(text("SELECT count(*) FROM alert_rules WHERE org_id=:org AND enabled"),x)
        if x["role"]=="owner":
            counts["members"] = c.scalar(text("SELECT count(*) FROM roster(:org)"),x)
            counts["keys"] = c.scalar(text("SELECT count(*) FROM machine_keys WHERE org_id=:org AND NOT revoked AND expires>now()"),x)
        return dict(plan=info.plan,reset=info.reset_at,used=counts,
            remaining={k:max(0,v-counts.get(k,0)) for k,v in info.limits.items() if k in counts or k in
              ("requests","assessments","predictions","deliveries","reports")})

    @router.post("/api-keys")
    def create(body:Key,x=T,c=DB) -> dict:
        return issue(c,x,body)

    @router.get("/api-keys")
    def keys(x=T,c=DB) -> list[dict]:
        owner(x)
        return [dict(r) for r in c.execute(text("""SELECT id,prefix,scopes,expires,last_used,revoked,expires<=now() AS expired FROM machine_keys
          WHERE org_id=:org ORDER BY created_at DESC LIMIT 100"""),x).mappings()]

    @router.delete("/api-keys/{id}")
    def delete(id:UUID,x=T,c=DB) -> dict:
        revoke(c,x,id)
        return {"revoked":True}

    @router.post("/api-keys/{id}/rotate")
    def rotate(id:UUID,x=T,c=DB) -> dict:
        return issue(c,x,Key(scopes=revoke(c,x,id)))

    @router.get("/audit-logs")
    def events(action:str="",limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0,le=100000),x=T,c=DB) -> list[dict]:
        owner(x)
        return [dict(r) for r in c.execute(text("""SELECT * FROM events WHERE org_id=:org
          AND (:action='' OR action=:action) ORDER BY created_at DESC,id LIMIT :n OFFSET :offset"""),
          dict(x,action=action,n=limit,offset=offset)).mappings()]
