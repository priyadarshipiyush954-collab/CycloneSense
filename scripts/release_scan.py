"""Repository policy and release dependency metadata checks. No deployed targets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import time
from datetime import date
import urllib.request

names = subprocess.check_output(["git","ls-files","-z"]).decode().split("\0")
secret = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{32,}|AKIA[A-Z0-9]{16}|cs_[0-9a-f]{20}\.[\w-]{50,}")
for name in filter(None,names):
    p = Path(name)
    if not p.is_file() or p.stat().st_size>2000000:
        continue
    raw = p.read_bytes()
    if secret.search(raw):
        raise ValueError("secret pattern: "+name)
    if p.suffix in (".tsx",".ts",".js",".jsx") and not name.startswith("tests/"):
        if re.search(rb"\beval\(|new Function\(|\.innerHTML\s*=|dangerouslySetInnerHTML",raw):
            raise ValueError("review executable sink: "+name)
for p in Path(".").glob("Dockerfile*"):
    src = p.read_text()
    assert all("@sha256:" in line or line.startswith("FROM base") for line in src.splitlines() if line.startswith("FROM ")),p
    assert re.findall("^USER (.+)",src,re.M)[-1] not in ("root","0")
print("Repository policy checks complete",flush=True)
packages = set()
for p in Path("requirements/locks").glob("*.txt"):
    packages.update(re.findall(r"^([\w-]+)==([\w.+-]+)",p.read_text(),re.M))
    packages.update(re.findall(r"^(torch\w*) @ .+?/(?:torch\w*)-([\d.]+)%2B",p.read_text(),re.M))


def check(pair):
    name,version = pair
    for attempt in range(3):
        try:
            with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json",timeout=12) as resp:
                records = json.load(resp)["vulnerabilities"]
            return [v["id"] for v in records if not v.get("withdrawn")]
        except OSError:
            if attempt==2:
                raise
            time.sleep(2)


with ThreadPoolExecutor(5) as pool:
    items = sorted(packages)
    findings = {str(k):v for k,v in zip(items,pool.map(check,items)) if v}
    print("PyPI releases checked",len(items),findings)
    for package, ids in findings.items():
        # Applicability review 2026-12-23. No ImageMath operators in application
        # code. Reassess on any new usage, version, advisory or expiry.
        if (package == str(("pillow","13.0.0")) and ids==["GHSA-rr9w-vmjp-9cg9"]
                and date.today() < date(2027,1,23)
                and not any(b"ImageMath" in p.read_bytes() for root in ("app","ml","api","data")
                            for p in Path(root).rglob("*.py"))):
            print("OPEN: Pillow ImageMath not used. Patch review due 2027-01-23.")
            continue
        raise SystemExit(1)
