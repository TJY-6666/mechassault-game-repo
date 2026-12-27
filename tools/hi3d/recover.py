"""Validate a manually retrieved original GLB against a charged task, offline."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from inspect_glb import inspect
from quote_check import ROOT, require
from receipt import read

LIMIT = 600_000_000
VIEWS = ["front.png", "back.png", "left.png", "right.png"]


def model_bytes(source):
    """Read only the original model, never extract paths or ancillary files."""
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as z:
            models = [
                m
                for m in z.infolist()
                if m.filename.lower().endswith(".glb")
                and not m.filename.startswith("__MACOSX/")
            ]
            require(len(models) == 1, "请指定一个原始 GLB，或只含一份模型的 ZIP")
            info = models[0]
            require(28 <= info.file_size <= LIMIT, "GLB 长度异常")
            with z.open(info) as f:
                data = f.read(LIMIT + 1)
            require(len(data) == info.file_size, "压缩包内文件长度不一致")
            return data
    require(
        source.suffix.lower() == ".glb" and 28 <= source.stat().st_size <= LIMIT,
        "请提供原始 GLB 或 ZIP",
    )
    return source.read_bytes()


def check_charge(root, name, task):
    plan = root / "tools/mech-plan"
    ledger = read(plan / "credits.json")
    budget = read(plan / "budget.json")
    require(name in ledger and Path(name).name == name, "该机体尚未登记扣费")
    base = root / "art" / name / "Hi3D"
    charge = read(base / "charge.json")
    require(
        re.fullmatch("[a-z0-9]{32}", task)
        and task == charge["task_id"]
        and f"`{task}`" in (base / "README.md").read_text(),
        "非本机已登记任务",
    )
    inputs = read(base / "inputs.json")
    quote = inputs["quoteSnapshot"]
    require(
        ledger[name]
        == charge["charged"]
        == charge["before"] - charge["after"]
        == quote["estimated_points"]
        == budget["pointsPerModel"]
        and charge["after"] >= 0,
        "实扣与报价或账本不符",
    )
    require(
        all(quote["parameters"].get(k) == v for k, v in budget["generation"].items()),
        "原任务参数不一致",
    )
    hashes = inputs["sha256"]
    require(
        list(hashes) == VIEWS and len(set(hashes.values())) == 4,
        "四视图缺失、重复或顺序错误",
    )
    for view, digest in hashes.items():
        require(
            hashlib.sha256((base / view).read_bytes()).hexdigest() == digest,
            "四视图已更改",
        )
    return base, charge


def check_candidate(root, name, task, source):
    base, charge = check_charge(root, name, task)
    data = model_bytes(source)
    digest = hashlib.sha256(data).hexdigest()
    for report in (root / "art").glob("*/Hi3D/geometry.json"):
        require(
            (report.parent == base) == (read(report)["sha256"] == digest),
            "其他机体的文件或与存档不一致",
        )
    for receipt in (root / "art").glob("*/Hi3D/receipt.json"):
        row = read(receipt)
        require(
            (receipt.parent == base) == (row["sha256"] == digest)
            and (receipt.parent == base) == (row["task_id"] == task),
            "已有不同的收据或重复使用了其他机体",
        )
    for model in (root / "art").glob("*/Hi3D/*-Hi3D.glb"):
        if model.parent == base or model.stat().st_size == len(data):
            with model.open("rb") as f:
                require(
                    (model.parent == base)
                    == (hashlib.file_digest(f, "sha256").hexdigest() == digest),
                    "原模冲突或重复",
                )
    report = inspect(data)
    require(
        len(report["primitives"]) == 1 and report["primitives"][0]["uv"] is not None,
        "需单图元原始母版和 UV",
    )
    material = report["primitives"][0]["material"]
    require(material is not None, "未绑定材质")
    roles = report["material_textures"][material]
    a, b = roles.get("baseColorTexture"), roles.get("metallicRoughnessTexture")
    require(
        a is not None
        and b is not None
        and a != b
        and report["images"][a]["sha256"] != report["images"][b]["sha256"],
        "缺少独立基础色或金属粗糙度贴图",
    )
    return data, report, charge


def stage(out, name, data, report, charge):
    """Stage a candidate for visual inspection only, never mark as a download."""
    out.mkdir(parents=True, exist_ok=False)
    with (out / (name + "-Hi3D.glb")).open("xb") as f:
        f.write(data)
    with (out / "geometry.json").open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
    with (out / "candidate.json").open("x") as f:
        json.dump(
            {
                **charge,
                "bytes": len(data),
                "sha256": report["sha256"],
                "status": "pending_review",
            },
            f,
            indent=2,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("task", help="已登记的成功任务编号")
    parser.add_argument("source", type=Path, help="原始 GLB 或只含一份模型的 ZIP")
    parser.add_argument("--stage", type=Path, help="可选，暂存到新的仓库外目录")
    args = parser.parse_args()
    raw, summary, debit = check_candidate(ROOT, args.name, args.task, args.source)
    print(
        args.name,
        summary["topology"]["triangles"],
        "三角面",
        [i["size"] for i in summary["images"]],
        summary["sha256"],
    )
    if args.stage:
        require(not args.stage.resolve().is_relative_to(ROOT), "暂存目录应在仓库外")
        stage(args.stage, args.name, raw, summary, debit)
    print("仅通过本地格式和历史记录检查。仍须核对来源、外形和渲染。未登记下载或扣费。")
