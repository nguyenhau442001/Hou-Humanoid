"""Wrist-position IK (yuhou_arm_ik.py) against the YuHou-01 twin: exact landmarks leave the angle retarget as it
was, and an elbow misread the way MediaPipe misreads it close to the camera (upper arm far too short) no longer
moves the robot's wrists, so palms pressed together bring the robot's hands together too.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_arm_ik.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import pose_retarget as pr  # noqa: E402
import test_yuhou_retarget as base  # noqa: E402
import yuhou_arm_ik as ik  # noqa: E402
import yuhou_retarget as yr  # noqa: E402

MODEL, LIMITS = base.MODEL, base.LIMITS
SOLVER = ik.WristIK(MODEL)


def refine(lm):
    q = yr.raw_angles(lm, None, mirror=False, limits=LIMITS)
    local = ik.wrist_targets(lm, np.ones(len(lm)), False, 0.5, SOLVER.width)
    return q, SOLVER.solve(q, local)


def wrists(q):
    d = mujoco.MjData(MODEL)
    for j, v in q.items():
        d.qpos[MODEL.jnt_qposadr[MODEL.joint(j).id]] = v
    mujoco.mj_kinematics(MODEL, d)
    return {s: d.xpos[MODEL.body(f"{s}_wrist_link").id].copy() for s in "lr"}


def short_upper_arms(lm, keep=0.45):
    """The elbow pulled towards the shoulder, as MediaPipe reads it close to the camera; the wrist stays put."""
    lm = lm.copy()
    for sh, el, *_ in yr.ARM_LANDMARKS.values():
        lm[el] = lm[sh] + keep * (lm[el] - lm[sh])
    return lm


def test_exact_landmarks_change_nothing():
    rng = np.random.default_rng(11)
    for _ in range(50):
        q = base.random_pose(rng)
        raw, got = refine(base.landmarks(q, rng))
        assert max(abs(got[j] - raw[j]) for j in raw) < 1e-3


def test_misread_elbow_still_puts_the_wrist_in_place():
    rng = np.random.default_rng(12)
    before, after = [], []
    for _ in range(100):
        q = base.random_pose(rng)
        truth = wrists(q)
        raw, got = refine(short_upper_arms(base.landmarks(q, rng)))
        w_raw, w_ik = wrists(raw), wrists(got)
        before += [np.linalg.norm(w_raw[s] - truth[s]) for s in "lr"]
        after += [np.linalg.norm(w_ik[s] - truth[s]) for s in "lr"]
    assert np.median(before) > 0.05                      # the angle copy alone lands the wrist far off
    assert np.median(after) < 0.005 and np.percentile(after, 90) < 0.03


def test_palms_together_bring_the_hands_together():
    """Hands pressed together in front of the chest, elbows misread: the robot's wrist gap over its shoulder width
    matches the person's."""
    deg = math.radians
    q = {j: 0.0 for j in yr.JOINTS}
    for s, sign in (("l", 1), ("r", -1)):
        q.update({f"{s}_shoulder_pitch_joint": deg(-35), f"{s}_shoulder_roll_joint": sign * deg(10),
                  f"{s}_shoulder_yaw_joint": -sign * deg(45), f"{s}_elbow_joint": deg(-110)})
    lm = base.landmarks(q, np.random.default_rng(13))
    width = np.linalg.norm(lm[pr.L_SHOULDER] - lm[pr.R_SHOULDER])
    person = np.linalg.norm(lm[pr.L_WRIST] - lm[pr.R_WRIST]) / width
    raw, got = refine(short_upper_arms(lm))

    def gap(qq):
        w = wrists(qq)
        return np.linalg.norm(w["l"] - w["r"]) / SOLVER.width

    assert person < 0.6
    assert abs(gap(got) - person) < 0.05
    assert abs(gap(raw) - person) > 3 * abs(gap(got) - person)       # the angle copy alone is far worse


def test_ik_retargeter_stays_inside_limits_and_speed():
    rng = np.random.default_rng(14)
    rt = ik.IKRetargeter(MODEL, LIMITS, mirror=False)
    prev, t = None, 0.0
    for _ in range(60):
        q = rt.update(short_upper_arms(base.landmarks(base.random_pose(rng), rng)), None, t)
        for j, v in q.items():
            lo, hi, speed = LIMITS[j]
            assert lo - 1e-9 <= v <= hi + 1e-9
            if prev is not None:
                assert abs(v - prev[j]) <= speed * (1 / 30) + 1e-9
        prev, t = q, t + 1 / 30
