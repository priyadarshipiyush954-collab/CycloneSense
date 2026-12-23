"""Inbox and isolated transport adapters. No network transport is installed."""
from email.message import EmailMessage
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import ssl
from urllib.parse import urlsplit

from sqlalchemy import text

from . import saas

TEST_URL = "https://sink.invalid/events"
SIGNING = secrets.token_bytes(32)


def destination(url, addresses):
    target = urlsplit(url)
    if url != TEST_URL or target.scheme!="https" or target.username or not addresses:
        raise ValueError("destination")
    for raw in addresses:
        ip = ipaddress.ip_address(raw)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip,"ipv4_mapped",None):
            raise ValueError("address")
    return addresses[0]


def webhook(payload, timestamp, transport, addresses, key):
    ip = destination(TEST_URL,addresses)
    data = json.dumps(payload,sort_keys=True).encode()
    if len(data)>16384 or not key:
        raise ValueError("payload")
    signed = str(timestamp).encode()+b"."+data
    headers = {"X-Time":str(timestamp),"X-Event":payload["id"],
               "X-Signature":hmac.new(key,signed,hashlib.sha256).hexdigest()}
    # Transport must connect only to the validated IP and verify TLS for sink.invalid.
    status,reply = transport(ip,"sink.invalid","/events",headers,data,timeout=3,redirects=False,max_bytes=1024)
    if 300<=status<400 or len(reply)>1024:
        raise ValueError("unsafe_response")
    if not 200<=status<300:
        raise TimeoutError()


def verify_test_receipt(headers, data, key, timestamp, seen):
    # Fixture replay cache only. A real receiver needs persistent idempotency.
    sent = int(headers["X-Time"])
    if abs(timestamp-sent)>300 or len(data)>16384 or not key:
        return False
    expected = hmac.new(key,str(sent).encode()+b"."+data,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,headers["X-Signature"]):
        return False
    event = json.loads(data)["id"]
    if headers["X-Event"]!=event or event in seen:
        return False
    seen.add(event)
    return True


def email(payload, address, smtp):
    if not re.fullmatch(r"[a-zA-Z0-9._+-]{1,64}@example\.invalid",address):
        raise ValueError("recipient")
    msg = EmailMessage()
    msg["To"],msg["From"] = address,"screening@example.invalid"
    msg["Subject"] = "CycloneSense | Test screening"
    msg.set_content(f"{payload['classification']} · {payload['distance_km']} km\n"
        f"Geometric proximity only. No physical hazard or official advisory.\n/?view=reports#alert-{payload['id']}")
    # The injected factory follows smtplib.SMTP_SSL. Runtime wiring supplies only Sink.
    with smtp(os.getenv("SMTP_HOST","smtp.invalid"),465,timeout=3,context=ssl.create_default_context()) as client:
        if os.getenv("SMTP_USERNAME"):
            client.login(os.environ["SMTP_USERNAME"],os.environ["SMTP_PASSWORD"])
        client.send_message(msg)


class Sink:
    def __init__(self,host,port,*,timeout,context):
        if port!=465 or timeout>3 or not context.check_hostname or context.verify_mode!=ssl.CERT_REQUIRED:
            raise ValueError("insecure_mail")

    def __enter__(self):
        return self

    def __exit__(self,*args):
        pass

    def login(self,*args):
        pass

    def send_message(self,message):
        if not message.get_body() or len(message.as_bytes())>16384:
            raise ValueError("message")


def deliver(channel,payload,now):
    if channel=="email-test":
        email(payload,"pilot@example.invalid",Sink)
    elif channel=="webhook-test":
        webhook(payload,int(now.timestamp()),lambda *a,**kw:(204,b""),["8.8.8.8"],SIGNING)
    elif channel!="inbox":
        raise ValueError("disabled")


def process(c,x,now,transport=deliver):
    rows = c.execute(text("""SELECT o.*,a.evidence,a.status AS event_status FROM outbox o JOIN alerts a
        ON a.org_id=o.org_id AND a.id=o.alert WHERE o.org_id=:org AND o.status IN ('pending','retry')
        AND o.due<=:now ORDER BY o.due LIMIT 20 FOR UPDATE OF o SKIP LOCKED"""),dict(x,now=now)).mappings().all()
    for r in rows:
        enabled = r.channel=="inbox" or c.scalar(text("SELECT enabled FROM channels WHERE org_id=:org AND kind=:kind"),
                                                dict(x,kind=r.channel))
        status, failure, n = "disabled",None,r.attempts+1
        if enabled and r.event_status in ("open","acknowledged"):
            saas.consume(c,x,"deliveries")
            try:
                transport(r.channel,dict(id=str(r.alert),classification=r.evidence["classification"],
                          distance_km=r.evidence["distance_km"]),now)
                status = "inbox" if r.channel=="inbox" else "test_received"
            except (TimeoutError,OSError):
                status,failure = ("retry" if n<3 else "failed"),"transport_unavailable"
            except ValueError:
                status,failure = "failed","invalid_delivery"
        args = dict(x,id=r.id,n=n,status=status,failure=failure,now=now,
                    delay=30*2**(n-1)+r.id.int%11)
        c.execute(text("""UPDATE outbox SET attempts=:n,status=:status,failure=:failure,
            due=CAST(:now AS timestamptz)+make_interval(secs=>:delay) WHERE org_id=:org AND id=:id"""),args)
        c.execute(text("""INSERT INTO attempts(org_id,delivery,outcome,ordinal) VALUES(:org,:id,:status,:n)"""),args)
        saas.audit(c,x,"delivery."+status,r.id)
    return len(rows)
