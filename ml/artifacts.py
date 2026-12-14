"""Serving policy. Only reviewed, repository-pinned trajectory bytes are eligible."""
from dataclasses import dataclass
import hashlib
import io
import os
from pathlib import Path
import re
import stat
import zipfile

from ml.sequence_dataset import FEATURES, INPUT_STEPS, TARGET_LEADS, NORM, TARGET_NORM, DELTA_SCALE_DEG

MAX_BYTES = 2 * 1024 * 1024
MAX_EXPANDED = 4 * MAX_BYTES


class Rejected(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Manifest:
    filename: str
    sha256: str
    size: int
    runtime: str
    schema: int = 1
    family: str = "trajectory_sequence"
    architecture: str = "bob-tabular-gru"
    input_schema: str = "four-fixes-v1"
    output_schema: str = "eight-leads-v1"
    preprocessing: str = "sequence_dataset-v1"
    revision: str = "3938bf6669cddff45a54915abf27f34901e33975"
    model_version: str | None = None
    owner: str | None = None
    dataset: str | None = None
    training: str | None = None
    evaluation: str | None = None
    authorized_source: str | None = None
    validation: str = "unverified"
    eligibility: str = "not_approved"

    @property
    def artifact_id(self):
        return self.filename


PINS = (
    Manifest("bob_trajectory_gru.npz", "b4158aca12e12a422adcd3435c268e5a780c440a5b30af8a6f7ada2c246d7295", 556846, "numpy"),
    Manifest("bob_trajectory_gru.pt", "42271c76669a7acd69056a06663460b6095ccfdefe931350cda1e755638f2126", 606533, "torch"),
)


def verified_bytes(root: Path, spec: Manifest) -> bytes:
    if not isinstance(spec, Manifest) or type(spec.schema) is not int or spec.schema != 1:
        raise Rejected("ARTIFACT_UNVERIFIED")
    if not isinstance(spec.sha256, str) or not re.fullmatch("[a-f0-9]{64}", spec.sha256):
        raise Rejected("ARTIFACT_UNVERIFIED")
    if type(spec.size) is not int or not 0 < spec.size <= MAX_BYTES:
        raise Rejected("ARTIFACT_INTEGRITY_FAILED")
    if not isinstance(spec.filename, str) or not re.fullmatch(r"[A-Za-z0-9_-]+\.(npz|pt)", spec.filename):
        raise Rejected("ARTIFACT_FORMAT_UNSUPPORTED")
    if spec.runtime != ("numpy" if spec.filename.endswith(".npz") else "torch"):
        raise Rejected("ARTIFACT_FORMAT_UNSUPPORTED")
    if (spec.family, spec.architecture, spec.input_schema, spec.output_schema, spec.preprocessing) != (
        "trajectory_sequence", "bob-tabular-gru", "four-fixes-v1", "eight-leads-v1", "sequence_dataset-v1"
    ):
        raise Rejected("ARTIFACT_INCOMPATIBLE")
    path = root / spec.filename
    for entry in (*root.absolute().parents, root, path):
        info = entry.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Rejected("ARTIFACT_UNVERIFIED")
    if not stat.S_ISREG(info.st_mode) or path.resolve().parent != root.resolve():
        raise Rejected("ARTIFACT_UNVERIFIED")
    if info.st_size != spec.size:
        raise Rejected("ARTIFACT_INTEGRITY_FAILED")
    digest = hashlib.sha256()
    data = bytearray()
    def guarded_open(name, flags):
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        return os.open(name, flags)

    with open(path, "rb", opener=guarded_open) as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info, opened):
            raise Rejected("ARTIFACT_UNVERIFIED")
        while chunk := stream.read(65536):
            if len(data) + len(chunk) > spec.size:
                raise Rejected("ARTIFACT_INTEGRITY_FAILED")
            data.extend(chunk)
            digest.update(chunk)
    if len(data) != spec.size or digest.hexdigest() != spec.sha256:
        raise Rejected("ARTIFACT_INTEGRITY_FAILED")
    return bytes(data)


def archive(data: bytes, runtime: str):
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        entries = source.infolist()
        names = {item.filename for item in entries}
        if len(names) != len(entries) or len(names) > 64 or sum(item.file_size for item in entries) > MAX_EXPANDED:
            raise Rejected("ARTIFACT_INCOMPATIBLE")
        if runtime == "numpy":
            from ml.numpy_forecaster import NumpyForecaster
            expected = set(NumpyForecaster._required_keys()) | {"__metadata__"}
            if names != {name + ".npy" for name in expected}:
                raise Rejected("ARTIFACT_INCOMPATIBLE")
    return io.BytesIO(data)


def validate_frame(meta):
    expected = {
        "architecture": "bob-tabular-gru", "use_vision": False, "input_steps": INPUT_STEPS,
        "feature_names": list(FEATURES), "target_leads": list(TARGET_LEADS), "horizon": len(TARGET_LEADS),
        "norm": {k: list(v) for k, v in NORM.items()},
        "target_norm": {k: list(v) for k, v in TARGET_NORM.items()}, "delta_scale_deg": DELTA_SCALE_DEG,
    }
    if any(meta.get(k) != v for k, v in expected.items()):
        raise Rejected("ARTIFACT_INCOMPATIBLE")


def load_verified(root: Path, spec: Manifest):
    if spec not in PINS:
        raise Rejected("ARTIFACT_UNVERIFIED")
    stream = archive(verified_bytes(root, spec), spec.runtime)
    if spec.runtime == "numpy":
        from ml.numpy_forecaster import NumpyForecaster
        return NumpyForecaster.load(stream)
    from ml.trajectory_model import load_forecaster
    return load_forecaster(stream)
