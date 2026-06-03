"""Fail fast with a clear message when the wrong Python interpreter is used."""

import sys
from pathlib import Path


def ensure_dependencies() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    venv_python = backend_root / ".venv" / "Scripts" / "python.exe"
    missing: list[str] = []
    for name in ("openai", "motor", "fastapi"):
        try:
            __import__(name)
        except ImportError:
            missing.append(name)
    if not missing:
        return
    lines = [
        "",
        "sandeep-segmental backend: missing Python packages:",
        f"  {', '.join(missing)}",
        f"  Interpreter: {sys.executable}",
        "",
        "Dependencies are installed in backend/.venv — activate it or use run.ps1:",
        f"  {venv_python} -m uvicorn app.main:app --reload --port 8000",
        "  .\\run.ps1   (from backend/)",
        "",
    ]
    print("\n".join(lines), file=sys.stderr)
    raise SystemExit(1)
