#!/usr/bin/env python3
"""YuHou-01 Rev.C Phase 2 hand on a test rig (the same hand as yuhou01c2.xml, palm fixed in the world).

1. Power grasp: a 50 mm cylinder lies across the palm; the four fingers close on it with gravity off,
   then gravity is turned on along the cylinder axis, so only friction from the grip holds it. The heaviest cylinder
   that slips less than 10 mm in 2 s, and the summed contact force, are reported.
2. Precision pinch: the smallest gap reachable between the thumb tip and the index tip (kinematics, coupled joints),
   and the index fingertip force the finger actuator gives there (virtual work through the coupled finger).

Friction 1.0 (rubber-like pads) is an assumption. Hand parts collide only with the object, not with each other.
Linkage-driven fingers are modelled as rigidly coupled joints, so the
adaptive (spring) closing of a real underactuated finger is not represented.

    python3 sim/mujoco/hand_rig.py
"""
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yuhou01c2_mjcf as P2  # noqa: E402

R_CYL, L_CYL = 0.025, 0.12


def rig_xml(mass, with_object=True):
    hand = P2.hand("l").replace(P2.jnt("wrist_yaw", "l", *P2.WRIST[1][1:]), "")
    act = []
    for n, *_, kind in P2.ARM[4:]:
        rated, peak, kp, kv = P2.ACT[kind]
        act.append(f'<position name="{n}" joint="l_{n}_joint" kp="{kp}" kv="{kv}" forcerange="-{rated} {rated}"/>')
    eq = "".join(f'<joint joint1="l_{f}_joint" joint2="l_{lead}_joint" polycoef="0 {r} 0 0 0" solref="0.002 1"/>'
                 for f, lead, r in P2.COUPLED)
    obj = f"""
    <body name="cyl" pos="0 {-(0.015 + R_CYL + 0.012):.3f} -0.07">
      <freejoint/>
      <geom name="cyl" type="cylinder" size="{R_CYL} {L_CYL / 2}" euler="0 90 0" mass="{mass}" friction="1.0 0.02 0.01"
            contype="2" conaffinity="1"/>
    </body>""" if with_object else ""
    return f"""<mujoco model="hand_rig">
  <compiler angle="degree" inertiafromgeom="true"/>
  <option timestep="0.001" gravity="0 0 0" cone="elliptic" impratio="10"/>
  <default><geom contype="1" conaffinity="2" condim="4" friction="1.0 0.02 0.01"/><joint damping="0.02"/></default>
  <worldbody>
    <body name="mount" pos="0 0 0">{hand}
    </body>{obj}
  </worldbody>
  <actuator>{''.join(act)}</actuator>
  <equality>{eq}</equality>
</mujoco>"""


def grasp(mass, close_s=1.5, hold_s=2.0):
    m = mujoco.MjModel.from_xml_string(rig_xml(mass))
    d = mujoco.MjData(m)
    # the four fingers close on the cylinder lying across the palm; the thumb stays open (on this cylinder it would
    # only press its end face), its role is tested by the pinch below
    targets = {n: math.radians(-90) for n in ("index_mcp", "middle_mcp", "ring_mcp", "little_mcp")}
    targets.update({"thumb_opp": 0.0, "thumb_mcp": 0.0})
    steps = int(close_s / m.opt.timestep)
    for k in range(steps):                                # ramp the targets: no impact on the object
        ramp = min(1.0, 2.0 * k / steps)
        for i in range(m.nu):
            d.ctrl[i] = ramp * targets[m.actuator(i).name]
        mujoco.mj_step(m, d)
    cyl = m.geom("cyl").id
    force = np.zeros(6)
    total = 0.0
    for k, c in enumerate(d.contact[:d.ncon]):
        if cyl in (c.geom1, c.geom2):
            mujoco.mj_contactForce(m, d, k, force)
            total += abs(force[0])
    x0 = d.body("cyl").xpos.copy()
    m.opt.gravity[:] = (-9.81, 0, 0)                      # along the cylinder axis: only friction holds it
    for _ in range(int(hold_s / m.opt.timestep)):
        mujoco.mj_step(m, d)
    slip = float(np.linalg.norm(d.body("cyl").xpos - x0))
    return total, slip


