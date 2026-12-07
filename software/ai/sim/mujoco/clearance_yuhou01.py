#!/usr/bin/env python3
"""Shell clearance of YuHou-01 across a set of poses: the visual shell geoms are made collidable in a copy of the model,
each pose is set kinematically (no physics), and every shell-to-shell contact between bodies that are not parent and
child is reported with its penetration depth. Contacts already present when standing are the nested housings the
design means to overlap (actuator inside its shell): for those pairs a pose counts only the extra depth beyond
standing.

    python3 sim/mujoco/clearance_yuhou01.py --rev b
    python3 sim/mujoco/clearance_yuhou01.py --rev a --limit 2

Exit code 1 if a new contact in any pose is deeper than --limit mm.
"""
import argparse
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_yuhou01 import SPECS  # noqa: E402

D = math.radians
STAND = {"l_knee_joint": D(10), "r_knee_joint": D(10), "l_hip_pitch_joint": -D(5), "r_hip_pitch_joint": -D(5),
         "l_ankle_pitch_joint": -D(5), "r_ankle_pitch_joint": -D(5),
         "l_shoulder_roll_joint": D(10), "r_shoulder_roll_joint": -D(10)}


def legs(side, hip, knee, ankle=None, roll=0.0):
    ankle = -(hip + knee) if ankle is None else ankle
    sign = 1 if side == "l" else -1
    return {f"{side}_hip_pitch_joint": D(hip), f"{side}_knee_joint": D(knee), f"{side}_ankle_pitch_joint": D(ankle),
            f"{side}_hip_roll_joint": sign * D(roll)}


POSES = {
    "squat 90": {**STAND, **legs("l", -45, 90), **legs("r", -45, 90)},
    "deep squat 130": {**STAND, **legs("l", -75, 130, -50), **legs("r", -75, 130, -50)},
    "long step": {**STAND, **legs("l", -45, 30), **legs("r", 25, 15)},
    "knee raise": {**STAND, **legs("l", -90, 100), **legs("r", 0, 5, roll=8)},
    "cross step": {**STAND, **legs("l", -20, 20, roll=-10), **legs("r", 5, 10)},
    "toe off": {**STAND, **legs("l", 20, 30, 25), **legs("r", -30, 20)},
    "sit": {**STAND, **legs("l", -95, 95, 0), **legs("r", -95, 95, 0)},
    "arms at sides": {**STAND, "l_shoulder_roll_joint": D(6), "r_shoulder_roll_joint": -D(6)},
    "elbows 130": {**STAND, "l_elbow_joint": -D(130), "r_elbow_joint": -D(130)},
    "reach forward": {**STAND, "l_shoulder_pitch_joint": -D(90), "r_shoulder_pitch_joint": -D(90)},
    "arm swing": {**STAND, "l_shoulder_pitch_joint": D(40), "r_shoulder_pitch_joint": -D(40)},
    **{f"arms out {a}": {**STAND, "l_shoulder_roll_joint": D(a), "r_shoulder_roll_joint": -D(a)}
       for a in (90, 130, 150)},
    "arms up": {**STAND, "l_shoulder_roll_joint": D(165), "r_shoulder_roll_joint": -D(165)},
    "hug": {**STAND, "l_shoulder_pitch_joint": -D(70), "r_shoulder_pitch_joint": -D(70),
            "l_shoulder_yaw_joint": D(60), "r_shoulder_yaw_joint": -D(60),
            "l_elbow_joint": -D(90), "r_elbow_joint": -D(90)},
    "waist twist 45": {**STAND, "waist_yaw_joint": D(45)},
    "look down": {**STAND, "neck_pitch_joint": D(18)},
}


def model(sp):
    xml = sp.OUT.read_text().replace('<geom contype="0" conaffinity="0" group="1" mass="0"/>',
                                     '<geom contype="2" conaffinity="2" group="1" mass="0"/>')
    return mujoco.MjModel.from_xml_string(xml.replace("<compiler ", f'<compiler meshdir="{HERE}" '))


def contacts(m, d, pose):
    mujoco.mj_resetData(m, d)
    for name, q in pose.items():
        d.qpos[m.joint(name).qposadr[0]] = q
    mujoco.mj_forward(m, d)
    out = {}
    for c in d.contact[:d.ncon]:
        (b1, g1), (b2, g2) = sorted(((m.body(m.geom_bodyid[g]).name, g) for g in (c.geom1, c.geom2)))
        if "world" in (b1, b2):
            continue
        out[(b1, b2, g1, g2)] = max(out.get((b1, b2, g1, g2), 0.0), -c.dist * 1000)
    return out


def fresh(nested, now):
    """Depth beyond standing per body pair (mm). Nesting is matched geom by geom, so a shell that sits inside a
    housing when standing (the hip ball) cannot hide a new contact between two other geoms of the same bodies."""
    out = {}
    for (b1, b2, g1, g2), v in now.items():
        out[(b1, b2)] = max(out.get((b1, b2), 0.0), v - nested.get((b1, b2, g1, g2), 0.0))
    return out


