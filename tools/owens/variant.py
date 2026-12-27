"""Machine selection and rigid assembly layout for the mech asset tools."""

import json
from os import environ
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = environ.get("MECH_ASSET") or environ.get("OWENS_VARIANT", "Owens")
PROFILES = {
    "Cougar": "cougar",
    "Puma": "puma",
    "Uziel": "uziel",
    "Belial": "belial",
    "Vulture": "vulture",
    "Mad Dog": "mad-dog",
    "Catapult": "catapult",
    "Bowman": "bowman",
    "Thor": "thor",
    "Summoner": "summoner",
    "Mad Cat": "mad-cat",
    "Timber Wolf": "timber-wolf",
    "Atlas": "atlas",
    "Prometheus": "prometheus",
    "Ragnarok": "ragnarok",
    "Ymir": "ymir",
}
if MODEL not in {"Owens", "Hackman", *PROFILES}:
    raise ValueError(f"Unknown chassis {MODEL!r}")
ART = ROOT / "art" / MODEL
SLUG = MODEL.lower().replace(" ", "-")
HACKMAN = MODEL == "Hackman"
PROFILE = None
PARENTS = {}
BUDGETS = {}
MOUNTED = set()
PART_COUNT, GROUP_COUNT = 40, 27

if MODEL in PROFILES:
    PROFILE = json.loads(
        (ROOT / "tools" / PROFILES[MODEL] / "chassis.json").read_text()
    )
    bodies, limbs = PROFILE["bodies"], PROFILE["limbs"]
    for label, (parent, cost) in {**bodies, **limbs}.items():
        BUDGETS[label] = cost
        # Summoner has two stacked openings only on its right forearm.
        sides = PROFILE.get("limbSides", {}).get(label, (".L", ".R"))
        for side in ("",) if label in bodies else sides:
            owner = parent if parent in bodies or parent is None else parent + side
            PARENTS[label + side] = owner
    GROUP_COUNT = len(PARENTS)
    for label, (child, radius, half, cost) in PROFILE["bearings"].items():
        BUDGETS[label] = cost
        MOUNTED.add(label)
        for side in ("",) if child in bodies else (".L", ".R"):
            PARENTS[label + side] = PARENTS[child + side]
    for drive, (parent, _) in limbs.items():
        if drive.endswith(("Cylinder", "Piston")):
            pin = drive.replace("Cylinder", "UpperPin").replace("Piston", "LowerPin")
            MOUNTED.add(pin)
            BUDGETS[pin] = 84
            for side in (".L", ".R"):
                PARENTS[pin + side] = parent + side
    PART_COUNT = len(PARENTS)
    for part in PARENTS:
        visited = set()
        owner = part
        while owner is not None:
            if owner in visited:
                raise ValueError(f"Cyclic linkage: {part}")
            visited.add(owner)
            owner = PARENTS[owner]
        if "Pelvis" not in visited:
            raise ValueError(f"Part not connected to pelvis: {part}")
