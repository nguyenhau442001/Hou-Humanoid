"""MediaPipe Hands landmarks -> YuHou-01 (Rev.C2) hand joints (numpy only).

Phase 2 of the YuHou imitation pipeline. Each hand of yuhou01c2.xml has 15 finger joints but only 6 actuators: the
four finger knuckles (mcp) and the thumb's opposition and mcp. Linkages couple the rest (pip = mcp, dip = 0.8 pip,
thumb ip = 0.9 thumb mcp, read from the model's equality constraints), so the retarget gives the 6 actuated angles,
and couple() fills in the followers for a kinematic viewer.

Hand frame (yuhou01c2.xml, left hand, every finger joint at zero): x across the knuckles towards the index, palm
facing -y, fingers along -z. A finger flexes about x (curl < 0 on the left hand); the thumb is
Rz(opp) Ry(tilt) Rx(mcp), the 35 deg tilt read from the model. The robot's left hand is a human left hand; its
right hand is the mirror image, so every right-hand angle is the left-hand one negated.

Human -> robot, from the 21 landmarks (0 wrist, 1-4 thumb CMC/MCP/IP/tip, 5-8 index MCP/PIP/DIP/tip, ... 17-20
little), which may be in any frame (MediaPipe world landmarks, metres):
    hand frame  wrist -> middle of index/little MCP is -z, little MCP -> index MCP is x; a right hand is reflected
                into a left one, so one solver serves both hands
    fingers     curl = sum of the three flexions (abduction dropped: the robot has none); the knuckle is set so
                the coupled robot finger curls as far, and its fingertip points the same way
    thumb       opp and mcp exactly from the MCP -> IP bone (mcp <= 0, the flexing branch, first; the closest bone
                inside the limits if no exact one is), then the mcp is balanced with the IP flexion as a finger is
A hand that is not seen keeps its previous angles.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_hand_retarget.py
"""
import math

import numpy as np

import pose_retarget as pr
import yuhou_retarget as yr

N_HAND = 21
WRIST = 0
THUMB = (1, 2, 3, 4)
FINGERS = {"index": (5, 6, 7, 8), "middle": (9, 10, 11, 12), "ring": (13, 14, 15, 16), "little": (17, 18, 19, 20)}
LEADS = (*(f"{f}_mcp" for f in FINGERS), "thumb_opp", "thumb_mcp")
JOINTS = tuple(f"{s}_{n}_joint" for s in "lr" for n in LEADS)
EQ_JOINT = 2                                   # mujoco.mjtEq.mjEQ_JOINT
DOWN = np.array([0.0, 0.0, -1.0])


def load_params(model):
    """Coupling and thumb geometry from a mujoco.MjModel (left hand; the right hand mirrors it).
    follow: {follower: (lead, gain)}, with follower = gain * lead; gain: {lead: lead + its followers, per rad};
    thumb_tilt: rotation of the thumb's proximal body in the opposition frame (a turn about y)."""
    parent = {}
    for e in range(model.neq):
        if model.eq_type[e] != EQ_JOINT:
            continue
        a, b = (model.joint(int(i)).name for i in (model.eq_obj1id[e], model.eq_obj2id[e]))
        if a.startswith("l_") and b.startswith("l_"):
            parent[a[2:-6]] = (b[2:-6], float(model.eq_data[e][1]))
    follow = {}
    for f in parent:
        lead, g = f, 1.0
        while lead in parent:
            lead, r = parent[lead]
            g *= r
        follow[f] = (lead, g)
    gain = {n: 1.0 + sum(g for lead, g in follow.values() if lead == n) for n in LEADS}
    w, x, y, z = model.body("l_thumb_proximal").quat
    tilt = yr.Ry(2 * math.atan2(y, w))
    assert abs(x) < 1e-9 and abs(z) < 1e-9, "thumb tilt must be a turn about y"
    rng = {n: tuple(float(v) for v in model.jnt_range[model.joint(f"l_thumb_{n}_joint").id]) for n in ("opp", "mcp")}
    return {"follow": follow, "gain": gain, "thumb_tilt": tilt, "thumb_range": rng}


def hand_frame(lm, right):
    """Rows: the hand's x, y, z in the landmark frame (a right hand reflected into a left one), or None."""
    down = pr._unit((lm[5] + lm[17]) / 2 - lm[WRIST])
    if down is None:
        return None
    across = pr._unit(lm[5] - lm[17] - ((lm[5] - lm[17]) @ down) * down)
    if across is None:
        return None
    y = np.cross(-down, across)
    return np.stack([across, -y if right else y, -down])


def flex(a, b):
    """Turn about x from bone a to bone b (the Rx angle taking a to b, abduction dropped)."""
    return math.atan2(a[1] * b[2] - a[2] * b[1], a[1] * b[1] + a[2] * b[2])


def thumb_bone(o, m, tilt):
    """Unit proximal bone of the robot thumb at opposition o and mcp m (arrays broadcast)."""
    v = np.tensordot(tilt, np.stack([np.zeros_like(m), np.sin(m), -np.cos(m)]), 1)
    return np.stack([np.cos(o) * v[0] - np.sin(o) * v[1], np.sin(o) * v[0] + np.cos(o) * v[1], v[2]])


