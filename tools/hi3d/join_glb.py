"""Reassemble an exported GLB from numbered local parts before offline review."""

import argparse
import hashlib
import re
import struct
from pathlib import Path

from inspect_glb import require

STEP = 24 * 1024 * 1024
MAX = 512 * 1024 * 1024
NAME = re.compile(
    r"(?P<asset>[A-Za-z ]+)-(?P<sha>[0-9a-f]{64})-(?P<i>[1-9][0-9]?)-of-(?P<n>[1-9][0-9]?)\.bin"
)


def join(parts, destination):
    """Reject incomplete, duplicate or mixed inputs. Preserve compressed bytes."""
    require(destination.suffix.lower() == ".glb", "需要 GLB 输出路径")
    by_number = {}
    identity = None
    for part in parts:
        match = NAME.fullmatch(part.name)
        require(
            match and not part.is_symlink() and part.is_file(), "分片文件名或类型不符"
        )
        asset, digest, number, total = match.groups()
        number, total = int(number), int(total)
        if identity is None:
            identity = (asset, digest, total)
        require(identity == (asset, digest, total), "混入另一份模型的分片")
        require(1 <= number <= total <= (MAX + STEP - 1) // STEP, "分片编号超出范围")
        require(number not in by_number, "重复分片")
        by_number[number] = part
    require(identity and len(by_number) == identity[2], "分片不全")
    with by_number[1].open("rb") as stream:
        header = stream.read(20)
    require(len(header) == 20, "首个分片缺少完整文件头")
    magic, version, size, length, tag = struct.unpack("<4sIII4s", header)
    require(
        (magic, version, tag) == (b"glTF", 2, b"JSON")
        and 0 < length <= size - 28
        and size <= MAX
        and (size + STEP - 1) // STEP == identity[2],
        "分片与 GLB 版本、长度不符",
    )
    for index, path in by_number.items():
        require(
            path.stat().st_size == min(STEP, size - (index - 1) * STEP), "分片长度错误"
        )
    # Check the complete digest before creating a new output, even when the
    # original GLB has a compression extension that still needs decoding.
    data = bytearray()
    for i in sorted(by_number):
        with by_number[i].open("rb") as stream:
            data.extend(stream.read(STEP + 1))
    require(
        len(data) == size and hashlib.sha256(data).hexdigest() == identity[1],
        "分片校验失败",
    )
    with destination.open("xb") as output:
        output.write(data)
    return size, identity[1]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("parts", type=Path, nargs="+")
    args = cli.parse_args()
    print(*join(args.parts, args.output))
