#!/usr/bin/env python3
"""Lesson 08: the footstep planner. A gait clock decides which leg stands and which swings; the joystick command
(vx, vy, wz) decides where the swing foot lands.

    python3 docs/learn/code/l08_footsteps.py               # vx = 0.3 m/s
    python3 docs/learn/code/l08_footsteps.py 0.2 -0.1 0.3  # vx, vy, wz
"""
import sys
from math import cos, sin

T, DS = 0.5, 0.2          # s per step; fraction of a step with both feet down
W, MIN_W = 0.10, 0.14     # m: foot half-spacing of YuHou-01, smallest allowed gap between the feet


def first_swing(vy):
    """Moving sideways, the foot on that side leads (else the legs cross); straight ahead, the left one."""
    return "R" if vy < 0 else "L"


def gait_state(t, first):
    """The gait clock: which leg stands, which swings, at time t. Two steps per cycle; `first` swings first."""
    phase = (t % (2 * T)) / (2 * T)                        # 0 -> 1, then again
    swing = first if phase < 0.5 else ("R" if first == "L" else "L")
    stance = "R" if swing == "L" else "L"
    name = {"L": "left", "R": "right"}
    if (phase % 0.5) < DS / 2:                             # start of each half: both feet down
        return phase, f"both feet down: shift the CoM onto the {name[stance]} foot"
    return phase, f"{name[stance]} stands, {name[swing].upper()} swings"


def footsteps(vx, vy, wz, n=6):
    """Where each swing foot lands: move an estimated body pose by the command for one step, put the foot at
    +-W beside it, and never let the feet come closer than MIN_W. Moving sideways, the foot on that side leads."""
    bx = by = th = 0.0
    feet = [("L", 0.0, W, 0.0), ("R", 0.0, -W, 0.0)]       # standing start
    side = first_swing(vy)                                 # the same rule as the gait clock
    for _ in range(n):
        th += wz * T
        bx += vx * T * cos(th) - vy * T * sin(th)
        by += vx * T * sin(th) + vy * T * cos(th)
        s = 1 if side == "L" else -1
        fx, fy = bx - sin(th) * s * W, by + cos(th) * s * W
        _, px, py, _ = feet[-1]
        gap = (-(fx - px) * sin(th) + (fy - py) * cos(th)) * s   # sideways gap to the other foot, in the body frame
        if gap < MIN_W:
            fx, fy = fx - sin(th) * s * (MIN_W - gap), fy + cos(th) * s * (MIN_W - gap)
        feet.append((side, fx, fy, th))
        side = "R" if side == "L" else "L"
    return feet


if __name__ == "__main__":
    vx, vy, wz = (float(a) for a in sys.argv[1:4]) if len(sys.argv) > 3 else (0.3, 0.0, 0.0)
    print(f"command vx={vx} m/s vy={vy} m/s wz={wz} rad/s, T={T} s per step\n")
    print("gait clock:")
    for t in (0.0, 0.05, 0.25, 0.5, 0.55, 0.8):
        phase, state = gait_state(t, first_swing(vy))
        print(f"  t={t:4.2f} s  phase={phase:4.2f}  {state}")
    print("\nfootsteps (x forward, y left):")
    for i, (side, x, y, th) in enumerate(footsteps(vx, vy, wz)):
        print(f"  {'start' if i < 2 else f'step {i - 1}':6s} {side}  x={x:+.3f}  y={y:+.3f}  yaw={th:+.2f} rad")
