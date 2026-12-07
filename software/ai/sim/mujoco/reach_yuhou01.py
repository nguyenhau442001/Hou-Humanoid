#!/usr/bin/env python3
"""Reachability of the YuHou-01 Rev.C Phase 2 arms (yuhou01c2.xml): inverse kinematics of the palm centre to the test
targets of the Phase 2 plan, from several starting poses, inside the joint limits; each solution is then checked for
shell collisions (visual shells made collidable, as in clearance_yuhou01.py). Also the reachable workspace of one hand.

    python3 sim/mujoco/reach_yuhou01.py
    python3 sim/mujoco/reach_yuhou01.py --samples 20000      # workspace volume
"""
import argparse
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clearance_yuhou01 as clearance  # noqa: E402
from check_yuhou01 import SPECS  # noqa: E402

ARM_JOINTS = ["shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow", "wrist_pitch", "wrist_yaw"]
SHOULDER = np.array([0.0, 0.185, 1.422])              # left shoulder joint, standing (from the model)
# palm-centre targets for the left hand (world frame, robot facing +x): (target, both hands, waist yaw allowed);
# "both" mirrors the target for the right hand
TARGETS = {
    "arms down at the 12 deg rest": ([0.0, 0.27, 0.87], False, False),
    "arm forward, 0.55 m": (SHOULDER + [0.55, 0.0, 0.0], False, False),
    "arm overhead, 0.15 m above the head": ([0.05, 0.12, 1.89], False, False),
    "arm sideways, 0.55 m": (SHOULDER + [0.0, 0.55, 0.0], False, False),
    "hands meet in front of the chest": ([0.35, 0.03, 1.20], True, False),
    "cross-body to the right hip": ([0.25, -0.10, 0.98], False, False),
    "cross-body to the right hip, waist turning": ([0.25, -0.10, 0.98], False, True),
    "cross-body to the right shoulder": ([0.25, -0.16, 1.40], False, False),
    "cross-body to the right shoulder, waist turning": ([0.25, -0.16, 1.40], False, True),
    "hand 60 mm in front of the face": ([0.20, 0.03, 1.62], False, False),
    "hand on top of the head": ([0.0, 0.06, 1.82], False, False),
}
TOL = 0.02


def setup(sp):
    m = clearance.model(sp)
    d = mujoco.MjData(m)
    nested = clearance.contacts(m, d, clearance.ARM_REST_BASE)
    return m, d, nested


def names(side, waist=False):
    return [f"{side}_{n}_joint" for n in ARM_JOINTS] + (["waist_yaw_joint"] if waist else [])


def dofs(m, side, waist=False):
    js = names(side, waist)
    return [m.joint(n).dofadr[0] for n in js], [m.joint(n).qposadr[0] for n in js], [m.joint(n).id for n in js]


def ik(m, d, side, target, q0, iters=300, damp=0.05, waist=False):
    dof, qadr, jid = dofs(m, side, waist)
    lo, hi = m.jnt_range[jid, 0], m.jnt_range[jid, 1]
    q = np.clip(np.array(q0, float), lo, hi)
    site = m.site(f"{side}_palm").id
    jac = np.zeros((3, m.nv))
    for _ in range(iters):
        d.qpos[qadr] = q
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)
        err = np.array(target) - d.site_xpos[site]
        if np.linalg.norm(err) < 1e-3:
            break
        mujoco.mj_jacSite(m, d, jac, None, site)
        j = jac[:, dof]
        dq = j.T @ np.linalg.solve(j @ j.T + damp ** 2 * np.eye(3), err)
        q = np.clip(q + 0.5 * dq, lo, hi)
    d.qpos[qadr] = q
    mujoco.mj_kinematics(m, d)
    return q, float(np.linalg.norm(np.array(target) - d.site_xpos[site])), lo, hi


def solve(m, d, nested, target, both, waist=False, seeds=60, rng=None):
    """Best IK solution over several starting poses: reached and collision-free first, then smallest error."""
    rng = rng or np.random.default_rng(0)
    _, _, jid = dofs(m, "l", waist)
    lo, hi = m.jnt_range[jid, 0], m.jnt_range[jid, 1]
    n = len(jid)
    starts = [np.zeros(n), np.r_[[-1.0, 0.3, 0.0, -1.0, 0.0, 0.0], np.zeros(n - 6)]] + \
             [rng.uniform(lo, hi) for _ in range(seeds)]
    best = None
    for q0 in starts:
        mujoco.mj_resetData(m, d)
        for name, v in clearance.ARM_REST_BASE.items():
            d.qpos[m.joint(name).qposadr[0]] = v
        q, err, lo, hi = ik(m, d, "l", target, q0, waist=waist)
        pose = {**clearance.ARM_REST_BASE, **dict(zip(names("l", waist), q))}
        err_r = 0.0
        if both:
            mirror = [target[0], -target[1], target[2]]
            qr, err_r, _, _ = ik(m, d, "r", mirror, [q[0], -q[1], -q[2], q[3], -q[4], q[5]])
            pose.update({f"r_{n}_joint": v for n, v in zip(ARM_JOINTS, qr)})
        hits = {k: v - nested.get(k, 0.0) for k, v in clearance.contacts(m, d, pose).items()}
        hits = {k: v for k, v in hits.items() if v > 2.0}
        margin = float(np.min(np.minimum(q - lo, hi - q)))
        score = (max(err, err_r) > TOL, bool(hits), max(err, err_r))
        if best is None or score < best[0]:
            best = (score, max(err, err_r), hits, math.degrees(margin), q)
    return best[1:]


def workspace(m, d, nested, samples, voxel=0.05, seed=1):
    rng = np.random.default_rng(seed)
    _, qadr, jid = dofs(m, "l")
    lo, hi = m.jnt_range[jid, 0], m.jnt_range[jid, 1]
    site = m.site("l_palm").id
    free = set()
    for _ in range(samples):
        q = rng.uniform(lo, hi)
        pose = {**clearance.ARM_REST_BASE, **{f"l_{n}_joint": v for n, v in zip(ARM_JOINTS, q)}}
        hits = {k: v - nested.get(k, 0.0) for k, v in clearance.contacts(m, d, pose).items()}
        if any(v > 2.0 for v in hits.values()):
            continue
        free.add(tuple(np.floor(d.site_xpos[site] / voxel).astype(int)))
    return len(free) * voxel ** 3


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--samples", type=int, default=0)
    a = ap.parse_args()
    m, d, nested = setup(SPECS["c2"])
    print("Reachability, left palm centre (both hands where marked); pass = error <= 20 mm and no shell contact")
    results = {}
    for name, (target, both, waist) in TARGETS.items():
        err, hits, margin, q = solve(m, d, nested, target, both, waist)
        results[name] = (err, hits)
        ok = "PASS" if err <= TOL and not hits else "FAIL"
        text = ", ".join(f"{x}/{y} {v:.0f} mm" for (x, y), v in list(hits.items())[:2]) or "no contact"
        print(f"  {ok} {name:38s} error {1000 * err:5.0f} mm, joint margin {margin:5.1f} deg, {text}")
    if a.samples:
        print(f"collision-free workspace of the left palm: {workspace(m, d, nested, a.samples):.2f} m^3 "
              f"({a.samples} random arm poses, 50 mm voxels)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
