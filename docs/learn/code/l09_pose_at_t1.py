#!/usr/bin/env python3
"""Lesson 09: every leg joint at one instant, by geometry. t = T1: the right foot stands, the left foot is in the
middle of its swing. Pelvis and feet come from the planners; each leg then splits into a front view (roll) and a side
view (pitch), because YuHou's hip axes (yaw, roll, pitch) meet at one point and so do the ankle axes.

    python3 docs/learn/code/l09_pose_at_t1.py            # print the joints, check them on the MuJoCo twin
    python3 docs/learn/code/l09_pose_at_t1.py --render   # also save front and side pictures to docs/learn/img/
"""
import sys
from math import atan2, degrees, hypot
from pathlib import Path

import mujoco
import numpy as np

from common import LOCO
from l05_leg_ik import leg_ik

HIP_Y = 0.10                 # hip joint centre, either side of the pelvis origin, m (YuHou-01)
ANKLE_Z = 0.075              # ankle joint centre above the sole, m

# --- t = T1, from the planners (step length 0.15 m at vx = 0.3 m/s, T = 0.5 s) -------------------------------------
PELVIS = np.array([0.0, -0.06, 0.875])      # over the right foot in x; swayed 6 cm towards it in y (CoM planner)
R_ANKLE = np.array([0.0, -0.10, ANKLE_Z])   # right foot flat on the floor (stance)
L_ANKLE = np.array([0.0, +0.10, ANKLE_Z + 0.05])  # left foot mid-swing: passing the right one, lifted 5 cm


def leg_joints(hip, ankle):
    """Hip -> ankle vector to the six leg joints (hip yaw stays 0 when walking straight)."""
    dx, dy, dz = ankle - hip
    dz = -dz                                             # depth below the hip, positive
    roll = atan2(dy, dz)                                 # front view: tilt of the leg plane (roll about x)
    in_plane = hypot(dy, dz)                             # the leg's length as seen in its own tilted plane
    pitch, knee, ankle_pitch = leg_ik(dx, in_plane, show=False)   # side view: lesson 05, unchanged
    return {"hip_yaw": 0.0, "hip_roll": roll, "hip_pitch": pitch, "knee": knee,
            "ankle_pitch": ankle_pitch, "ankle_roll": -roll}    # the ankle undoes the roll: sole stays flat


def main():
    hips = {s: PELVIS + np.array([0.0, sign * HIP_Y, 0.0]) for s, sign in (("l", 1), ("r", -1))}
    ankles = {"l": L_ANKLE, "r": R_ANKLE}
    joints = {s: leg_joints(hips[s], ankles[s]) for s in "lr"}

    print("t = T1: right foot stands, left foot mid-swing\n")
    for s, name in (("r", "RIGHT (stance)"), ("l", "LEFT (swing)")):
        d = ankles[s] - hips[s]
        print(f"{name}: hip {hips[s].round(3)} -> ankle {ankles[s].round(3)}   dx={d[0]:+.3f} dy={d[1]:+.3f} "
              f"dz={d[2]:+.3f}")
        for j, q in joints[s].items():
            print(f"    {j:12s} {q:+.4f} rad  {degrees(q):+6.1f} deg")

    # Check: put the angles and the pelvis on the twin; where do its ankles land, and are the soles flat?
    m = mujoco.MjModel.from_xml_path(str(LOCO))
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, m.key("home").id)
    d.qpos[:3], d.qpos[3:7] = PELVIS, [1, 0, 0, 0]
    for s in "lr":
        for j, q in joints[s].items():
            d.joint(f"{s}_{j}_joint").qpos = q
    mujoco.mj_kinematics(m, d)
    print("\nMuJoCo check (twin ankle vs wanted, sole tilt):")
    for s in "lr":
        got = d.xanchor[m.joint(f"{s}_ankle_pitch_joint").id]
        tilt = degrees(np.arccos(min(1.0, d.body(f"{s}_foot_link").xmat[8])))
        print(f"    {s}: error {np.linalg.norm(got - ankles[s]) * 1000:.2f} mm, sole tilt {tilt:.2f} deg")

    if "--render" in sys.argv:
        render(m, d)


def render(m, d):
    import imageio.v3 as iio
    out = Path(__file__).resolve().parents[1] / "img"
    m.vis.headlight.ambient[:], m.vis.headlight.diffuse[:] = [0.45] * 3, [0.6] * 3
    r = mujoco.Renderer(m, 480, 560)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0.0, 0.0, 0.72]
    cam.distance, cam.elevation = 3.4, -6.0
    for view, azimuth in (("front", 180.0), ("side", 125.0)):      # front, and a 3/4 view to see both knees
        cam.azimuth = azimuth
        r.update_scene(d, cam)
        iio.imwrite(out / f"l09_t1_{view}.png", r.render())
        print(f"saved img/l09_t1_{view}.png")


if __name__ == "__main__":
    main()
