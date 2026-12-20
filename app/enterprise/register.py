"""Owner-only registration of a reviewed evaluation summary."""
import json
import os
from pathlib import Path
import re
import sys
from sqlalchemy import create_engine, text
from .adapters import PIN


def register(path):
    raw = Path(path).read_text()
    evidence = json.loads(raw)
    if not (re.fullmatch("[0-9a-f]{40}",evidence["revision"]) and evidence["manifest"]["sha256"]==PIN
            and evidence["model"]=="numpy" and evidence["manifest"]["eligible"] is False):
        raise ValueError("incompatible evaluation")
    with create_engine(os.environ["MIGRATION_URL"], hide_parameters=True).begin() as conn:
        version = conn.scalar(text("SELECT id FROM model_versions WHERE code='numpy' AND artifact_sha256=:digest"),
                              dict(digest=evidence["artifact"]))
        if not version:
            raise ValueError("artifact mismatch")
        conn.execute(text("""INSERT INTO model_evaluations(version_id,revision,evidence)
            VALUES(:id,:revision,CAST(:raw AS jsonb)) ON CONFLICT DO NOTHING"""),
            dict(id=version,revision=evidence["revision"],raw=raw))


if __name__=="__main__":
    register(sys.argv[1])
