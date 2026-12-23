"""Bake PBR per LOD with the original embedded maps and mesh-local AO."""

import sys

# isort: split
import source

# isort: split
import bake

if __name__ == "__main__":
    assert len(source.groups()) == 27
    for n in list(map(int, sys.argv[1:])) or range(4):
        bake.bake(n)
