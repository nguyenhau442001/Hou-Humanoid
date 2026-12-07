#!/usr/bin/env python3
"""Check YuHou-01 (yuhou01.xml) in MuJoCo physics: mass, height, and whether the assumed actuators hold the robot
standing and in a squat. Each pose is held for a few seconds by the joint position servos; the report gives, per
joint, the mean torque against the actuator's rated (continuous) and peak torque.

    python3 sim/mujoco/check_yuhou01.py
    python3 sim/mujoco/check_yuhou01.py --squat 60

Exit code 1 if the robot falls or a joint needs more than its peak torque.
"""
import argparse
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yuhou01_mjcf  # noqa: E402
import yuhou01b_mjcf  # noqa: E402
import yuhou01c2_mjcf  # noqa: E402
import yuhou01c_mjcf  # noqa: E402

# Rev.A (A+), Rev.B (athletic), Rev.C Phase 1, Rev.C Phase 2
SPECS = {"a": yuhou01_mjcf, "b": yuhou01b_mjcf, "c": yuhou01c_mjcf, "c2": yuhou01c2_mjcf}
spec = yuhou01_mjcf


def rated_torque(sp):
    r = {f"{s}_{n}_joint": sp.ACT[a][0] for s in "lr" for n, *_, a in sp.LEG + sp.ARM}
    r.update({f"{n}_joint": sp.ACT[a][0] for n, *_, a in sp.BODY})
    r.update(getattr(sp, "RATED", {}))                   # actuators that are not on a joint (Rev.C ankle tendons)
    return r


def load(sp=None):
    return mujoco.MjModel.from_xml_path(str((sp or spec).OUT))


def pose(model, squat_deg):
    """Joint targets: knees bent by squat_deg, hips and ankles by half, so the pelvis stays over the ankles and the
    torso upright (thigh and shank are almost the same length); arms 10 deg out (A-pose)."""
    q = {}
    k = math.radians(squat_deg)
    for s, sign in (("l", 1), ("r", -1)):
        q[f"{s}_hip_pitch_joint"] = -k / 2
        q[f"{s}_knee_joint"] = k
        q[f"{s}_ankle_pitch_joint"] = -k / 2
        q[f"{s}_shoulder_roll_joint"] = sign * math.radians(10)
    return q


def settle(model, targets, seconds):
    data = mujoco.MjData(model)
    for name, value in targets.items():
        data.qpos[model.joint(name).qposadr[0]] = value
    mujoco.mj_forward(model, data)
    sole = min(data.site(f"{s}_sole").xpos[2] for s in "lr")
    data.qpos[2] -= sole - 0.001                              # feet on the floor
    for i in range(model.nu):
        if model.actuator_trntype[i] == mujoco.mjtTrn.mjTRN_TENDON:     # target = the tendon's length at the pose
            data.ctrl[i] = data.ten_length[model.actuator_trnid[i, 0]]
        else:
            data.ctrl[i] = targets.get(model.actuator(i).name, 0.0)
    mujoco.mj_forward(model, data)
    steps = int(seconds / model.opt.timestep)
    tail, forces, z_min = steps // 2, [], data.qpos[2]
    for i in range(steps):
        mujoco.mj_step(model, data)
        z_min = min(z_min, data.qpos[2])
        if i >= tail:
            forces.append(np.abs(data.actuator_force.copy()))
    up = data.xmat[model.body("pelvis").id].reshape(3, 3)[:, 2]
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, up[2]))))
    return data, np.mean(forces, axis=0), tilt


def support(model, d):
    """Static stability: CoM ground projection against the support rectangle of both feet (margin to its nearest
    edge, mm) and the sideways shift the CoM needs to sit over one foot's centre (mm)."""
    com = d.subtree_com[model.body("pelvis").id][:2]
    corners = []
    for s in "lr":
        gid = model.geom(f"{s}_foot").id
        c, half, rot = d.geom_xpos[gid], model.geom_size[gid], d.geom_xmat[gid].reshape(3, 3)
        corners += [c[:2] + (rot @ np.array([sx * half[0], sy * half[1], 0]))[:2] for sx in (-1, 1) for sy in (-1, 1)]
    lo, hi = np.min(corners, axis=0), np.max(corners, axis=0)
    margin = min(com[0] - lo[0], hi[0] - com[0], com[1] - lo[1], hi[1] - com[1])
    shift = abs(com[1] - d.geom_xpos[model.geom("l_foot").id][1])
    return 1000 * margin, 1000 * shift


def run(squat_deg=60.0, seconds=3.0, verbose=True, sp=None):
    sp = sp or spec
    model = load(sp)
    RATED = rated_torque(sp)
    mass = float(model.body_subtreemass[model.body("pelvis").id])
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    height = data.site("head_top").xpos[2] - data.site("l_sole").xpos[2]
    result = {"mass": mass, "height": height, "poses": {}}
    for label, deg in (("stand", 10.0), ("squat", squat_deg)):
        d, force, tilt = settle(model, pose(model, deg), seconds)
        names = [model.actuator(i).name for i in range(model.nu)]
        peak = np.abs(model.actuator_forcerange[:, 1])
        rated = np.array([RATED[n] for n in names])
        margin, shift = support(model, d)
        result["poses"][label] = {"tilt": tilt, "pelvis_z": float(d.qpos[2]), "margin": margin, "shift": shift,
                                  "torque": dict(zip(names, force)),
                                  "rated": dict(zip(names, force / rated)),
                                  "peak": dict(zip(names, force / peak))}
    if verbose:
        print(f"{sp.OUT.stem.upper()}: mass {mass:.1f} kg, height {height:.3f} m")
        for label, r in result["poses"].items():
            print(f"\n{label}: pelvis {r['pelvis_z']:.3f} m, tilt {r['tilt']:.1f} deg, CoM {r['margin']:.0f} mm inside "
                  f"the support area, {r['shift']:.0f} mm from one foot's centre")
            print(f"  {'joint':24s} {'Nm':>7s} {'/rated':>7s} {'/peak':>7s}")
            for n in sorted(r["torque"], key=lambda n: -r["rated"][n])[:8]:
                print(f"  {n:24s} {r['torque'][n]:7.1f} {r['rated'][n]:7.2f} {r['peak'][n]:7.2f}")
    return result


def failed(result):
    for r in result["poses"].values():
        if r["tilt"] > 20 or max(r["peak"].values()) > 1.0:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--squat", type=float, default=60.0, help="knee bend of the squat, deg")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--rev", choices=sorted(SPECS), default="a",
                    help="a: Rev.A, b: Rev.B, c: Rev.C Phase 1, c2: Phase 2")
    a = ap.parse_args()
    return 1 if failed(run(a.squat, a.seconds, sp=SPECS[a.rev])) else 0


if __name__ == "__main__":
    sys.exit(main())
