"""Same-origin OIDC sessions, signed bearer tokens and read-only service keys."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import re
from threading import Lock
import time
from urllib.parse import urlencode, urlsplit

from fastapi import HTTPException
from fastapi.responses import RedirectResponse
import httpx
import jwt
from sqlalchemy import text

cookie = "__Host-cyclone"
RATE = int(os.getenv("RATE_PER_MINUTE","600"))
if not 1 <= RATE <= 100000:
    raise ValueError("RATE_PER_MINUTE must be between 1 and 100000")
cache = {}
lock = Lock()
scopes = {"assets:read","storms:read","assessments:read","predictions:read","reports:read"}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def bind(conn, value):
    key = digest(value)
    conn.execute(text("SELECT set_config('app.digest',:d,true)"),dict(d=key))
    return key


def rate(engine, key, factor=1):
    if engine is None:
        return
    with engine.begin() as conn:
        d = bind(conn,key)
        n = conn.scalar(text("""INSERT INTO buckets AS b VALUES(:d,floor(extract(epoch from now())/60),1)
          ON CONFLICT(digest) DO UPDATE SET minute=excluded.minute,
          hits=CASE WHEN b.minute=excluded.minute THEN b.hits+1 ELSE 1 END RETURNING hits"""),dict(d=d))
    if n > max(1,RATE//factor):
        raise HTTPException(429,"rate_limit")


def config():
    return (os.getenv("OIDC_ISSUER"),os.getenv("OIDC_AUDIENCE"),os.getenv("OIDC_PUBLIC_KEY","").replace("\\n","\n"))


def trusted(url):
    p = urlsplit(url)
    return (p.scheme=="https" and p.hostname and "." in p.hostname and p.netloc==p.hostname
            and not p.query and not p.fragment and not any(ch in url for ch in ("\\"," ","@","#","?"))
            and not p.hostname.replace(".","").isdigit())


def cognito():
    return bool(os.getenv("COGNITO_DOMAIN"))


def endpoints():
    issuer = config()[0] or ""
    domain = os.getenv("COGNITO_DOMAIN", "")
    if not (re.fullmatch(r"https://cognito-idp[.]ap-south-1[.]amazonaws[.]com/ap-south-1_[A-Za-z0-9]+", issuer)
            and re.fullmatch(r"https://[a-z0-9-]+[.]auth[.]ap-south-1[.]amazoncognito[.]com", domain)):
        raise ValueError("invalid Mumbai pool or login domain")
    return {"authorization_endpoint": domain + "/oauth2/authorize",
            "token_endpoint": domain + "/oauth2/token",
            "jwks_uri": issuer + "/.well-known/jwks.json"}


def managed():
    issuer,aud,_ = config()
    client = os.getenv("OIDC_CLIENT_ID")
    redirect = os.getenv("OIDC_REDIRECT_URI","")
    if cognito():
        try:
            endpoints()
        except ValueError:
            return False
        if (not aud or not trusted(aud) or not os.getenv("OIDC_CLIENT_SECRET")
                or redirect != os.getenv("PUBLIC_ORIGIN","") + "/api/v1/auth/callback"):
            return False
    return bool(issuer and trusted(issuer) and aud and client and aud!=client
                and trusted(redirect) and urlsplit(redirect).path=="/api/v1/auth/callback")


def fetch(url, **kwargs):
    if cognito():
        pins = endpoints()
        allowed = {pins["token_endpoint"]} if kwargs else {
            config()[0] + "/.well-known/openid-configuration", pins["jwks_uri"]}
        if url not in allowed:
            raise ValueError("untrusted identity endpoint")
    elif not trusted(url) or urlsplit(url).netloc!=urlsplit(config()[0]).netloc:
        raise ValueError()
    with httpx.stream("POST" if kwargs else "GET",url,timeout=4,trust_env=False,**kwargs) as r:
        r.raise_for_status()
        data = bytearray()
        for chunk in r.iter_bytes():
            data.extend(chunk)
            if len(data)>131072:
                raise ValueError()
        return json.loads(data)


def provider(refresh=False):
    issuer = config()[0]
    with lock:
        now = time.monotonic()
        if cache.get("issuer")==issuer and cache.get("domain")==os.getenv("COGNITO_DOMAIN") and now-cache["at"] < (2 if refresh else 300):
            return cache
        doc = fetch(issuer.rstrip("/")+"/.well-known/openid-configuration")
        if doc["issuer"] != issuer:
            raise ValueError("issuer mismatch")
        if cognito():
            if any(doc.get(k) != v for k,v in endpoints().items()):
                raise ValueError("discovery mismatch")
        elif not all(trusted(doc[k]) and urlsplit(doc[k]).netloc==urlsplit(issuer).netloc for k in
                ("authorization_endpoint","token_endpoint","jwks_uri")):
            raise ValueError()
        keys = fetch(doc["jwks_uri"])["keys"]
        cache.update(issuer=issuer,domain=os.getenv("COGNITO_DOMAIN"),at=now,doc=doc,keys={k["kid"]:jwt.PyJWK.from_dict(k).key
            for k in keys if k.get("kty")=="RSA" and k.get("use","sig")=="sig" and k.get("alg","RS256")=="RS256"})
        return cache


def verify(raw, audience, nonce=None):
    issuer,aud,key = config()
    if managed():
        kid = jwt.get_unverified_header(raw)["kid"]
        key = provider()["keys"].get(kid) or provider(True)["keys"][kid]
    claims = jwt.decode(raw,key,algorithms=["RS256"],issuer=issuer,audience=audience,
                        options={"require":["iss","sub","aud","exp"]})
    if not isinstance(claims["sub"],str) or not claims["sub"] or len(claims["sub"])>255:
        raise ValueError()
    if cognito():
        kind = "id" if nonce is not None else "access"
        client = os.environ["OIDC_CLIENT_ID"]
        if not managed():
            raise ValueError('invalid Cognito configuration')
        expected = client if kind == "id" else aud
        if (claims.get("token_use") != kind or claims["aud"] != expected
                or claims.get("client_id", client if kind == "id" else None) != client):
            raise ValueError("wrong token type, client or resource")
    if nonce is not None:
        if claims["nonce"]!=nonce or claims.get("azp",audience)!=audience or not claims.get("iat") or (
                isinstance(claims["aud"],list) and len(claims["aud"])>1 and claims.get("azp")!=audience):
            raise ValueError()
    elif claims.get("token_use","access")!="access" or (managed() and
            os.environ["OIDC_CLIENT_ID"] in ([claims["aud"]] if isinstance(claims["aud"],str) else claims["aud"])):
        raise ValueError()
    return claims


def authenticate(request,token,conn):
    issuer,aud,key = config()
    if not (issuer and aud and (key or managed())) or (os.getenv("OIDC_CLIENT_ID") and not managed()):
        raise HTTPException(503,"identity_unconfigured")
    if not token:
        if not managed() or cookie not in request.cookies:
            raise HTTPException(401,"authentication_required")
        d = bind(conn,request.cookies[cookie])
        row = conn.execute(text("SELECT * FROM sessions WHERE digest=:d AND expires>now()"),dict(d=d)).mappings().first()
        if not row or row.issuer!=issuer:
            raise HTTPException(401,"session_expired")
        if request.method!="GET" and not hmac.compare_digest(row.csrf,request.headers.get("X-CSRF","")):
            raise HTTPException(403,"csrf_required")
        request.state.csrf = row.csrf
        return issuer,row.subject
    raw = token.credentials
    if raw.startswith("cs_"):
        row = conn.execute(text("SELECT * FROM machine(:p)"),dict(p=raw.partition(".")[0])).mappings().first()
        if not row or row.issuer!=issuer or not hmac.compare_digest(digest(raw),row.digest):
            raise HTTPException(401,"invalid_key")
        path = request.scope["route"].path.split("/")[3:]
        if (request.method!="GET" or path[0]+":read" not in row.scopes or
                len(path)>2 and not (path[0]=="reports" and path[2]=="download")):
            raise HTTPException(403,"scope_denied")
        request.state.machine = row
        return issuer,row.subject
    try:
        return issuer,verify(raw,aud)["sub"]
    except Exception:
        raise HTTPException(401,"invalid_token") from None


def login(conn):
    if not managed():
        raise HTTPException(503,"identity_unconfigured")
    state,nonce,verifier = [secrets.token_urlsafe(48) for _ in range(3)]
    d = bind(conn,state)
    conn.execute(text("INSERT INTO login_flows(digest,nonce,verifier) VALUES(:d,:n,:v)"),dict(d=d,n=nonce,v=verifier))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params = dict(client_id=os.environ["OIDC_CLIENT_ID"],redirect_uri=os.environ["OIDC_REDIRECT_URI"],
                  response_type="code",scope="openid",state=state,nonce=nonce,
                  code_challenge_method="S256",code_challenge=challenge)
    if cognito():
        params["resource"] = config()[1]
    try:
        res = RedirectResponse(provider()["doc"]["authorization_endpoint"]+"?"+urlencode(params),303)
    except Exception:
        raise HTTPException(503,"discovery_unavailable") from None
    res.set_cookie("__Host-flow",state,secure=True,httponly=True,samesite="lax",max_age=300)
    return res


def callback(request,conn,state,code):
    if not managed() or not state or state!=request.cookies.get("__Host-flow"):
        raise HTTPException(401,"invalid_state")
    row = conn.execute(text("DELETE FROM login_flows WHERE digest=:d AND expires>now() RETURNING *"),
                       dict(d=bind(conn,state))).mappings().first()
    if not row:
        raise HTTPException(401,"invalid_state")
    try:
        client = os.environ["OIDC_CLIENT_ID"]
        fields = dict(code=code,grant_type="authorization_code",client_id=client,
            redirect_uri=os.environ["OIDC_REDIRECT_URI"],code_verifier=row.verifier)
        if os.getenv("OIDC_CLIENT_SECRET"):
            fields["client_secret"]=os.environ["OIDC_CLIENT_SECRET"]
        result = fetch(provider()["doc"]["token_endpoint"],data=fields)
        claims = verify(result["id_token"],client,row.nonce)
        if cognito() and verify(result["access_token"],config()[1])["sub"] != claims["sub"]:
            raise ValueError("subject mismatch")
        ttl = min(900,int(claims["exp"]-time.time()))
        if ttl<1:
            raise ValueError()
    except Exception:
        raise HTTPException(401,"login_failed") from None
    if cookie in request.cookies:
        conn.execute(text("DELETE FROM sessions WHERE digest=:d"),dict(d=bind(conn,request.cookies[cookie])))
    session = secrets.token_urlsafe(48)
    conn.execute(text("INSERT INTO sessions VALUES(:d,:iss,:sub,:csrf,now()+make_interval(secs=>:ttl))"),
                 dict(d=bind(conn,session),iss=claims["iss"],sub=claims["sub"],csrf=secrets.token_urlsafe(),ttl=ttl))
    res = RedirectResponse("/?view=assets&session=1#organization",303)
    res.delete_cookie("__Host-flow",secure=True,httponly=True)
    res.set_cookie(cookie,session,secure=True,httponly=True,samesite="lax",max_age=ttl)
    return res