def pinch(steps=19):
    m = mujoco.MjModel.from_xml_string(rig_xml(0.1, with_object=False))
    d = mujoco.MjData(m)
    q = lambda n: m.joint(f"l_{n}_joint").qposadr[0]                    # noqa: E731
    best = (1.0, None)
    for opp in np.linspace(-90, 0, steps):
        for tm in np.linspace(-80, 10, steps):
            for im in np.linspace(-90, 10, steps):
                d.qpos[:] = 0
                d.qpos[q("thumb_opp")], d.qpos[q("thumb_mcp")] = math.radians(opp), math.radians(tm)
                d.qpos[q("thumb_ip")] = 0.9 * math.radians(tm)
                d.qpos[q("index_mcp")] = d.qpos[q("index_pip")] = math.radians(im)
                d.qpos[q("index_dip")] = 0.8 * math.radians(im)
                mujoco.mj_kinematics(m, d)
                gap = float(np.linalg.norm(d.site("l_thumb_tip").xpos - d.site("l_index_tip").xpos))
                if gap < best[0]:
                    best = (gap, (opp, tm, im))
    # fingertip force at the pinch pose: tau = F . dp/dq along the coupled finger (pip = mcp, dip = 0.8 pip)
    opp, tm, im = best[1]
    eps = 1e-5
    tips = []
    for dq in (-eps, eps):
        a = math.radians(im) + dq
        d.qpos[q("index_mcp")] = d.qpos[q("index_pip")] = a
        d.qpos[q("index_dip")] = 0.8 * a
        mujoco.mj_kinematics(m, d)
        tips.append(d.site("l_index_tip").xpos.copy())
    speed = np.linalg.norm(tips[1] - tips[0]) / (2 * eps)            # m per rad of the knuckle
    return best[0], best[1], P2.ACT["FINGER"][0] / speed


def fingertip_lever(knuckle_deg):
    """Metres of index fingertip travel per radian of the knuckle at a given knuckle angle (coupled joints):
    fingertip force = knuckle torque / this."""
    m = mujoco.MjModel.from_xml_string(rig_xml(0.1, with_object=False))
    d = mujoco.MjData(m)
    q = lambda n: m.joint(f"l_{n}_joint").qposadr[0]                    # noqa: E731
    tips = []
    for dq in (-1e-5, 1e-5):
        a = math.radians(knuckle_deg) + dq
        d.qpos[q("index_mcp")] = d.qpos[q("index_pip")] = a
        d.qpos[q("index_dip")] = 0.8 * a
        mujoco.mj_kinematics(m, d)
        tips.append(d.site("l_index_tip").xpos.copy())
    return np.linalg.norm(tips[1] - tips[0]) / 2e-5


def main():
    print("Power grasp of a 50 mm cylinder, gravity along its axis (friction 1.0):")
    held = 0.0
    for mass in (0.5, 1.0, 2.0, 3.0, 5.0, 8.0):
        total, slip = grasp(mass)
        ok = slip < 0.01
        held = mass if ok else held
        print(f"  {mass:4.2f} kg: summed contact force {total:5.1f} N, slip {1000 * slip:6.1f} mm "
              f"{'held' if ok else 'slips'}")
    print(f"  heaviest held: {held} kg")
    gap, pose, force = pinch()
    print(f"Precision pinch: smallest thumb-index tip gap {1000 * gap:.0f} mm at thumb opposition {pose[0]:.0f} deg, "
          f"thumb flexion {pose[1]:.0f} deg, index knuckle {pose[2]:.0f} deg; "
          f"index tip force at {P2.ACT['FINGER'][0]} Nm: {force:.1f} N")
    lever = fingertip_lever(-45.0)
    print(f"Fingertip force at the measurement pose (45 deg per joint): {P2.ACT['FINGER'][0] / lever:.1f} N at "
          f"{P2.ACT['FINGER'][0]} Nm; 10 N needs {10 * lever:.2f} Nm at the knuckle (before linkage losses)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
