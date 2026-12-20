"""Tiny offline PEP 517 backend for this pure-Python educational prototype.

It exists because the available Python 3.13 venv has no setuptools and cannot
resolve PyPI. Replace with a maintained backend when dependency installation is
available. It builds only this project's wheel; it is not a general build tool.
"""
from __future__ import annotations
import base64, hashlib, shutil, zipfile
from pathlib import Path

NAME, VERSION = "your_warden", "0.7.0"
ROOT = Path(__file__).parent

def _metadata() -> str:
    return "Metadata-Version: 2.1\nName: your-warden\nVersion: 0.7.0\nSummary: Local-first continuous security verification\nRequires-Python: >=3.12\nRequires-Dist: fastapi (>=0.115,<1)\nRequires-Dist: pydantic (>=2.10,<3)\nRequires-Dist: uvicorn (>=0.30,<1)\nRequires-Dist: PyYAML (>=6,<7)\nRequires-Dist: PyJWT[crypto] (>=2.10,<3)\nRequires-Dist: typer (>=0.12,<1)\nRequires-Dist: rich (>=13,<16)\n"
def _dist_info(target: Path) -> Path:
    info = target / f"{NAME}-{VERSION}.dist-info"; info.mkdir(parents=True, exist_ok=True)
    (info / "METADATA").write_text(_metadata(), encoding="utf-8")
    (info / "WHEEL").write_text("Wheel-Version: 1.0\nGenerator: warden_build\nRoot-Is-Purelib: true\nTag: py3-none-any\n", encoding="utf-8")
    (info / "entry_points.txt").write_text("[console_scripts]\nwarden = warden_v2.cli:main\n", encoding="utf-8")
    return info
def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    return _dist_info(Path(metadata_directory)).name
def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    Path(wheel_directory).mkdir(parents=True, exist_ok=True)
    wheel = Path(wheel_directory) / f"{NAME}-{VERSION}-py3-none-any.whl"; records=[]
    with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED) as archive:
        def add(arc: str, data: bytes):
            archive.writestr(arc, data); digest=base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode(); records.append(f"{arc},sha256={digest},{len(data)}")
        for path in (ROOT / "warden_v2").rglob("*.py"):
            add(path.relative_to(ROOT).as_posix(), path.read_bytes())
        for path in (ROOT / "profiles").glob("*.yaml"):
            add(f"warden_v2/data/profiles/{path.name}", path.read_bytes())
        for path in (ROOT / "policies").glob("*.yaml"):
            add(f"warden_v2/data/policies/{path.name}", path.read_bytes())
        for path in (ROOT / "examples" / "providers").glob("*"):
            if path.is_file():
                add(f"warden_v2/data/examples/providers/{path.name}", path.read_bytes())
        info=f"{NAME}-{VERSION}.dist-info"
        add(f"{info}/METADATA", _metadata().encode()); add(f"{info}/WHEEL", b"Wheel-Version: 1.0\nGenerator: warden_build\nRoot-Is-Purelib: true\nTag: py3-none-any\n"); add(f"{info}/entry_points.txt", b"[console_scripts]\nwarden = warden_v2.cli:main\n")
        archive.writestr(f"{info}/RECORD", "\n".join(records + [f"{info}/RECORD,,"]) + "\n")
    return wheel.name
def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    return build_wheel(wheel_directory, config_settings, metadata_directory)
