"""Regenerate serving and verification locks with uv 0.12.5 from repository root."""
from pathlib import Path
import subprocess

if subprocess.check_output(["uv", "--version"], text=True).split()[1] != "0.12.5":
    raise SystemExit("Use the reviewed uv version 0.12.5")
for target in ("windows", "linux"):
    for profile in ("trajectory", "research", "test"):
        sources = [f"requirements/{profile}.in"]
        if profile != "trajectory":
            sources.append(f"requirements/cpu-{target}.in")
        lock = Path(f"requirements/locks/{profile}-{target}.txt")
        subprocess.run(["uv", "pip", "compile", "--python-version", "3.12",
                        "--python-platform", target, "--only-binary", ":all:",
                        "--generate-hashes", "--no-header", "--no-annotate",
                        *sources, "-o", str(lock)], check=True, stdout=subprocess.DEVNULL)
        lock.write_text(lock.read_text(), newline="\n")
Path("requirements.txt").write_bytes(Path("requirements/locks/trajectory-linux.txt").read_bytes())
