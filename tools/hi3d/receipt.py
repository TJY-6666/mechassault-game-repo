"""Check one completed Hi3D download locally. Never connects or submits work."""

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from quote_check import ROOT, require


def read(path):
    return json.loads(path.read_text())


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        file.write((json.dumps(data, indent=2) + "\n").encode())
        file.flush()
        os.fsync(file.fileno())
    os.replace(file.name, path)


def reconcile(root, name, receipt, record=False):
    plan = root / "tools/mech-plan"
    budget = read(plan / "budget.json")
    ledger = plan / "credits.json"
    credits = read(ledger)
    cost = budget["pointsPerModel"]
    goal = (root / "docs/MECH_GOAL.md").read_text().splitlines()
    rows = [
        [x.strip() for x in s.strip("|").split("|")] for s in goal if s.startswith("| ")
    ]
    queue = [r for r in rows if len(r) == 7 and r[0].isdigit()]
    require(name in [r[2] for r in queue], "未知机体")
    base = root / "art" / name / "Hi3D"
    entry = base / "receipt.json"
    task = receipt["task_id"]
    require(
        re.fullmatch("[a-z0-9]{32}", task)
        and f"`{task}`" in (base / "README.md").read_text(),
        "任务编号与提交记录不符",
    )
    require(receipt["status"] == "downloaded", "尚未取回原模")
    amount = receipt["before"] - receipt["after"]
    require(
        receipt["after"] >= 0 and amount == cost == receipt["estimated_points"],
        "余额变化和报价不一致",
    )
    require(receipt.get("actual_points") in (None, amount), "平台实扣与余额变化不符")
    inputs = read(base / "inputs.json")
    quote = inputs["quoteSnapshot"]
    require(
        quote["estimated_points"] == amount
        and all(
            quote["parameters"].get(k) == v for k, v in budget["generation"].items()
        ),
        "留档报价不匹配",
    )
    model = base / (name + "-Hi3D.glb")
    with model.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(
        model.stat().st_size == receipt["bytes"]
        and digest == receipt["sha256"] == read(base / "geometry.json")["sha256"],
        "原模与收据不一致",
    )
    # Only approved fields go into version control. Never copy an MCP response.
    saved = {
        "task_id": task,
        "before": receipt["before"],
        "after": receipt["after"],
        "charged": amount,
        "basis": "balance_delta"
        if receipt.get("actual_points") is None
        else "actual_points",
        "sha256": digest,
    }
    if entry.exists():
        require(read(entry) == saved, "已有不同收据")
    for other in (root / "art").glob("*/Hi3D/receipt.json"):
        if other != entry:
            row = read(other)
            require(
                row["task_id"] != task and row["sha256"] != digest,
                "该任务或模型已用于其他机体",
            )
    # An expired download may be recovered after the balance was reconciled.
    # Keep its original charge separate from proof of a downloaded file.
    charge = base / "charge.json"
    if charge.exists():
        require(
            read(charge) == {k: v for k, v in saved.items() if k != "sha256"},
            "余额记录与下载任务不符",
        )
    if name in credits:
        require(
            credits[name] == amount and (entry.exists() or charge.exists()),
            "已有费用记录，需人工核对",
        )
    else:
        active = next((r[2] for r in queue if r[4] != "已交付"), None)
        require(active == name, "只能登记当前机体")
        credits[name] = amount
    left = budget["limit"] - sum(credits.values())
    require(
        left >= 0 and all(v in (0, cost) for v in credits.values()),
        "不符合积分上限或单价",
    )
    if record:
        if not entry.exists():
            replace(entry, saved)
        if read(ledger) != credits:
            replace(ledger, credits)
    return saved, left


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("receipt", type=Path)
    parser.add_argument(
        "--record", action="store_true", help="登记已核对的费用和下载摘要"
    )
    args = parser.parse_args()
    data, left = reconcile(ROOT, args.name, read(args.receipt), args.record)
    print(
        args.name,
        "已登记" if args.record else "仅检查",
        data["charged"],
        "积分，账户余额",
        data["after"],
        "计入后剩余预算",
        left,
    )
