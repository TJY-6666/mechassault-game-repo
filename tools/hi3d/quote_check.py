"""本地核对已确认的预算、当前机体、四图输入和服务端报价。没有网络或扣费操作。"""

import argparse
import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "tools/mech-plan"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(name, active, budget, credits, quote, now):
    require(name == active, "机体与当前队列不符")
    require(not credits.get(name), "已登记该机体的费用，应查询原任务")
    require(
        budget["attemptsPerModel"] == 1
        and not budget["autoRetry"]
        and not budget["autoTopUp"],
        "预算范围有变化",
    )
    cost = budget["pointsPerModel"]
    require(
        all(type(n) is int and n in (0, cost) for n in credits.values()),
        "历史积分记录有误",
    )
    remaining = budget["limit"] - sum(credits.values())
    require(
        remaining >= cost and quote["available_points"] >= cost, "余额或剩余预算不足"
    )
    require(
        quote["can_submit"] is True and quote["estimated_points"] == cost,
        "报价未获同价预算覆盖",
    )
    require(
        datetime.fromisoformat(quote["expires_at"]) > now,
        "报价已到期",
    )
    for field, value in budget["generation"].items():
        require(
            quote["parameters"].get(field) == value, f"{field} 和确认的报价配置不同"
        )
    require(quote["parameters"].get("source_image_index") == 0, "主图应为正面")
    require(not quote["parameters"].get("prompt"), "请核查附加提示词")
    return remaining - cost


def verify(name, quote):
    budget = json.loads((PLAN / "budget.json").read_text())
    credits = json.loads((PLAN / "credits.json").read_text())
    lines = (ROOT / "docs/MECH_GOAL.md").read_text().splitlines()
    queue = []
    for line in lines:
        fields = [s.strip() for s in line.strip("|").split("|")]
        if len(fields) == 7 and fields[0].isdigit() and fields[4] != "已交付":
            queue.append(fields[2])
    remaining = check(
        name, queue[0] if queue else None, budget, credits, quote, datetime.now(UTC)
    )
    source = ROOT / "art" / name / "Hi3D"
    require(not any(source.glob("*.glb")), "已有模型，避免重复提交")
    inputs = json.loads((source / "inputs.json").read_text())
    require(
        list(inputs["sha256"]) == ["front.png", "back.png", "left.png", "right.png"],
        "输入视图顺序有误",
    )
    require(len(set(inputs["sha256"].values())) == 4, "存在重复图片")
    for image, digest in inputs["sha256"].items():
        require(
            sha256((source / image).read_bytes()).hexdigest() == digest,
            "输入图片已变化",
        )
    return remaining


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("quote", type=Path, help="只读本机的报价快照，勿包含凭据")
    args = parser.parse_args()
    remaining = verify(args.name, json.loads(args.quote.read_text()))
    print(
        f"{args.name} 价格与输入符合记录。若执行，剩余预算 {remaining} 积分。仍须核查已有任务和提交记录。"
    )
