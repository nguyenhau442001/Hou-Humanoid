#!/usr/bin/env python3
"""Static joint torques of YuHou-01 standing on one foot, with and without a sideways acceleration of the body.

The left foot is the base. The pelvis stays level; the stance hip and ankle roll by the same angle, so the whole-body
CoM sits over the centre of the left foot (solved by bisection). The right leg is lifted (hip -30 deg, knee 60 deg).
Each joint's torque is the moment of the gravity load it carries about its axis: for a stance-leg joint, every body
on the far side of it from the foot; for any other joint, its own subtree. A lateral acceleration a is added as a
tilted effective gravity (0, +-a, -g), which gives the quasi-static load of a weight shift or a sideways push.
This is statics, not dynamics: it ignores the angular acceleration of the links and any impact.

    python3 sim/mujoco/statics_yuhou01.py --rev b
    python3 sim/mujoco/statics_yuhou01.py --rev b --accel 0 1.4 3.0
"""
import argparse
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_yuhou01 as check  # noqa: E402

G = 9.81
SWING = {"r_hip_pitch_joint": -math.radians(30), "r_knee_joint": math.radians(60),
         "r_ankle_pitch_joint": -math.radians(30)}


def subtree(m, body):
    ids, out = {body}, set()
    for b in range(m.nbody):
        p = b
        while p > 0 and p not in ids:
            p = m.body_parentid[p]
        if p in ids:
            out.add(b)
    return out


def pose_single_support(m, d, roll):
    mujoco.mj_resetData(m, d)
    q = {**check.pose(m, 10), **SWING, "l_hip_roll_joint": roll, "l_ankle_roll_joint": -roll}
    for name, v in q.items():
        d.qpos[m.joint(name).qposadr[0]] = v
    mujoco.mj_forward(m, d)
    com = d.subtree_com[m.body("pelvis").id]
    foot = d.geom_xpos[m.geom("l_foot").id]
    return com[1] - foot[1], com[0] - foot[0]


def balance(m, d):
    lo, hi = math.radians(-20), math.radians(20)
    f_lo = pose_single_support(m, d, lo)[0]
    for _ in range(50):
        mid = (lo + hi) / 2
        f_mid = pose_single_support(m, d, mid)[0]
        if (f_mid > 0) == (f_lo > 0):
            lo, f_lo = mid, f_mid
        else:
            hi = mid
    return mid, pose_single_support(m, d, mid)


def torques(m, d, gvec):
    stance = set()
    b = m.body("l_foot_link").id
    while b > 0:
        stance.add(b)
        b = m.body_parentid[b]
    out = {}
    for jid in range(m.njnt):
        if m.jnt_type[jid] != mujoco.mjtJoint.mjJNT_HINGE:
            continue
        child = m.jnt_bodyid[jid]
        p, axis = d.xanchor[jid], d.xaxis[jid]
        if child in stance and m.joint(jid).name.startswith("l_"):
            load = set(range(1, m.nbody)) - subtree(m, child)   # the foot carries everything on the other side
            sign = -1.0
        else:
            load, sign = subtree(m, child), 1.0
        tau = sum(np.cross(d.xipos[k] - p, m.body_mass[k] * gvec) @ axis for k in load)
        out[m.joint(jid).name] = sign * tau
    return out


def run(sp, accels=(0.0, 1.4, 3.0), verbose=True):
    m = check.load(sp)
    d = mujoco.MjData(m)
    roll, (dy, dx) = balance(m, d)
    rated, peak = check.rated_torque(sp), {}
    for i in range(m.nu):
        peak[m.actuator(i).name] = abs(m.actuator_forcerange[i, 1])
    linkage = "l_ankle_a" in rated                       # Rev.C: the ankle joints are driven by two motors
    rows, motors = {}, {}
    linkage_jac = None
    if linkage:
        import ankle_linkage as AL
        qa = lambda n: d.qpos[m.joint(n).qposadr[0]]                    # noqa: E731
        linkage_jac = AL.jacobian(AL.Geometry(), qa("l_ankle_pitch_joint"), qa("l_ankle_roll_joint"))
    for a in accels:
        worst, wm = {}, 0.0
        for s in (1, -1):
            t = torques(m, d, np.array([0.0, s * a, -G]))
            for n, v in t.items():
                worst[n] = max(worst.get(n, 0.0), abs(v))
            if linkage_jac is not None:            # both motors share the signed pitch and roll load: tau_m = J^-T tau
                tm = np.linalg.solve(linkage_jac.T, [t["l_ankle_pitch_joint"], t["l_ankle_roll_joint"]])
                wm = max(wm, float(np.max(np.abs(tm))))
        rows[a], motors[a] = worst, wm
    if verbose:
        print(f"{sp.OUT.stem}: left-foot stance, hip and ankle roll {math.degrees(roll):.1f} deg, "
              f"CoM {1000 * dx:+.0f} mm ahead of the foot centre")
        joints = ["l_hip_roll_joint", "l_hip_pitch_joint", "l_knee_joint", "l_ankle_pitch_joint",
                  "l_ankle_roll_joint", "l_hip_yaw_joint", "waist_yaw_joint"]
        print(f"  {'joint':22s}" + "".join(f"   a={a:3.1f}: Nm /rated /peak" for a in accels))
        for n in joints:
            if rated.get(n, 0) > 0 and n in peak:
                cells = [f"   {rows[a][n]:9.1f} {rows[a][n] / rated[n]:6.2f} {rows[a][n] / peak[n]:5.2f}"
                         for a in accels]
            else:
                cells = [f"   {rows[a][n]:9.1f}      -     -" for a in accels]
            print(f"  {n:22s}" + "".join(cells))
        if linkage:
            print(f"  {'one ankle RS03 (worst)':22s}" + "".join(
                f"   {motors[a]:9.1f} {motors[a] / 20:6.2f} {motors[a] / 60:5.2f}" for a in accels))
    return roll, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", choices=sorted(check.SPECS), default="b")
    ap.add_argument("--accel", type=float, nargs="+", default=[0.0, 1.4, 3.0], help="lateral accelerations, m/s2")
    a = ap.parse_args()
    run(check.SPECS[a.rev], a.accel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
