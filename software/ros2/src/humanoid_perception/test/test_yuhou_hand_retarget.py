"""Checks of yuhou_hand_retarget.py.

1. Closed loop against the YuHou-01 CAD twin (yuhou01c2.xml): random knuckle angles with the coupled joints set as
   the model's equality constraints set them, landmarks read off MuJoCo's forward kinematics (random base and arm
   pose, so the hand is seen from anywhere), and the retarget must give the same angles back, on both hands.
2. Gesture clips from a separate human hand model (human bone lengths, uncoupled joints, splayed fingers, 3 mm
   noise): fist, open, point and OK must come out as those gestures on the robot.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_hand_retarget.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import yuhou_hand_retarget as hr  # noqa: E402
import yuhou_retarget as yr  # noqa: E402

MJCF = HERE.parents[4] / "software" / "ai" / "sim" / "mujoco" / "yuhou01c2.xml"
MODEL = mujoco.MjModel.from_xml_path(str(MJCF))
LIMITS = yr.load_limits(MODEL, hr.JOINTS)
PARAMS = hr.load_params(MODEL)
deg = math.radians


def random_leads(rng):
    """Lead angles inside the limits; the thumb mcp flexes (<= -5 deg), the branch the solver takes."""
    q = {}
    for j in hr.JOINTS:
        lo, hi, _ = LIMITS[j]
        q[j] = rng.uniform(lo, hi)
    for s, sign in (("l", 1.0), ("r", -1.0)):
        q[f"{s}_thumb_mcp_joint"] = sign * rng.uniform(deg(-75), deg(-5))
    return q


def robot_hands(q, rng):
    """{"l"/"r": 21 MediaPipe-like landmarks} of the robot's hands in pose q (followers coupled), seen with the
    base and arms in a random pose."""
    d = mujoco.MjData(MODEL)
    quat = rng.normal(size=4)
    d.qpos[:3] = rng.uniform(-1, 1, 3)
    d.qpos[3:7] = quat / np.linalg.norm(quat)
    arm = {f"{s}_{a}_joint": rng.uniform(-0.5, 0.5) for s in "lr" for a in ("shoulder_yaw", "wrist_pitch")}
    for j, v in {**arm, **hr.couple(q, PARAMS)}.items():
        d.qpos[MODEL.jnt_qposadr[MODEL.joint(j).id]] = v
    mujoco.mj_forward(MODEL, d)
    out = {}
    for s in "lr":
        def at(j):
            return d.xanchor[MODEL.joint(f"{s}_{j}_joint").id]

        def tip(f):
            return d.site_xpos[MODEL.site(f"{s}_{f}_tip").id]

        lm = np.zeros((hr.N_HAND, 3))
        lm[hr.WRIST] = at("wrist_pitch")
        lm[2], lm[3], lm[4] = at("thumb_mcp"), at("thumb_ip"), tip("thumb")
        lm[1] = (lm[hr.WRIST] + lm[2]) / 2                     # the robot has no CMC: unused by the retarget
        for f, ids in hr.FINGERS.items():
            lm[list(ids)] = at(f"{f}_mcp"), at(f"{f}_pip"), at(f"{f}_dip"), tip(f)
        out[s] = lm
    return out


def side_err(got, q, s):
    return max(abs(got[j] - q[j]) for j in hr.JOINTS if j.startswith(s))


def test_follow_matches_the_model():
    assert PARAMS["follow"]["index_dip"] == ("index_mcp", pytest.approx(0.8))
    assert PARAMS["follow"]["thumb_ip"] == ("thumb_mcp", pytest.approx(0.9))
    assert PARAMS["gain"]["index_mcp"] == pytest.approx(2.8)
    assert PARAMS["gain"]["thumb_opp"] == 1.0


def test_closed_loop_exact_both_hands():
    rng = np.random.default_rng(1)
    for _ in range(200):
        q = random_leads(rng)
        lm = robot_hands(q, rng)
        got = hr.raw_angles({"Left": lm["l"], "Right": lm["r"]}, PARAMS, mirror=False)
        assert side_err(got, q, "l") < 1e-6 and side_err(got, q, "r") < 1e-6


def test_mirror_sends_each_hand_across():
    rng = np.random.default_rng(2)
    for _ in range(50):
        q = random_leads(rng)
        got = hr.raw_angles({"Right": robot_hands(q, rng)["r"]}, PARAMS, mirror=True)
        assert max(abs(got[f"l_{n}_joint"] + q[f"r_{n}_joint"]) for n in hr.LEADS) < 1e-6
        assert all(got[f"r_{n}_joint"] == 0.0 for n in hr.LEADS)   # the unseen hand holds


# A separate human left hand (x towards the index, palm facing -y, fingers along -z), metres:
# knuckle position, splay in the palm plane (deg, + towards the index) and bone lengths.
HUMAN = {"index": ((0.022, 0, -0.085), 8, (0.040, 0.024, 0.020)),
         "middle": ((0.004, 0, -0.088), 0, (0.044, 0.028, 0.022)),
         "ring": ((-0.013, 0, -0.083), -6, (0.041, 0.026, 0.021)),
         "little": ((-0.028, 0, -0.075), -12, (0.032, 0.019, 0.018))}
THUMB_CMC, THUMB_SPREAD, THUMB_BONES = (0.018, -0.012, -0.025), 40, (0.045, 0.032, 0.028)
STRAIGHT, CURLED = (0, 0, 0), (85, 100, 70)
GESTURES = {   # finger flexions (mcp, pip, dip) in deg; thumb (opposition, mcp, ip) in deg
    "open": ({f: STRAIGHT for f in HUMAN}, (0, 0, 0)),
    "fist": ({f: CURLED for f in HUMAN}, (50, 50, 40)),
    "point": ({**{f: CURLED for f in HUMAN}, "index": STRAIGHT}, (50, 40, 30)),
    "ok": ({**{f: STRAIGHT for f in HUMAN}, "index": (45, 50, 30)}, (60, 30, 20)),
}


def human_hand(fingers, thumb, rng, right=False):
    """21 landmarks of the human hand, rotated and placed at random, with 3 mm noise."""
    lm = np.zeros((hr.N_HAND, 3))

    def chain(start, R, bones, flexes):
        p, pts = np.array(start, dtype=float), [np.array(start, dtype=float)]
        for length, a in zip(bones, flexes):
            R = R @ yr.Rx(-deg(a))
            p = p + R @ [0, 0, -length]
            pts.append(p)
        return pts

    for f, (knuckle, splay, bones) in HUMAN.items():
        lm[list(hr.FINGERS[f])] = chain(knuckle, yr.Ry(-deg(splay)), bones, fingers[f])
    opp, *thumb_flex = thumb
    lm[list(hr.THUMB)] = chain(THUMB_CMC, yr.Rz(-deg(opp)) @ yr.Ry(-deg(THUMB_SPREAD)), THUMB_BONES, [0, *thumb_flex])
    if right:
        lm[:, 1] *= -1
    quat = rng.normal(size=4)
    w, x, y, z = quat / np.linalg.norm(quat)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                  [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                  [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    return lm @ R.T + rng.uniform(-1, 1, 3) + rng.normal(scale=0.003, size=lm.shape)


def robot_gesture(name, rng, right=False):
    """The robot's left hand (clamped to its limits) for a human gesture, made by the person's left or right
    hand (mirror on for the right one, so both land on the robot's left hand)."""
    fingers, thumb = GESTURES[name]
    raw = hr.raw_angles({"Right" if right else "Left": human_hand(fingers, thumb, rng, right)}, PARAMS, mirror=right)
    return {n: min(max(raw[f"l_{n}_joint"], LIMITS[f"l_{n}_joint"][0]), LIMITS[f"l_{n}_joint"][1])
            for n in hr.LEADS}


@pytest.mark.parametrize("right", [False, True])
def test_gestures(right):
    """Fingers must hold in every noisy view. The thumb only on the median of 20: its bones are ~3 cm, so 3 mm
    noise tilts them ~7 deg, and opposition and mcp flexion both swing the thumb towards the palm, so one view
    scatters its opposition by 15-20 deg (the One Euro filter averages over frames)."""
    rng = np.random.default_rng(3)
    open_, closed = deg(-15), deg(-70)               # a knuckle above -15 deg is open, below -70 deg closed
    views = [{name: robot_gesture(name, rng, right) for name in GESTURES} for _ in range(20)]
    for g in views:
        assert all(g["open"][f"{f}_mcp"] > open_ for f in HUMAN)
        assert all(g["fist"][f"{f}_mcp"] < closed for f in HUMAN)
        assert g["point"]["index_mcp"] > open_
        assert all(g["point"][f"{f}_mcp"] < closed for f in ("middle", "ring", "little"))
        assert closed < g["ok"]["index_mcp"] < deg(-25)
        assert all(g["ok"][f"{f}_mcp"] > open_ for f in ("middle", "ring", "little"))

    def thumb(name, n):
        return np.median([g[name][f"thumb_{n}"] for g in views])

    assert thumb("open", "opp") > deg(-10) and thumb("open", "mcp") > deg(-15)
    for name in ("fist", "point", "ok"):
        assert thumb(name, "opp") < deg(-30) and thumb(name, "mcp") < deg(-20)


def test_thumb_tip_curl_moves_the_thumb_knuckle():
    """The robot's thumb ip only follows its mcp, so a human curling just the tip joint must still flex the mcp:
    by ip / (1 + 0.9), so the coupled robot thumb curls as far in total."""
    def mcp(ip):
        rng = np.random.default_rng(7)
        fingers = {f: STRAIGHT for f in HUMAN}
        return np.median([hr.raw_angles({"Left": human_hand(fingers, (50, 20, ip), rng)}, PARAMS, mirror=False)
                          ["l_thumb_mcp_joint"] for _ in range(20)])

    assert mcp(60) - mcp(0) == pytest.approx(-deg(60) / PARAMS["gain"]["thumb_mcp"], abs=deg(5))


def test_retargeter_limits_speed_and_hold():
    rng = np.random.default_rng(5)
    rt = hr.HandRetargeter(LIMITS, PARAMS, mirror=False)
    prev, t = None, 0.0
    for k in range(100):
        lm = robot_hands(random_leads(rng), rng)
        hands = {} if k % 10 == 9 else {"Left": lm["l"], "Right": lm["r"]}   # sometimes no hand is seen
        q = rt.update(hands, None, t)
        for j, v in q.items():
            lo, hi, speed = LIMITS[j]
            assert lo - 1e-9 <= v <= hi + 1e-9
            if prev is not None:
                assert abs(v - prev[j]) <= speed * (1 / 30) + 1e-9
        prev, t = q, t + 1 / 30


def test_couple_satisfies_the_equality_constraints():
    rng = np.random.default_rng(6)
    d = mujoco.MjData(MODEL)
    for j, v in hr.couple(random_leads(rng), PARAMS).items():
        d.qpos[MODEL.jnt_qposadr[MODEL.joint(j).id]] = v
    mujoco.mj_forward(MODEL, d)
    hand = [e for e in range(MODEL.neq) if MODEL.eq_type[e] == hr.EQ_JOINT]
    assert len(hand) == 18
    assert max(abs(d.efc_pos[i]) for i in range(d.nefc) if d.efc_type[i] == mujoco.mjtConstraint.mjCNSTR_EQUALITY
               and d.efc_id[i] in hand) < 1e-9


def test_label_hands():
    L, R = (0.3, 0.5), (0.7, 0.5)                    # image xy of the Pose wrists
    assert hr.label_hands([(0.68, 0.52), (0.31, 0.49)], ["Left", "Left"], {"Left": L, "Right": R}) == \
        ["Right", "Left"]                            # by position, whatever MediaPipe's labels say
    assert hr.label_hands([(0.32, 0.5)], ["Right"], {"Right": R}) == ["Right"]   # the only wrist seen
    assert hr.label_hands([(0.3, 0.5), (0.7, 0.5)], ["Left", "Right"], {}) == ["Right", "Left"]  # swapped
    assert hr.label_hands([(0.3, 0.5), (0.7, 0.5)], ["Left", "Left"], {}) == ["Right", None]     # one per side
