#!/usr/bin/env python3
"""Lesson 05: inverse kinematics of a 2-link leg in the sagittal plane, every step printed, then checked twice:
by forward kinematics on paper and by MuJoCo on the real YuHou-01 twin.

    python3 docs/learn/code/l05_leg_ik.py              # the worked example: foot 0.822 m straight below the hip
    python3 docs/learn/code/l05_leg_ik.py 0.10 0.80    # foot 10 cm forward, 0.80 m below the hip
"""
import sys
from math import acos, atan2, cos, degrees, hypot, pi, sin

import mujoco

from common import LOCO

L1, L2 = 0.426, 0.421                                      # YuHou-01 thigh and shank, m (hip-knee, knee-ankle)


def leg_ik(x, z, show=True):
    """Foot (ankle joint) at x forward, z below the hip -> hip_pitch, knee, ankle_pitch in rad (YuHou signs:
    hip flexion forward is negative, knee bend is positive). The ankle keeps the sole flat."""
    d = hypot(x, z)                                        # 1. hip-to-ankle distance
    if d > L1 + L2:
        raise ValueError(f"out of reach: d = {d:.3f} m > L1 + L2 = {L1 + L2:.3f} m")
    inner = acos((L1**2 + L2**2 - d**2) / (2 * L1 * L2))  # 2. law of cosines, angle inside the knee
    knee = pi - inner                                      # knee bend = 180 deg - inner angle
    phi = atan2(x, z)                                      # 3. direction hip -> ankle
    alpha = acos((L1**2 + d**2 - L2**2) / (2 * L1 * d))   # law of cosines again, angle at the hip
    hip = -(phi + alpha)
    ankle = -(hip + knee)                                  # 4. flat sole: the three pitch angles sum to zero
    if show:
        print(f"1. d     = sqrt({x}^2 + {z}^2)                 = {d:.4f} m")
        print(f"2. inner = acos((L1^2 + L2^2 - d^2)/(2 L1 L2)) = {inner:.4f} rad ({degrees(inner):.1f} deg)")
        print(f"   knee  = pi - inner                          = {knee:.4f} rad ({degrees(knee):.1f} deg)")
        print(f"3. phi   = atan2(x, z) = {phi:.4f}   alpha = {alpha:.4f} rad ({degrees(alpha):.1f} deg)")
        print(f"   hip   = -(phi + alpha)                      = {hip:.4f} rad ({degrees(hip):.1f} deg)")
        print(f"4. ankle = -(hip + knee)                       = {ankle:.4f} rad ({degrees(ankle):.1f} deg)")
    return hip, knee, ankle


def leg_fk(hip, knee):
    """Forward kinematics, the check: add the two links up."""
    t1, t2 = -hip, -hip - knee                             # thigh and shank angles from the vertical
    return L1 * sin(t1) + L2 * sin(t2), L1 * cos(t1) + L2 * cos(t2)


def mujoco_check(hip, knee, ankle):
    """Put the angles on the real twin and measure where its ankle lands relative to its hip."""
    m = mujoco.MjModel.from_xml_path(str(LOCO))
    d = mujoco.MjData(m)
    for joint, q in (("hip_pitch", hip), ("knee", knee), ("ankle_pitch", ankle)):
        d.joint(f"l_{joint}_joint").qpos = q
    mujoco.mj_kinematics(m, d)
    v = d.xanchor[m.joint("l_ankle_pitch_joint").id] - d.xanchor[m.joint("l_hip_pitch_joint").id]
    return v[0], -v[2], degrees(acos(min(1.0, d.body("l_foot_link").xmat[8])))


if __name__ == "__main__":
    x, z = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (0.0, 0.822)
    hip, knee, ankle = leg_ik(x, z)
    fx, fz = leg_fk(hip, knee)
    print(f"FK check     : x = {fx:.4f}  z = {fz:.4f}   (wanted {x}, {z})")
    mx, mz, tilt = mujoco_check(hip, knee, ankle)
    print(f"MuJoCo check : x = {mx:.4f}  z = {mz:.4f}   foot tilt {tilt:.2f} deg")
