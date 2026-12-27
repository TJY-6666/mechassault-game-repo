"""Compile the delivery index from the goal table and unmodified guide illustrations."""

import base64
import hashlib
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REFS = DOCS / "review/roster"
DEST = ROOT / "tmp/mech-plan"


BUDGET = json.loads((HERE / "budget.json").read_text(encoding="utf-8"))


def rows(filename):
    for line in (DOCS / filename).read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("| ---"):
            yield [field.strip() for field in line.strip("|").split("|")]


def load_data():
    goal = list(rows("MECH_GOAL.md"))
    queue = {row[2]: row for row in goal if row[0].isdigit()}
    stages = [row for row in goal if len(row) == 3 and row[0] != "阶段"]
    refs = json.loads((REFS / "mapping.json").read_text(encoding="utf-8"))
    images = {ref["name"]: ref for ref in refs}
    credits = json.loads((HERE / "credits.json").read_text(encoding="utf-8"))
    if len(queue) != 18 or len(stages) != 8 or len(images) != 20:
        raise ValueError("Expected 18 new machines, 8 delivery stages and 20 portraits")
    if not credits.keys() <= queue.keys() or any(
        type(value) is not int or value < 0 for value in credits.values()
    ):
        raise ValueError("Invalid name or charge in credits.json")

    # Keep unresolved quotes separate from verified charges.
    reviews = {}
    for name in queue:
        folder = ROOT / "art" / name / "Hi3D"
        pending = folder / "billing-review.json"
        if not pending.is_file():
            continue
        data = json.loads(pending.read_text())
        quote = json.loads((folder / "inputs.json").read_text())["quoteSnapshot"]
        if (name in credits or (folder / "receipt.json").exists()
                or data["actual_points"] is not None
                or data["basis"] != "pending_reconciliation"
                or not re.fullmatch(r"[a-z0-9]{32}", data["task_id"])
                or data["task_id"] not in (folder / "README.md").read_text()
                or data["estimated_points"] != quote["estimated_points"]
                or data["estimated_points"] != BUDGET["pointsPerModel"]
                or data["sha256"] != json.loads((folder / "geometry.json").read_text())["sha256"]
                or data["balance_delta"] != data["before"] - data["after"]):
            raise ValueError(f"Review unresolved quote for {name}")
        reviews[name] = data
    held = sum(row["estimated_points"] for row in reviews.values())
    if sum(credits.values()) + held > BUDGET["limit"] or any(
        amount not in (0, BUDGET["pointsPerModel"]) for amount in credits.values()
    ):
        raise ValueError("Review recorded charges against the approved budget")

    items = []
    for name, weight, page, _, arms, equip, role in rows("PRIMA_INDEX.md"):
        if not re.match(r"^(轻型|中型|重型|突击型) ", weight):
            continue
        name = name.replace("**", "")
        ref = images[name]
        data = (REFS / ref["filename"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != ref["sha256"]:
            raise ValueError(f"Portrait changed for {name}")
        if not page.startswith(f"[{ref['pdf_page']} / {ref['printed_page']}]"):
            raise ValueError(f"Guide page mismatch for {name}")
        group, tons = weight.split()
        url = None
        previews = {}
        if name in queue:
            order, batch, _, number, status, note, record = queue[name]
            if group != batch or number != str(ref["pdf_page"]):
                raise ValueError(f"Goal table mismatch for {name}")
            links = re.findall(r"\]\(([^)]+)\)", record)
            if status == "已交付" and not links:
                raise ValueError(f"Missing delivery record for {name}")
            unit = ROOT / "art" / name
            review = unit / "Hi3D/Review.html"
            if review.is_file():
                header = review.read_text(encoding="utf-8").split("</header>", 1)[0]
                labels = (f"{order} / 18", f"<h1>{name}<", f"{group}机甲　·　{tons} 吨")
                if not all(label in header for label in labels):
                    raise ValueError(f"Review header mismatch for {name}: {weight}")
            site = "/" + name.lower().replace(" ", "-") + "/"
            if (unit / "concepts" / f"{name}.png").is_file():
                previews["前斜图"] = site
            if (unit / "Research/index.html").is_file():
                previews["实机"] = site + "reference/"
            for link in links:
                if link.startswith("../art/"):
                    if not (DOCS / unquote(link.split("#")[0])).is_file():
                        raise ValueError(f"Missing record for {name}: {link}")
                    if link.endswith(
                        (
                            "/Mechanical/README.md",
                            "/GameReady/README.md",
                            "/Motion/README.md",
                        )
                    ):
                        stage = {
                            "Mechanical": "mechanical",
                            "GameReady": "lod",
                            "Motion": "motion",
                        }[link.split("/")[-2]]
                        label = {
                            "mechanical": "拆件",
                            "lod": "四级 LOD",
                            "motion": "动作库",
                        }[stage]
                        url = previews[label] = site + stage + "/"
                    elif "/Hi3D/" in link and link.endswith("-Hi3D.glb"):
                        url = previews["原模"] = site + "360/"
                    elif link.endswith("/Fit/README.md"):
                        if name == "Summoner":
                            # This fit study uses the four-view reference rig.
                            previews["骨架试装"] = site + "kinematics/"
                        else:
                            url = previews["步态"] = site + "fit/"
                    elif link.endswith("/Research/measurements.json"):
                        previews["轮廓对照"] = site + "compare/"
                    elif link.endswith("/Hi3D/Review.html"):
                        url = previews["四视图"] = site + "views/"
                    elif link.endswith(".html"):
                        url = previews["前斜图"] = site
        else:
            order, status = "—", "模型已保留"
            if name == "Uller":
                note = "动作库已交付，作为后续质量基准。武器出口和损毁研究另列。"
                url = "/"
            elif name == "Kit Fox":
                note = "用户已确认完成，保留现有模型和动画。"
            else:
                raise ValueError(f"Missing from goal table: {name}")
        items.append(
            {
                "name": name,
                "group": group,
                "tons": tons,
                "arms": arms,
                "equip": equip,
                "role": role,
                "order": order,
                "status": status,
                "note": note,
                "page": ref["pdf_page"],
                "pos": ref["position"],
                "spent": credits.get(name, 0),
                "reserved": reviews.get(name, {}).get("estimated_points", 0),
                "delta": reviews.get(name, {}).get("balance_delta"),
                "url": url,
                "previews": {
                    key: path for key, path in previews.items() if path != url
                },
                "img": "data:image/jpeg;base64," + base64.b64encode(data).decode(),
            }
        )
    items.sort(key=lambda item: item["order"])
    if (
        [item["order"] for item in items[:18]] != [f"{n:02d}" for n in range(1, 19)]
        or [item["name"] for item in items[:18]] != list(queue)
        or len(items) != 20
        or {item["name"] for item in items} != set(images)
    ):
        raise ValueError("Check goal order and unique machine names against the guide")
    return items, stages


def main():
    items, stages = load_data()
    template = (HERE / "index.html").read_text(encoding="utf-8")
    checklist = "".join(
        f"<li><b>{escape(label)}</b><p>{escape(description)}</p><small>{escape(mode)}</small></li>"
        for label, description, mode in stages
    )
    DEST.mkdir(parents=True, exist_ok=True)
    for filename in ["index.html", "MechAssault-Progress.html"]:
        if filename != "index.html":
            for item in items:
                item["url"] = None
                item["previews"] = {}
        payload = json.dumps(items, ensure_ascii=False).replace("<", r"\u003c")
        output = template.replace("%%STAGES%%", checklist).replace("%%ITEMS%%", payload)
        output = output.replace("%%BUDGET%%", json.dumps(BUDGET))
        path = DEST / filename
        path.write_text(output, encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