def run(sp, limit=2.0, verbose=True):
    m = model(sp)
    d = mujoco.MjData(m)
    nested = contacts(m, d, STAND)
    worst = {}
    for name, pose in POSES.items():
        new = {k: v for k, v in fresh(nested, contacts(m, d, pose)).items() if v > 0.5}
        worst[name] = new
    if verbose:
        print(f"{sp.OUT.stem}: {len({k[:2] for k in nested})} nested pairs when standing (housings inside shells)")
        for name, new in worst.items():
            deep = sorted(new.items(), key=lambda kv: -kv[1])
            flag = "OK " if not deep or deep[0][1] <= limit else "HIT"
            text = ", ".join(f"{a}/{b} {v:.0f} mm" for (a, b), v in deep[:3]) or "clear"
            print(f"  {flag} {name:16s} {text}")
    return worst


def envelope_model(sp, margin=0.02):
    """Only the actuator and frame envelopes collide (parent and child bodies included), with a margin so that
    near misses are reported with their gap."""
    xml = sp.OUT.read_text()
    xml = xml.replace('<geom contype="0" conaffinity="0" group="1" mass="0"/>',
                      '<geom contype="0" conaffinity="0" group="1" mass="0"/>')
    xml = xml.replace('<geom contype="0" conaffinity="0" group="4" mass="0"',
                      f'<geom contype="4" conaffinity="4" margin="{margin}" group="4" mass="0"')
    xml = xml.replace('<geom contype="1" conaffinity="0" condim="3"/>',
                      '<geom contype="0" conaffinity="0" condim="3"/>')
    xml = xml.replace('integrator="implicitfast"/>',
                      'integrator="implicitfast"><flag filterparent="disable"/></option>')
    return mujoco.MjModel.from_xml_string(xml)


def envelope_gaps(sp, steps=7):
    """Smallest gap (mm, negative = overlap) and the pose where it happens, between every pair of actuator/frame
    envelopes, over the hip workspace
    (yaw x roll x pitch grid of the left leg, right leg in swing) and the standing pose."""
    m = envelope_model(sp)
    d = mujoco.MjData(m)
    gaps = {}
    grid = [(y, r, p) for y in np.linspace(-25, 25, steps) for r in np.linspace(-12, 25, steps)
            for p in np.linspace(-100, 30, steps)]
    for yaw, roll, pitch in [(0, 0, 0)] + grid:
        pose = {**LEG_SWEEP_BASE, "l_hip_yaw_joint": D(yaw), "l_hip_roll_joint": D(roll), "l_hip_pitch_joint": D(pitch)}
        mujoco.mj_resetData(m, d)
        for name, q in pose.items():
            d.qpos[m.joint(name).qposadr[0]] = q
        mujoco.mj_forward(m, d)
        for c in d.contact[:d.ncon]:
            b1, b2 = sorted((m.body(m.geom_bodyid[c.geom1]).name, m.body(m.geom_bodyid[c.geom2]).name))
            if b1 == b2 or "world" in (b1, b2):
                continue
            key = (b1, b2)
            if c.dist * 1000 < gaps.get(key, (1e9,))[0]:
                gaps[key] = (c.dist * 1000, (yaw, roll, pitch))
    return gaps


