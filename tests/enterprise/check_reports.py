from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import time

import httpx
from pypdf import PdfReader

from app.enterprise.reports import clean
from check_assets import BASE, auth


def test_reports():
    assert clean(-4.5)==-4.5
    for value in ("=SUM(A1)"," @cmd","\t-4","+5"):
        assert clean(value).startswith("'")
    with httpx.Client(base_url=BASE,headers=auth(),timeout=15) as c:
        assert len(c.get("/approvals").json())==9
        assert not any(r["eligible"] for r in c.get("/approvals").json())
        p = c.get("/predictions").json()[0]
        site = c.get("/assets").json()["items"][0]
        a = c.post("/assessments",json=dict(asset_id=site["id"],storm_id=p["storm_id"],kind="historical")).json()
        path = "/reports"
        body = dict(kind="screening",assessment=a["id"])
        assert c.post(path,json=dict(body,format="pdf"),headers=auth("v")).status_code==403
        assert c.post(path,json=dict(body,format="csv"),headers=auth("b")).status_code==404
        assert c.post(path,json=dict(body,format="../csv")).status_code==422
        for fmt in ("pdf","csv"):
            start = time.perf_counter()
            result = c.post(path,json=dict(body,format=fmt))
            print(fmt,"generation ms",1000*(time.perf_counter()-start))
            assert result.status_code==200,result.text
            item = result.json()
            url = path+"/"+item["id"]+"/download"
            assert c.get(url,headers=auth("b")).status_code==404
            data = c.get(url).content
            assert hashlib.sha256(data).hexdigest()==item["checksum"]
            text = (" ".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)
                    if fmt=="pdf" else data.decode())
            assert "historical_best_track" in text and "GAJA" in text and "Physical hazard" in text
            assert a["evidence"]["points"][0]["time"] in text
        tasks = [dict(kind="historical",storm=p["storm_id"],format="csv"),dict(kind="summary",format="pdf")]*2
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda task:c.post(path,json=task),tasks))
        assert all(r.status_code==200 for r in results)
        raw = c.get(path+"/"+results[0].json()["id"]+"/download").text
        assert sum("2018-" in row[0] for row in csv.reader(io.StringIO(raw)))==36
        assert c.get(path,headers=auth("b")).json()==[]
