"""MediaPipe Pose world landmarks -> YuHou-01 (Rev.C2) arm, wrist, neck and waist joint angles (numpy only).

Phase 1 of the YuHou imitation pipeline: 6-DoF arms (shoulder pitch/roll/yaw, elbow, wrist pitch/yaw), waist yaw
and neck yaw/pitch, 15 joints. Fingers (MediaPipe Hands) and legs come later. Joint limits come from the MuJoCo
model (yuhou01c2.xml), so the retarget follows the CAD twin without copied numbers.

Robot conventions (yuhou01c2.xml, x forward, y left, z up), every joint frame aligned with the torso at zero,
arm hanging down, palm facing the body, fingers along -z:
    shoulder   upper arm  = Ry(pitch) Rx(roll) Rz(yaw)            (pitch < 0 raises the arm forward)
    elbow      forearm    = upper Ry(elbow)                       (elbow <= 0 bends it forward)
    wrist      hand       = forearm Rx(wrist_pitch) Ry(wrist_yaw) (palm faces the body, so Rx flexes the wrist)
    neck       head       = torso Rz(neck_yaw) Ry(neck_pitch)     (neck_pitch > 0 tilts the face down)
    waist      torso      = pelvis Rz(waist_yaw)
Each vector is solved exactly down the chain, so the shoulder yaw recovers the plane the elbow bends in (the YuHou-00
retarget, pose_retarget.py, had no upper-arm twist and lost it). Where a bend is almost straight its plane is
undefined and the joint keeps its previous value.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_retarget.py
"""
import math

import numpy as np

import pose_retarget as pr

L_PINKY, R_PINKY, L_INDEX, R_INDEX = 17, 18, 19, 20
# landmarks of one arm, person's own side: shoulder, elbow, wrist, index knuckle, pinky knuckle
ARM_LANDMARKS = {"l": (pr.L_SHOULDER, pr.L_ELBOW, pr.L_WRIST, L_INDEX, L_PINKY),
                 "r": (pr.R_SHOULDER, pr.R_ELBOW, pr.R_WRIST, R_INDEX, R_PINKY)}
ARM = ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow", "wrist_pitch", "wrist_yaw")
HEAD_WAIST = ("waist_yaw_joint", "neck_yaw_joint", "neck_pitch_joint")
JOINTS = tuple(f"{s}_{a}_joint" for s in "lr" for a in ARM) + HEAD_WAIST
BEND_MIN_SIN = 0.15   # sin of a bend below which its plane is undefined: keep the previous twist


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def load_limits(model, joints=JOINTS, speed=3.0):
    """{joint: (lower, upper, max speed rad/s)} from a mujoco.MjModel (ranges in rad). The MJCF holds no joint
    speeds, so every joint gets `speed`."""
    out = {}
    for j in joints:
        jid = model.joint(j).id
        lo, hi = (float(v) for v in model.jnt_range[jid])
        out[j] = (lo, hi, speed)
    return out


def arm_angles(u, f, h, pitch_hi, prev):
    """The six arm angles from unit upper-arm u, forearm f and hand h (wrist -> knuckles) vectors in the torso
    frame. prev: the previous (pitch, roll, yaw, elbow, wrist_pitch, wrist_yaw); h may be None (wrist keeps prev)."""
    pitch, roll, elbow = pr.arm_angles(u, f, pitch_hi, prev[0])
    shoulder = Ry(pitch) @ Rx(roll)
    fl = shoulder.T @ f                       # forearm seen from the upper arm, before its twist
    yaw = math.atan2(fl[1], fl[0]) if math.hypot(fl[0], fl[1]) > BEND_MIN_SIN else prev[2]
    wp, wy = prev[4], prev[5]
    if h is not None:
        hf = (shoulder @ Rz(yaw) @ Ry(elbow)).T @ h
        wy = math.asin(float(np.clip(-hf[0], -1.0, 1.0)))
        wp = math.atan2(hf[1], -hf[2])
    return pitch, roll, yaw, elbow, wp, wy


