"""Record and replay what MediaPipe saw, frame by frame, so the retarget, IK and viewer can be rerun on the same
motion without a camera or MediaPipe (numpy only).

A take is one compressed .npz, no pickle; a missing person or hand is NaN:
    t         (N,)          s since the start, strictly increasing (float64)
    pose_lm   (N, 33, 3)    Pose world landmarks, m        pose_vis (N, 33)   pose_xy (N, 33, 2)  image xy, 0..1
    hand_lm   (N, 2, 21, 3) Hands world landmarks of the person's [Left, Right] hand, as labelled by label_hands
    hand_xy   (N, 2, 21, 2) image xy of up to two detected hands, labelled or not, in detection order (drawing)
    meta      JSON string   version, then whatever the recorder adds (pose model, camera size, ...)
MediaPipe gives float32, so float32 storage is exact: a replayed take drives the retarget to the same angles as live.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_landmark_log.py
"""
import json

import numpy as np

import pose_retarget as pr

VERSION = 1
SIDES = ("Left", "Right")
N_HAND = 21
KEYS = ("t", "pose_lm", "pose_vis", "pose_xy", "hand_lm", "hand_xy")


class Recorder:
    def __init__(self):
        self.rows = []

    def add(self, t, found, hands, hand_xy):
        """found: (landmarks, visibility, _, image xy) or None; hands: {"Left" | "Right": 21x3}; hand_xy: [21x2]."""
        if self.rows and t <= self.rows[-1][0]:
            raise ValueError(f"time {t} not after {self.rows[-1][0]}")
        n = pr.N_LANDMARKS
        lm, vis, xy = (found[0], found[1], found[3]) if found else \
            (np.full((n, 3), np.nan), np.full(n, np.nan), np.full((n, 2), np.nan))
        hl, hx = np.full((2, N_HAND, 3), np.nan), np.full((2, N_HAND, 2), np.nan)
        for i, s in enumerate(SIDES):
            if s in hands:
                hl[i] = hands[s]
        for i, p in enumerate(hand_xy[:2]):
            hx[i] = p
        self.rows.append((t, lm, vis, xy, hl, hx))

    def save(self, path, **meta):
        cols = {k: np.array([r[i] for r in self.rows], np.float64 if k == "t" else np.float32)
                for i, k in enumerate(KEYS)}
        np.savez_compressed(path, meta=np.array(json.dumps({"version": VERSION, **meta})), **cols)


def load(path):
    """(meta, [(t, found, hands, hand_xy)]), each frame shaped like the live one; found[2] (the visible wrists,
    only needed to label hands) is empty, the hands are labelled already."""
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        if meta.get("version") != VERSION:
            raise ValueError(f"{path}: take version {meta.get('version')}, this reader knows {VERSION}")
        cols = [z[k].astype(np.float64) for k in KEYS]
    if np.any(np.diff(cols[0]) <= 0):
        raise ValueError(f"{path}: time stamps not strictly increasing")
    frames = []
    for t, lm, vis, xy, hl, hx in zip(*cols):
        found = None if np.isnan(lm[0, 0]) else (lm, vis, {}, xy)
        hands = {s: hl[i] for i, s in enumerate(SIDES) if not np.isnan(hl[i, 0, 0])}
        frames.append((float(t), found, hands, [p for p in hx if not np.isnan(p[0, 0])]))
    return meta, frames
