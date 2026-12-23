"""Read-only smoke for a separately authorized HTTPS origin. No credentials."""
import argparse
import httpx
import re

p = argparse.ArgumentParser()
p.add_argument("--approved-origin", required=True)
p.add_argument("--commit", required=True)
args = p.parse_args()
if not re.fullmatch(r"https://[a-z0-9.-]+",args.approved_origin) or not re.fullmatch("[0-9a-f]{40}",args.commit):
    raise ValueError("expected reviewed HTTPS origin and release SHA")
with httpx.Client(base_url=args.approved_origin,timeout=5,trust_env=False) as c:
    assert c.get("/api/v1/ready").raise_for_status().json()["database"]
    assert c.get("/api/v1/release").json()["commit"]==args.commit
    assert c.get("/release.json").json()["commitSha"]==args.commit
    assert c.get("/api/v1/assets").status_code==401
    assert c.get("/api/v1/metrics").status_code==401
    assert c.get("/api/v1/openapi.json").status_code!=200
    approvals=c.get("/api/v1/approvals").json()
    assert len(approvals)==9 and not any(a["eligible"] for a in approvals)
    assert "content-security-policy" in c.get("/").headers
print("Public release checks passed. Private tenant verification remains separate.")