def raw_angles(lm, vis, mirror=True, min_vis=0.5, prev=None, limits=None):
    """Joint angles for one frame, before limits and filtering; joints whose landmarks are hidden keep prev.
    mirror=True: the robot faces the person and moves like their mirror image (person's right drives robot left)."""
    lm = np.asarray(lm, dtype=float)
    vis = np.ones(len(lm)) if vis is None else np.asarray(vis, dtype=float)
    prev = dict(prev or {j: 0.0 for j in JOINTS})
    out = dict(prev)
    R = pr.torso_frame(lm, vis, min_vis)
    if R is None:
        return out
    flip = np.array([1.0, -1.0, 1.0]) if mirror else np.ones(3)

    def local(v):
        return pr._unit(flip * (R.T @ v))

    for side in "lr":
        person = ("r" if side == "l" else "l") if mirror else side
        sh, el, wr, ix, pk = ARM_LANDMARKS[person]
        if min(vis[sh], vis[el], vis[wr]) < min_vis:
            continue
        u, f = local(lm[el] - lm[sh]), local(lm[wr] - lm[el])
        if u is None or f is None:
            continue
        h = local((lm[ix] + lm[pk]) / 2 - lm[wr]) if min(vis[ix], vis[pk]) >= min_vis else None
        names = [f"{side}_{a}_joint" for a in ARM]
        p_hi = limits[names[0]][1] if limits else math.pi / 3
        out.update(zip(names, arm_angles(u, f, h, p_hi, [prev[n] for n in names])))

    if min(vis[pr.L_HIP], vis[pr.R_HIP]) >= min_vis:
        a, b = (pr.R_HIP, pr.L_HIP) if mirror else (pr.L_HIP, pr.R_HIP)
        hip = local(lm[a] - lm[b])           # the pelvis's left axis seen from the torso
        if hip is not None:
            out["waist_yaw_joint"] = math.atan2(hip[0], hip[1])

    if min(vis[pr.NOSE], vis[pr.L_EAR], vis[pr.R_EAR]) >= min_vis:
        fwd = local(lm[pr.NOSE] - (lm[pr.L_EAR] + lm[pr.R_EAR]) / 2)
        if fwd is not None:
            out["neck_yaw_joint"] = math.atan2(fwd[1], fwd[0])
            out["neck_pitch_joint"] = math.atan2(-fwd[2], math.hypot(fwd[0], fwd[1]))
    return out


class Retargeter:
    """Landmarks in, safe joint targets out: retarget, clamp to the model's limits, One Euro filter, then limit
    each joint's speed. Starts from the rest pose (all zero, clamped)."""

    joints = JOINTS

    def __init__(self, limits, mirror=True, min_vis=0.5, min_cutoff=1.0, beta=0.3):
        self.limits, self.mirror, self.min_vis = limits, mirror, min_vis
        self.filters = {j: pr.OneEuro(min_cutoff, beta) for j in self.joints}
        self.q = {j: self._clamp(j, 0.0) for j in self.joints}
        self.raw = dict(self.q)
        self.t = None

    def _clamp(self, j, v):
        lo, hi, _ = self.limits[j]
        return min(max(v, lo), hi)

    def _raw(self, lm, vis):
        return raw_angles(lm, vis, self.mirror, self.min_vis, self.raw, self.limits)

    def update(self, lm, vis, t):
        """Joint targets {joint: rad} for landmarks seen at time t (s)."""
        dt = 0.0 if self.t is None else t - self.t
        self.t = t
        self.raw = self._raw(lm, vis)
        for j in self.joints:
            target = self.filters[j](self._clamp(j, self.raw[j]), dt)
            if dt <= 0:                      # first frame (or a repeated stamp): seed the filter, never jump
                continue
            step = self.limits[j][2] * dt
            self.q[j] = self._clamp(j, min(max(target, self.q[j] - step), self.q[j] + step))
        return dict(self.q)
