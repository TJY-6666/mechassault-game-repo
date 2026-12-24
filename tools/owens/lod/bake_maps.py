"""Bake PBR per LOD with the original embedded maps and mesh-local AO."""

import sys

# isort: split
import source

# isort: split
import bake
from variant import GROUP_COUNT

if __name__ == "__main__":
    assert len(source.groups()) == GROUP_COUNT
    for n in list(map(int, sys.argv[1:])) or range(4):
        bake.bake(n)
