"""Select a chassis variant explicitly. Keep each machine's masters and caches separate."""

from os import environ
from pathlib import Path

MODEL = environ.get("OWENS_VARIANT", "Owens")
if MODEL not in {"Owens", "Hackman"}:
    raise ValueError(f"Unknown Owens chassis variant {MODEL!r}")
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "art" / MODEL
SLUG = MODEL.lower()
HACKMAN = MODEL == "Hackman"