def arm_envelope_gaps(sp, samples=2000, seed=2):
    """Smallest gap (mm) between actuator envelopes over random left-arm poses inside the limits (arm, torso and
    pelvis pairs only), with the pose where it happens."""
    m = envelope_model(sp)
    d = mujoco.MjData(m)
    rng = np.random.default_rng(seed)
    arm = [m.joint(f"l_{n}_joint").id for n in ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow")]
    gaps = {}
    for _ in range(samples):
        pose = {**ARM_REST_BASE, **{m.joint(j).name: rng.uniform(*m.jnt_range[j]) for j in arm}}
        mujoco.mj_resetData(m, d)
        for name, q in pose.items():
            d.qpos[m.joint(name).qposadr[0]] = q
        mujoco.mj_forward(m, d)
        for c in d.contact[:d.ncon]:
            b1, b2 = sorted((m.body(m.geom_bodyid[c.geom1]).name, m.body(m.geom_bodyid[c.geom2]).name))
            if b1 == b2 or "world" in (b1, b2) or not any(k in b1 + b2 for k in ("shoulder", "arm", "elbow")):
                continue
            if c.dist * 1000 < gaps.get((b1, b2), (1e9,))[0]:
                gaps[(b1, b2)] = (c.dist * 1000, tuple(round(math.degrees(pose[m.joint(j).name])) for j in arm))
    return gaps


def random_poses(sp, n, limit=2.0, seed=0):
    """Joint angles drawn uniformly inside every joint's limits; returns the share of poses with a shell contact
    deeper than limit and the body pairs that collide most often."""
    m = model(sp)
    d = mujoco.MjData(m)
    nested = contacts(m, d, STAND)
    rng = np.random.default_rng(seed)
    joints = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
    hits, pairs = 0, {}
    for _ in range(n):
        pose = {m.joint(j).name: rng.uniform(*m.jnt_range[j]) for j in joints}
        bad = [k for k, v in fresh(nested, contacts(m, d, pose)).items() if v > limit]
        hits += bool(bad)
        for k in bad:
            pairs[k] = pairs.get(k, 0) + 1
    return hits / n, sorted(pairs.items(), key=lambda kv: -kv[1])


# Leg joints are swept with the other leg in swing (hip -30 deg, knee 60 deg, abducted 8 deg) and the arms resting
# 12 deg out, which is how hip roll and yaw are used in walking; a straight other leg and hanging arms are checked by
# the poses above. The 8 deg swing abduction and the 12 deg arm rest are Rev.C operating conditions
# (docs/engineering/yuhou01_revc_phase1.md).
LEG_SWEEP_BASE = {**STAND, **legs("r", -30, 60, roll=8),
                  "l_shoulder_roll_joint": D(12), "r_shoulder_roll_joint": -D(12)}
ARM_REST_BASE = {**STAND, "l_shoulder_roll_joint": D(12), "r_shoulder_roll_joint": -D(12)}


def joint_sweep(sp, limit=2.0, steps=61):
    """Each joint alone across its full range, from the standing pose (leg joints: from LEG_SWEEP_BASE): the part of
    the range the shell leaves free (contiguous, around the starting angle), in degrees."""
    m = model(sp)
    d = mujoco.MjData(m)
    nested = contacts(m, d, STAND)
    out = {}
    for j in range(m.njnt):
        if m.jnt_type[j] != mujoco.mjtJoint.mjJNT_HINGE or m.joint(j).name.startswith("r_"):
            continue
        name = m.joint(j).name
        lo, hi = m.jnt_range[j]
        legs_joint = name.startswith("l_") and any(k in name for k in ("hip", "knee", "ankle"))
        base = LEG_SWEEP_BASE if legs_joint else ARM_REST_BASE
        q0 = min(max(base.get(name, 0.0), lo), hi)
        free, blocker = [q0, q0], []
        for end, step in ((1, (hi - q0) / steps), (0, (lo - q0) / steps)):
            for k in range(1, steps + 1):
                q = q0 + k * step
                bad = [kk for kk, v in fresh(nested, contacts(m, d, {**base, name: q})).items() if v > limit]
                if bad:
                    blocker += bad[:1]
                    break
                free[end] = q
        out[name] = (math.degrees(lo), math.degrees(hi), math.degrees(free[0]), math.degrees(free[1]), blocker)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", choices=sorted(SPECS), default="b")
    ap.add_argument("--limit", type=float, default=2.0, help="allowed penetration, mm")
    ap.add_argument("--sweep", action="store_true", help="also sweep each joint alone across its range")
    ap.add_argument("--envelopes", action="store_true", help="actuator envelope gaps over the hip workspace")
    ap.add_argument("--random", type=int, default=0, help="also test this many random poses inside the limits")
    a = ap.parse_args()
    worst = run(SPECS[a.rev], a.limit)
    if a.sweep:
        print("joint sweeps (limit, then shell-free range, deg):")
        for n, (lo, hi, flo, fhi, who) in joint_sweep(SPECS[a.rev], a.limit).items():
            mark = "" if (abs(flo - lo) < 4 and abs(fhi - hi) < 4) else "   <- blocked by " + ", ".join(
                "/".join(p) for p in who)
            print(f"  {n:24s} {lo:6.0f} {hi:6.0f}   {flo:6.0f} {fhi:6.0f}{mark}")
    if a.envelopes:
        gaps = envelope_gaps(SPECS[a.rev])
        print("actuator envelopes closer than 20 mm anywhere in the hip workspace (gap, mm):")
        for (x, y), (v, at) in sorted(gaps.items(), key=lambda kv: kv[1][0]):
            print(f"  {x}/{y}: {v:.0f} at hip yaw/roll/pitch {at[0]:.0f}/{at[1]:.0f}/{at[2]:.0f} deg")
    if a.envelopes and "c2" in a.rev:
        print("arm actuator envelopes closer than 20 mm over random arm poses (gap, mm; shoulder p/r/y, elbow deg):")
        for (x, y), (v, at) in sorted(arm_envelope_gaps(SPECS[a.rev]).items(), key=lambda kv: kv[1][0]):
            print(f"  {x}/{y}: {v:.0f} at {at}")
    if a.random:
        share, pairs = random_poses(SPECS[a.rev], a.random, a.limit)
        print(f"random poses: {100 * share:.0f} % of {a.random} collide; most often: "
              + ", ".join(f"{x}/{y} {100 * c / a.random:.0f} %" for (x, y), c in pairs[:6]))
    return 1 if any(v > a.limit for new in worst.values() for v in new.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
