"""Small retrospective software comparison. No model fitting."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import statistics as stats
import subprocess

PIN = "aca23d8217aec30f4fe404adb18e843701a779ea90fb71b55ca9264992fe3a89"


def validate(data):
    meta = data["scientificSource"]
    if (meta["sourceClass"],meta["units"]["wind"],meta["units"]["pressure"],meta["averagingPeriod"],meta["timeZone"]) != (
            "historical_best_track","kt","hPa","1 minute","UTC"):
        raise ValueError("unsupported measurements")
    ids = set()
    for storm in data["storms"]:
        if not storm["id"] or storm["id"] in ids or storm["basin"]!="NI" or len(storm["fixes"])<12:
            raise ValueError("identity, domain or horizon")
        ids.add(storm["id"])
        last = None
        for fix in storm["fixes"]:
            dt = datetime.fromisoformat(fix["time"])
            if dt.tzinfo is not None or dt.isoformat()!=fix["time"]:
                raise ValueError("expected archive UTC timestamp")
            if last and dt-last != timedelta(hours=6):
                raise ValueError("order or cadence")
            last = dt
            for key,low,high in [("lat",0,32),("lon",40,100),("wind_kt",0,300),("pressure_hpa",700,1100)]:
                v = fix.get(key)
                if key=="pressure_hpa" and v is None:
                    continue
                if type(v) not in (int,float) or not math.isfinite(v) or not low<=v<=high:
                    raise ValueError(key)


def split(storms,cutoff=None):
    if cutoff and datetime.fromisoformat(cutoff).date().isoformat()!=cutoff:
        raise ValueError("expected UTC date")
    result = {"train":[],"held":[],"excluded":[]}
    for s in storms:
        if cutoff:
            side = "train" if s["fixes"][-1]["time"]<cutoff else "held" if s["fixes"][0]["time"]>=cutoff else "excluded"
        else:
            side = {"trained-on":"train","held-out":"held"}.get(s["provenance"],"excluded")
        result[side].append(s["id"])
    if set(result["train"]) & set(result["held"]):
        raise ValueError("leakage")
    return result


def distance(a,b):
    lat,lon,x,y = map(math.radians,(*a,*b))
    h = math.sin((x-lat)/2)**2+math.cos(lat)*math.cos(x)*math.sin((y-lon)/2)**2
    return 12742.0176*math.asin(math.sqrt(min(1,h)))


def metrics(values):
    if not values:
        return {"n":0}
    return dict(n=len(values),mean=round(stats.mean(values),4),mae=round(stats.mean(map(abs,values)),4),
                median=round(stats.median(values),4),rmse=round(math.sqrt(stats.mean(x*x for x in values)),4))


def evaluate(revision):
    import numpy
    from app.trajectory import engine
    from ml.artifacts import PINS
    raw = Path("public/demo-storms.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("dataset changed")
    data = json.loads(raw)
    validate(data)
    storms = data["storms"]
    parts = split(storms)
    train = [f["wind_kt"] for s in storms if s["id"] in parts["train"] for f in s["fixes"]]
    mean = stats.mean(train)
    times = [f["time"] for s in storms for f in s["fixes"]]
    manifest = dict(id="ibtracs-demo",source=data["source"],revision=None,sha256=PIN,storms=len(storms),
                    records=len(times),domain="NI",utc=[min(times),max(times)],units=data["scientificSource"]["units"],
                    averaging="1 minute",preprocessing="sequence_dataset-v1",split=parts,
                    temporal_example_only=split(storms,"2020-01-01"),authorization="pending",eligible=False)
    results = {name:{h:[] for h in range(6,49,6)} for name in ("persistence","velocity","numpy","wind_mean","wind_last")}
    by_storm = {}
    for storm in storms:
        if storm["id"] not in parts["held"]:
            continue
        fixes = storm["fixes"]
        start = len(results["numpy"][6])
        for i in range(3,len(fixes)-8):
            inputs = [dict(lat=f["lat"],lon=f["lon"],wind_kt=f["wind_kt"],pressure_hpa=f["pressure_hpa"],
                           timestamp=f["time"]+"Z",inputSource="ibtracs") for f in fixes[i-3:i+1]]
            forecast = engine.forecast(storm["id"],inputs)
            if len(forecast["waypoints"])!=8 or forecast["runtime"]!="numpy" or engine.identity!=PINS[0].sha256 or forecast["source"]!="trained-sequence-model":
                raise ValueError("pinned model unavailable")
            a,b = inputs[-2:]
            for j,p in enumerate(forecast["waypoints"],1):
                h = j*6
                if (p["forecast_hour"]!=h or not -90<=p["lat"]<=90 or not -180<=p["lon"]<=180):
                    raise ValueError("lead mismatch")
                actual = fixes[i+j]
                xy = actual["lat"],actual["lon"]
                velocity = tuple(b[k]+j*(b[k]-a[k]) for k in ("lat","lon"))
                for name,pos in [("persistence",(b["lat"],b["lon"])),("velocity",velocity),("numpy",(p["lat"],p["lon"]))]:
                    results[name][h].append(distance(pos,xy))
                results["wind_mean"][h].append(mean-actual["wind_kt"])
                results["wind_last"][h].append(b["wind_kt"]-actual["wind_kt"])
        by_storm[storm["id"]] = dict(
            windows=[f["time"] for f in fixes[3:-8]],
            methods={k:dict(overall=metrics(sum([x[start:] for x in v.values()],[])),
                            leads={h:metrics(x[start:]) for h,x in v.items()}) for k,v in results.items()})
    spread = {k:stats.pstdev(item["methods"][k]["overall"]["mae"] for item in by_storm.values()) for k in results}
    return dict(by_storm=by_storm,storm_mae_population_sd=spread,coverage="All complete windows only",
                independent="blocked: no authorized later holdout with certified training membership",revision=revision,manifest=manifest,artifact=PINS[0].sha256,model="numpy",
                python=platform.python_version(),numpy=numpy.__version__,seed=None,
                definitions="Spherical great-circle km, radius 6371.0088. Wind residual forecast minus actual kt. Full 48 h windows only.",
                limitation="Two labeled held-out storms. Overlapping retrospective windows. Insufficient scientific evidence.",
                eligible_storms=len(parts["held"]),withheld=0,
                metrics={k:{"overall":metrics(sum(v.values(),[])), "leads":{h:metrics(x) for h,x in v.items()}} for k,v in results.items()})


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    revision = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    args.output.write_text(json.dumps(evaluate(revision),sort_keys=True,allow_nan=False)+"\n")
