"""Closed-loop checks of yuhou_retarget.py against the YuHou-01 CAD twin (yuhou01c2.xml): a random pose is set in
MuJoCo, MediaPipe-like landmarks are read off its forward kinematics (with the robot's base in a random orientation,
so the camera pose never matters), and the retarget must give the same joint angles back.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_retarget.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import pose_retarget as pr  # noqa: E402
import yuhou_retarget as yr  # noqa: E402

MJCF = HERE.parents[4] / "software" / "ai" / "sim" / "mujoco" / "yuhou01c2.xml"
MODEL = mujoco.MjModel.from_xml_path(str(MJCF))
LIMITS = yr.load_limits(MODEL)
SWAP = {pr.L_SHOULDER: pr.R_SHOULDER, pr.L_ELBOW: pr.R_ELBOW, pr.L_WRIST: pr.R_WRIST, yr.L_INDEX: yr.R_INDEX,
        yr.L_PINKY: yr.R_PINKY, pr.L_HIP: pr.R_HIP, pr.L_EAR: pr.R_EAR}
SWAP.update({v: k for k, v in SWAP.items()})


def random_pose(rng):
    """Joint angles inside the limits, away from the singular poses the retarget cannot resolve: an arm straight
    out sideways (pitch undefined), a straight elbow (bend plane undefined) and roll past 90 deg (the same arm
    direction has a second pitch/roll pair)."""
    deg = math.radians
    q = {}
    for j in yr.JOINTS:
        lo, hi, _ = LIMITS[j]
        q[j] = rng.uniform(lo + 0.1 * (hi - lo), hi - 0.1 * (hi - lo))
    for s in "lr":
        q[f"{s}_shoulder_roll_joint"] = float(np.clip(q[f"{s}_shoulder_roll_joint"], -deg(70), deg(70)))
        q[f"{s}_elbow_joint"] = min(q[f"{s}_elbow_joint"], -deg(20))
    return q


def landmarks(q, rng):
    """33 MediaPipe-like landmarks of the robot in pose q, base in a random orientation and place."""
    d = mujoco.MjData(MODEL)
    quat = rng.normal(size=4)
    d.qpos[:3] = rng.uniform(-1, 1, 3)
    d.qpos[3:7] = quat / np.linalg.norm(quat)
    for j, v in q.items():
        d.qpos[MODEL.jnt_qposadr[MODEL.joint(j).id]] = v
    mujoco.mj_forward(MODEL, d)

    def anchor(j):
        return d.xanchor[MODEL.joint(j).id].copy()

    def site(s):
        return d.site_xpos[MODEL.site(s).id].copy()

    lm = np.zeros((pr.N_LANDMARKS, 3))
    for s, (sh, el, wr, ix, pk) in yr.ARM_LANDMARKS.items():
        lm[sh], lm[el], lm[wr] = anchor(f"{s}_shoulder_pitch_joint"), anchor(f"{s}_elbow_joint"), \
            anchor(f"{s}_wrist_pitch_joint")
        lm[ix], lm[pk] = site(f"{s}_index_tip"), site(f"{s}_little_tip")
    lm[pr.L_HIP], lm[pr.R_HIP] = anchor("l_hip_yaw_joint"), anchor("r_hip_yaw_joint")
    head = MODEL.body("head_link").id
    p, Rh = d.xpos[head], d.xmat[head].reshape(3, 3)
    lm[pr.NOSE] = p + Rh @ [0.12, 0.0, 0.12]
    lm[pr.L_EAR], lm[pr.R_EAR] = p + Rh @ [0.0, 0.09, 0.12], p + Rh @ [0.0, -0.09, 0.12]
    return lm


def mirrored(lm):
    """The same person seen in a mirror: reflected through a plane, left and right landmarks swapped."""
    out = lm * np.array([1.0, -1.0, 1.0])
    return np.array([out[SWAP.get(i, i)] for i in range(len(out))])


def err(a, b):
    return max(abs(math.remainder(a[j] - b[j], 2 * math.pi)) for j in yr.JOINTS)


def test_closed_loop_exact():
    rng = np.random.default_rng(1)
    for _ in range(200):
        q = random_pose(rng)
        got = yr.raw_angles(landmarks(q, rng), None, mirror=False, limits=LIMITS)
        assert err(got, q) < 1e-6


def test_mirror_returns_the_original_pose():
    rng = np.random.default_rng(2)
    for _ in range(50):
        q = random_pose(rng)
        got = yr.raw_angles(mirrored(landmarks(q, rng)), None, mirror=True, limits=LIMITS)
        assert err(got, q) < 1e-6


def test_noise_is_tolerated():
    """1 cm landmark noise (MediaPipe world landmarks are about this good) keeps every joint near the truth."""
    rng = np.random.default_rng(3)
    errs = []
    for _ in range(200):
        q = random_pose(rng)
        lm = landmarks(q, rng) + rng.normal(scale=0.01, size=(pr.N_LANDMARKS, 3))
        got = yr.raw_angles(lm, None, mirror=False, limits=LIMITS)
        errs.append(err(got, q))
    assert np.median(errs) < math.radians(15)


def test_straight_elbow_keeps_twist_and_hidden_joints_hold():
    q = {j: 0.0 for j in yr.JOINTS}
    lm = landmarks(q, np.random.default_rng(4))
    prev = dict(q, l_shoulder_yaw_joint=0.4)
    vis = np.ones(pr.N_LANDMARKS)
    vis[pr.R_WRIST] = 0.0                      # the right arm is out of view
    prev["r_elbow_joint"] = -1.0
    got = yr.raw_angles(lm, vis, mirror=False, prev=prev, limits=LIMITS)
    assert got["l_shoulder_yaw_joint"] == 0.4
    assert got["r_elbow_joint"] == -1.0
    assert all(math.isfinite(v) for v in got.values())


def test_retargeter_stays_inside_limits_and_speed():
    rng = np.random.default_rng(5)
    rt = yr.Retargeter(LIMITS, mirror=False)
    prev, t = None, 0.0
    for _ in range(100):
        lm = landmarks(random_pose(rng), rng)  # a new random pose every frame: worst case for the limiter
        q = rt.update(lm, None, t)
        for j, v in q.items():
            lo, hi, speed = LIMITS[j]
            assert lo - 1e-9 <= v <= hi + 1e-9
            if prev is not None:
                assert abs(v - prev[j]) <= speed * (1 / 30) + 1e-9
        prev, t = q, t + 1 / 30
