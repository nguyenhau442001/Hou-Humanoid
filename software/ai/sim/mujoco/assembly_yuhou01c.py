#!/usr/bin/env python3
"""YuHou-01 Rev.C assembly check, standing at qpos0: the leg shells join and the motors' mass sits in the motors.

1. Every parent -> child pair down each leg (pelvis to foot) has its visual shells within GAP_MM of each other, so
   no joint shows an open gap. A pair's gap is the larger of two lower bounds on the true distance between its
   closest shell geoms, mj_geomDistance and their world AABB gap: the first alone reported 0 mm for a real 12 mm
   gap between two parallel rounded boxes.
2. Every actuator envelope cylinder (RS04 / RS03) carries its motor's mass, and every body still weighs its MASS
   budget, so the CoM and inertia of each link follow where its motors are.

    python3 sim/mujoco/assembly_yuhou01c.py --rev c2      # exit 1 on a gap or a misplaced motor mass
"""
import argparse
import itertools
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yuhou01c2_mjcf  # noqa: E402
import yuhou01c_mjcf  # noqa: E402

SPECS = {"c": yuhou01c_mjcf, "c2": yuhou01c2_mjcf}
GAP_MM = 2.0
LEG = ("hip_yaw", "hip_roll", "thigh", "shank", "ankle", "foot")


def aabb(m, d, g):
    c, h = m.geom_aabb[g][:3], m.geom_aabb[g][3:]
    pts = d.geom_xpos[g] + (c + np.array(list(itertools.product(*[(-x, x) for x in h])))) @ \
        d.geom_xmat[g].reshape(3, 3).T
    return pts.min(0), pts.max(0)


def gap(m, d, a, b):
    """Gap (m) between the visual shells of bodies a and b, 0 when they touch or overlap."""
    ga, gb = ([g for g in range(m.ngeom) if m.geom_bodyid[g] == m.body(n).id and m.geom_group[g] == 1]
              for n in (a, b))
    if not ga or not gb:
        return float("inf")
    best = float("inf")
    for i, j in itertools.product(ga, gb):
        (lo1, hi1), (lo2, hi2) = aabb(m, d, i), aabb(m, d, j)
        box = float(np.linalg.norm(np.maximum(0, np.maximum(lo1 - hi2, lo2 - hi1))))
        best = min(best, max(mujoco.mj_geomDistance(m, d, i, j, 1.0, np.zeros(6)), box))
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", choices=sorted(SPECS), default="c2")
    sp = SPECS[ap.parse_args().rev]
    m = mujoco.MjModel.from_xml_path(str(sp.OUT))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    bad = []

    print(f"{sp.OUT.name}: shell gaps down the legs (mm, 0 = touching or overlapping), limit {GAP_MM:g}")
    for s in "lr":
        chain = ["pelvis"] + [f"{s}_{n}_link" for n in LEG]
        for a, b in zip(chain, chain[1:]):
            mm = 1000 * gap(m, d, a, b)
            flag = mm > GAP_MM
            print(f"  {a + ' -> ' + b:34s} {mm:7.1f}{'   <- open' if flag else ''}")
            bad += [f"{a}/{b} gap {mm:.1f} mm"] if flag else []

    print("motor masses on their envelopes; body mass vs budget (kg)")
    xml = ET.parse(sp.OUT).getroot()
    for body in xml.iter("body"):
        name = body.get("name")
        motors = [g for g in body.findall("geom") if g.get("class") == "env" and g.get("type") == "cylinder"]
        empty = [g for g in motors if float(g.get("mass", 0)) <= 0]
        key = name[2:] if name[:2] in ("l_", "r_") else name
        key = key[:-5] if key.endswith("_link") else key
        budget, kg = sp.MASS.get(key), m.body_mass[m.body(name).id]
        off = budget is not None and abs(kg - budget) > 1e-6
        if motors or off:
            print(f"  {name:24s} {kg:6.3f} / {budget if budget is not None else '-':>6}   motors "
                  f"{sum(float(g.get('mass', 0)) for g in motors):.2f}"
                  + ("   <- motor without mass" if empty else "") + ("   <- off budget" if off else ""))
            bad += [f"{name}: motor envelope without mass"] if empty else []
            bad += [f"{name}: {kg:.3f} kg, budget {budget}"] if off else []
    for msg in bad:
        print(f"FAIL {msg}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
