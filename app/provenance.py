"""Wire metadata shared by the FastAPI and standalone trajectory handlers."""
from datetime import datetime, timezone, timedelta
from typing import Literal, get_args

SourceClass = Literal["official_advisory", "provider_reported", "observation", "historical_best_track",
                      "experimental_prediction", "heuristic_estimate", "synthetic_example", "unavailable", "unknown"]


def describe(kind: SourceClass, product: str, method: str, limitations: list[str], **details) -> dict:
    if kind not in get_args(SourceClass):
        raise ValueError("Unknown source class")
    if kind == "official_advisory" and not (details.get("issuer") and product and details.get("sourceRef")):
        raise ValueError("Missing advisory evidence")
    return {
        "issuer": None, "observedAt": None, "issuedAt": None, "validAt": None,
        "retrievedAt": None, "modelVersion": None, "methodVersion": None,
        "generatedAt": datetime.now(timezone.utc).isoformat(), **details,
        "provider": "CycloneSense", "sourceClass": kind, "product": product,
        "method": method, "limitations": limitations, "validationStatus": "unverified",
        "operationalEligibility": "not_approved",
    }


def valid_time(reference: str | None, hours: int) -> str | None:
    if reference is None:
        return None
    try:
        start = datetime.fromisoformat(reference.replace("Z", "+00:00"))
        if start.tzinfo is None or hours < 0:
            return None
        return (start.astimezone(timezone.utc) + timedelta(hours=hours)).isoformat()
    except (ValueError, OverflowError):
        return None
