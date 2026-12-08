#!/usr/bin/env python3
"""Self-collision guard for YuHou-01 joint targets, and its test over the boundary poses of the arms.

Joint limits alone cannot keep the shells apart: with shoulder yaw at +-90 deg and the elbow bent the forearm reaches
the torso, the head or the other arm, and an arm let down below the 12 deg rest presses into the pelvis. The guard
sits between the retarget and the robot: each call moves every limb group (left arm, right arm, legs, waist and neck)
from the last accepted pose toward its target as far as the shells allow (bisection on the straight line in joint
space), so a blocked arm stops at the contact while the rest of the body still follows. Contacts are the shell
contacts of clearance_yuhou01.py (visual shells made collidable, depth beyond the nesting already there standing).

    python3 sim/mujoco/collision_guard_yuhou01.py --rev c2

Exit code 1 if a guarded pose still collides, or if the guard changes a target that was already clear.
"""
import argparse
import itertools
import math
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clearance_yuhou01 as cl  # noqa: E402
from check_yuhou01 import SPECS  # noqa: E402

GROUPS = ("l_arm", "r_arm", "legs", "trunk")


def group(joint):
    if any(k in joint for k in ("hip", "knee", "ankle")):
        return "legs"
    if joint.startswith(("l_", "r_")):
        return joint[0] + "_arm"
    return "trunk"


class Guard:
    """Call with a dict of joint targets (rad); returns the pose to command, which never has a new shell contact
    deeper than limit_mm. `blocked` holds the groups stopped short in the last call."""

    def __init__(self, sp, limit_mm=2.0, iters=8):
        self.m = cl.model(sp)
        self.d = mujoco.MjData(self.m)
        self.nested = cl.contacts(self.m, self.d, cl.STAND)
        self.limit, self.iters = limit_mm, iters
        self.reset()

    def reset(self, pose=None):
        self.q = dict(cl.STAND if pose is None else pose)
        self.blocked = set()

    def depth(self, pose):
        """Deepest new shell contact in a pose (mm), 0 if clear."""
        return max(cl.fresh(self.nested, cl.contacts(self.m, self.d, pose)).values(), default=0.0)

    def clear(self, pose):
        return self.depth(pose) <= self.limit

    def __call__(self, target):
        self.blocked = set()
        whole = {**self.q, **target}
        if self.clear(whole):
            self.q = whole
            return dict(whole)
        out = dict(self.q)                      # accepted so far: clear, and stays clear group by group
        for g in GROUPS:
            names = [n for n in target if group(n) == g]
            start = {n: out.get(n, 0.0) for n in names}

            def at(a):
                return {**out, **{n: start[n] + a * (target[n] - start[n]) for n in names}}

            if not names or self.clear(at(1.0)):
                out = at(1.0)
                continue
            self.blocked.add(g)
            lo, hi = 0.0, 1.0
            for _ in range(self.iters):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if self.clear(at(mid)) else (lo, mid)
            out = at(lo)
        self.q = out
        return dict(out)


def arm_grid(m, steps=7):
    """Both arms mirrored over the corners of their workspace: shoulder pitch across its range, shoulder roll
    from the joint's lower limit (arm pressed to the body) up to overhead, shoulder yaw +-90 deg, elbow straight to
    folded."""
    lo = {n: np.degrees(m.jnt_range[m.joint(f"l_{n}_joint").id]) for n in ("shoulder_pitch", "shoulder_roll")}
    rolls = (lo["shoulder_roll"][0], 0, 6, 12, 45, 90, 165)
    for p, r, y, e in itertools.product(np.linspace(*lo["shoulder_pitch"], steps), rolls, (-90, -45, 0, 45, 90),
                                        (0, -70, -145)):
        pose = dict(cl.STAND)
        for s, sg in (("l", 1), ("r", -1)):
            for n, v in (("shoulder_pitch", p), ("shoulder_roll", sg * r), ("shoulder_yaw", sg * y), ("elbow", e)):
                a, b = m.jnt_range[m.joint(f"{s}_{n}_joint").id]
                pose[f"{s}_{n}_joint"] = float(np.clip(math.radians(v), a, b))
        yield (round(p), round(r), y, e), pose


def random_poses(m, n, seed=0):
    """Every hinge joint of the body (legs, waist, neck, arms, wrists, fingers) drawn uniformly inside its limits."""
    rng = np.random.default_rng(seed)
    hinges = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
    for i in range(n):
        yield f"random {i}", {m.joint(j).name: float(rng.uniform(*m.jnt_range[j])) for j in hinges}


def run(sp, limit=2.0, n_random=300, verbose=True):
    """Every grid pose, every named clearance pose and n_random whole-body random poses, each reached in one step
    from standing. Returns counts."""
    g = Guard(sp, limit)
    targets = list(arm_grid(g.m)) + list(cl.POSES.items()) + list(random_poses(g.m, n_random))
    r = {"poses": len(targets), "raw_hits": 0, "still_hit": [], "changed_clear": [], "worst_ms": 0.0}
    for key, pose in targets:
        raw = g.depth(pose)
        g.reset()
        t = time.perf_counter()
        out = g(pose)
        r["worst_ms"] = max(r["worst_ms"], 1000 * (time.perf_counter() - t))
        if raw > limit:
            r["raw_hits"] += 1
            if not g.clear(out):
                r["still_hit"].append(key)
        elif any(abs(out[n] - v) > 1e-9 for n, v in pose.items()):
            r["changed_clear"].append(key)
    if verbose:
        print(f"{sp.OUT.stem}: {r['poses']} poses (arm grid, named, random), {r['raw_hits']} collide unguarded, "
              f"{len(r['still_hit'])} collide guarded, {len(r['changed_clear'])} clear poses changed, "
              f"worst guard call {r['worst_ms']:.1f} ms")
        for k in r["still_hit"][:5] + r["changed_clear"][:5]:
            print("  FAIL", k)
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", choices=sorted(SPECS), default="c2")
    ap.add_argument("--limit", type=float, default=2.0, help="allowed penetration, mm")
    ap.add_argument("--random", type=int, default=300, help="whole-body random poses inside all joint limits")
    a = ap.parse_args()
    r = run(SPECS[a.rev], a.limit, a.random)
    return 1 if r["still_hit"] or r["changed_clear"] else 0


if __name__ == "__main__":
    sys.exit(main())
