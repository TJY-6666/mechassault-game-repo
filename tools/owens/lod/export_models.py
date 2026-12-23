"""Serialize the four game meshes and moving convex proxies in the original node hierarchy."""

import sys

# isort: split
from source import MODEL, OUT, groups

# isort: split
import audit
import export

if __name__ == "__main__":
    batches = groups()
    assert len(batches) == 27
    if "--check" not in sys.argv:
        OUT.mkdir(exist_ok=True, parents=True)
        export.build(-1, MODEL, {key: [key] for key in batches})
        for level in range(4):
            export.build(level, MODEL, batches)
    audit.audit(MODEL, len(batches), len(batches))