def thumb_angles(p, d, tilt, rng):
    """opp, mcp, ip of the thumb from its unit proximal p (MCP -> IP) and distal d (IP -> tip) in the hand frame.
    The bone has two exact (opp, mcp) solutions: the one inside the limits is taken, mcp <= 0 first. A human thumb
    the robot cannot match (often an open thumb spread wider than the robot's) gets the closest bone inside the
    limits with mcp <= 0, on a 1 deg grid: allowing the 10 deg hyperextension there would buy a degree of fit with
    ~20 deg of false opposition on a flat, open thumb."""
    (o_lo, o_hi), (m_lo, m_hi) = rng["opp"], rng["mcp"]
    c = float(np.clip(-p[2] / tilt[2, 2], -1.0, 1.0))
    for m in (-math.acos(c), math.acos(c)):
        v = thumb_bone(0.0, m, tilt)
        o = math.remainder(math.atan2(p[1], p[0]) - math.atan2(v[1], v[0]), 2 * math.pi)
        if o_lo <= o <= o_hi and m_lo <= m <= m_hi and thumb_bone(o, m, tilt) @ p > 1 - 1e-9:
            break
    else:
        step = math.radians(1)
        og, mg = np.meshgrid(np.arange(o_lo, o_hi + 1e-9, step), np.arange(m_lo, min(m_hi, 0.0) + 1e-9, step))
        k = np.argmax(np.tensordot(p, thumb_bone(og, mg, tilt), 1))
        o, m = float(og.flat[k]), float(mg.flat[k])
    dl = (yr.Rz(o) @ tilt @ yr.Rx(m)).T @ d
    return o, m, math.atan2(dl[1], -dl[2])


def hand_angles(lm, right, params):
    """{lead: rad} for one hand, left-hand signs, or None if its landmarks are degenerate."""
    F = hand_frame(lm, right)
    if F is None:
        return None
    out = {}
    for f, ids in FINGERS.items():
        bones = [pr._unit(F @ (lm[b] - lm[a])) for a, b in zip(ids, ids[1:])]
        if any(b is None for b in bones):
            return None
        curl = sum(flex(a, b) for a, b in zip([DOWN, *bones], bones))
        out[f"{f}_mcp"] = curl / params["gain"][f"{f}_mcp"]
    p, d = (pr._unit(F @ (lm[b] - lm[a])) for a, b in ((THUMB[1], THUMB[2]), (THUMB[2], THUMB[3])))
    if p is None or d is None:
        return None
    o, m, ip = thumb_angles(p, d, params["thumb_tilt"], params["thumb_range"])
    out["thumb_opp"] = o
    out["thumb_mcp"] = (m + ip) / params["gain"]["thumb_mcp"]
    return out


def raw_angles(hands, params, mirror=True, prev=None):
    """Lead joint angles for one frame. hands: {"Left" | "Right": 21 landmarks} for the hands seen, labelled with
    the person's own hand (label_hands gives them; MediaPipe's own labels assume a mirrored image).
    mirror=True: the person's right hand drives the robot's left hand, as with the arms."""
    out = dict(prev or {j: 0.0 for j in JOINTS})
    for label, lm in (hands or {}).items():
        right = label.lower().startswith("r")
        side = "l" if right == mirror else "r"
        ang = hand_angles(np.asarray(lm, dtype=float), right, params)
        if ang is not None:
            sign = 1.0 if side == "l" else -1.0
            out.update({f"{side}_{n}_joint": sign * v for n, v in ang.items()})
    return out


def label_hands(hand_xy, mp_labels, pose_wrists):
    """The person's own hand ("Left"/"Right") for each detected hand, or None to drop it.
    hand_xy: image (x, y) of each hand's wrist; pose_wrists: {"Left"/"Right": image (x, y)} of the Pose wrists seen.
    Two hands take the pairing with the shorter total distance; without Pose wrists the MediaPipe label is swapped:
    it assumes a mirrored (selfie) image, and the frame given to MediaPipe is the unflipped camera image. A label
    already taken drops the hand."""
    if pose_wrists:
        names = list(pose_wrists)
        d = [{n: float(np.hypot(*(np.subtract(xy, pose_wrists[n])))) for n in names} for xy in hand_xy]
        if len(d) == 2 and len(names) == 2:
            a, b = names
            return [a, b] if d[0][a] + d[1][b] <= d[0][b] + d[1][a] else [b, a]
        labels = [min(di, key=di.get) for di in d]
    else:
        labels = [{"Left": "Right", "Right": "Left"}[s] for s in mp_labels]
    out, seen = [], set()
    for s in labels:
        out.append(None if s in seen else s)
        seen.add(s)
    return out


def couple(q, params):
    """q with the linkage-driven followers (pip, dip, thumb ip) added, as the model's equality constraints set
    them: for a viewer that writes qpos directly."""
    out = dict(q)
    for s in "lr":
        for f, (lead, g) in params["follow"].items():
            out[f"{s}_{f}_joint"] = g * q[f"{s}_{lead}_joint"]
    return out


class HandRetargeter(yr.Retargeter):
    """Hands in, safe lead-joint targets out: retarget, clamp to the model's limits, One Euro filter, speed limit.
    update(hands, None, t) takes the {label: landmarks} of raw_angles."""

    joints = JOINTS

    def __init__(self, limits, params, mirror=True, min_cutoff=1.0, beta=0.3):
        self.params = params
        super().__init__(limits, mirror, 0.0, min_cutoff, beta)

    def _raw(self, hands, vis):
        return raw_angles(hands, self.params, self.mirror, self.raw)
