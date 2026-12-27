"""Summoner's telescoping knee actuator in units of the pin landmarks.

Level 0 here is the machining master. Levels 1 through 4 produce LOD0–LOD3.
The rod, bore, floor and pin centres are never shifted for tessellation.
Each ring's final number is the coarsest level where it is still needed.
"""

import math

import numpy as np


def revolve(axis, rows, level, steps):
    """Turn a half-section. The return path cuts the inside of a blind bore."""
    n = steps[level]
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    radial = np.cross(axis, np.eye(3)[np.argmin(np.abs(axis))])
    radial /= np.linalg.norm(radial)
    tangent = np.cross(axis, radial)
    angles = (np.arange(n) + 0.5) * math.tau / n
    unit = np.outer(np.cos(angles), radial) + np.outer(np.sin(angles), tangent)
    profile = [(z, r, paint) for z, r, paint, keep in rows if level <= keep]
    rings, faces, colors = [], [], []
    for k, (z, r, paint) in enumerate(profile):
        rings.append(z * axis + r * unit)
        if k:
            for j in range(n):
                a = k * n + j
                b = k * n + (j + 1) % n
                faces.extend([(a - n, b - n, b), (a - n, b, a)])
                colors.extend([paint, paint])
    end = (len(rings) - 1) * n
    for j in range(1, n - 1):
        faces.extend([(0, j + 1, j), (end, end + j, end + j + 1)])
        colors.extend([profile[0][2], profile[-1][2]])
    return np.vstack(rings), np.array(faces), colors


def sections(distance, radius, ratios):
    outer, rod = [f * distance / radius for f in ratios]
    assert outer > 6 and rod > 5 and outer + rod > distance / radius
    # The transverse journals have a rounded centre, stepped washers and an
    # inset on each end. The seats clear the ball even at full compression.
    journal = [
        (0, 0.87, "edge", 4),
        (0.25, 0.83, "edge", 1),
        (0.5, 0.70, "edge", 3),
        (0.68, 0.51, "trim", 1),
        (0.8, 0.36, "edge", 4),
        (1.20, 0.36, "shell", 2),
        (1.23, 0.58, "inner", 1),
        (1.27, 0.69, "trim", 3),
        (1.46, 0.69, "edge", 1),
        (1.48, 0.61, "inner", 0),
        (1.55, 0.61, "well", 0),
        (1.6, 0.68, "bright", 3),
        (1.72, 0.68, "shell", 1),
        (1.78, 0.58, "trim", 4),
        (1.78, 0.43, "edge", 1),
        (1.72, 0.36, "inner", 0),
        (1.74, 0.32, "paint", 0),
    ]
    pin = [
        (-z, r, journal[i + 1][2] if i + 1 < len(journal) else c, lod)
        for i, (z, r, c, lod) in reversed(list(enumerate(journal)))
        if i
    ] + journal
    seat = [
        (0.94, 0.17, "inner", 3),
        (0.88, 0.38, "inner", 1),
        (0.76, 0.58, "edge", 2),
        (0.64, 0.74, "copper", 3),
        (0.68, 0.85, "edge", 1),
        (0.95, 0.91, "shell", 4),
        (1.09, 0.99, "trim", 2),
        (1.32, 0.99, "edge", 0),
        (1.40, 0.9, "inner", 1),
    ]
    cylinder = seat + [
        (1.49, 0.9, "well", 0),
        (1.60, 1.03, "edge", 3),
        (1.77, 1.03, "trim", 0),
        (1.86, 0.99, "inner", 1),
        (2.02, 0.99, "paint", 1),
        (2.09, 1, "oxide", 0),
        (outer - 2.12, 1, "olive", 3),
        (outer - 2.02, 1.04, "oxide", 0),
        (outer - 1.76, 1.04, "paint", 2),
        (outer - 1.69, 1, "oxide", 0),
        (outer - 1.5, 1, "olive", 1),
        (outer - 1.43, 0.93, "well", 0),
        (outer - 1.27, 0.93, "inner", 1),
        (outer - 1.16, 1.10, "trim", 2),
        (outer - 0.81, 1.10, "shell", 0),
        (outer - 0.77, 1.06, "bright", 0),
        (outer - 0.62, 1.06, "inner", 1),
        (outer - 0.57, 1.10, "bright", 0),
        (outer - 0.34, 1.10, "edge", 3),
        (outer - 0.24, 0.99, "trim", 2),
        (outer - 0.24, 0.89, "edge", 1),
        (outer - 0.10, 0.89, "inner", 0),
        (outer, 0.83, "shell", 4),
        (outer, 0.68, "lip", 4),
        (outer - 0.34, 0.68, "copper", 2),
        (outer - 0.4, 0.72, "inner", 0),
        (outer - 0.85, 0.72, "well", 0),
        (outer - 0.9, 0.68, "inner", 1),
        (2.34, 0.68, "inner", 4),
    ]
    piston = seat + [
        (1.51, 0.88, "shell", 2),
        (1.58, 0.95, "lip", 1),
        (1.7, 0.95, "paint", 0),
        (1.77, 0.89, "oxide", 2),
        (1.92, 0.87, "shell", 1),
        (2.04, 0.74, "edge", 3),
        (2.04, 0.62, "inner", 1),
        (2.16, 0.60, "trim", 0),
        (2.23, 0.54, "well", 4),
        (rod - 0.55, 0.54, "bright", 1),
        (rod - 0.51, 0.54, "copper", 0),
        (rod - 0.36, 0.54, "inner", 0),
        (rod, 0.54, "bright", 4),
    ]
    return (pin, cylinder, piston)


def make(upper, lower, radius, ratios, level):
    """Output vertices relative to each of the two pin centres."""
    axis = np.subtract(lower, upper, dtype=float)
    pin, cylinder, piston = sections(np.linalg.norm(axis), radius, ratios)
    for name, origin, direction, section, steps in (
        ("UpperPin", upper, [1, 0, 0], pin, (32, 12, 10, 8, 6)),
        ("LowerPin", lower, [1, 0, 0], pin, (32, 12, 10, 8, 6)),
        ("Cylinder", upper, axis, cylinder, (48, 20, 14, 10, 8)),
        ("Piston", lower, -axis, piston, (40, 16, 12, 10, 8)),
    ):
        p, f, labels = revolve(direction, section, level, steps)
        yield name, origin, p * radius, f, labels
