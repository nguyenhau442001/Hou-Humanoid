#!/usr/bin/env python3
"""YuHou-01 Rev.B, the athletic redesign of YuHou-01 (still 1.74 m), as a MuJoCo model.
Rev.A (yuhou01_mjcf.py, the plump
A+ look) stays as the reference; Rev.B reuses its joint tree and generator and changes only what is listed here.

Proportions (concept targets of the Rev.B brief, rescaled from 1.60 m to 1.74 m):
    head 235 mm tall (7.4 heads), shoulders 490 mm over the housings, hips 350 mm, foot 290 mm, upper arm 320 mm.
Mass: a new budget, not Rev.A's 47.5 kg: fuller thighs and shanks, a deeper chest with a larger battery bay.
Knee: one RS04 through a 2:1 linkage (rod on the back of the thigh), 80 / 240 Nm at half the speed. Rev.A's knee
needed 1.09 x the RS04 rating to hold a 60 deg squat.
Shell: athletic, not muscular: structured panels over a navy frame and visible actuator housings; the YuHou face
(navy visor, oval LED eyes, smile, orange ear pods) is kept at 88 % scale. Visual geoms only, as in Rev.A.

    python3 sim/mujoco/yuhou01b_mjcf.py           # writes yuhou01b.xml
    python3 sim/mujoco/yuhou01b_mjcf.py --check   # exit 1 if yuhou01b.xml is out of date
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yuhou01_mjcf as A  # noqa: E402

OUT = HERE / "yuhou01b.xml"
H = A.H
g = A.g

ACT = {**A.ACT, "RS04+2:1": (80.0, 240.0, 1600.0, 40.0)}
LEG = [(n, ax, lo, hi, "RS04+2:1" if n == "knee" else act) for n, ax, lo, hi, act in A.LEG]
ARM = [(n, ax, lo, 165 if n == "shoulder_roll" else hi, act) for n, ax, lo, hi, act in A.ARM]  # arm-up limit
BODY = [(n, ax, lo, 18 if n == "neck_pitch" else hi, act) for n, ax, lo, hi, act in A.BODY]   # head-down limit
MASS = {**A.MASS, "pelvis": 5.6, "hip_roll": 2.1, "thigh": 4.0, "shank": 2.8, "foot": 1.2, "torso": 11.5,
        "upper_arm": 1.2, "forearm": 0.9, "head": 1.5}

HEAD_H = 0.235
OVERRIDES = {
    "MODEL": "yuhou01b", "ACT": ACT, "LEG": LEG, "ARM": ARM, "BODY": BODY, "MASS": MASS,
    "HIP_Y": 0.110, "SHOULDER_Y": 0.185, "UPPER_ARM": 0.320,
    "NECK_Z": round(H - HEAD_H - A.HIP_Z - A.WAIST_Z, 3), "HEAD_H": HEAD_H,
    "PELVIS_BOX": "0.1 0.16 0.07", "TORSO_BOX": "0.13 0.155 0.22", "HEAD_BOX": "0.12 0.14 0.1175",
    "FOOT_BOX": "0.14 0.055 0.02",
}
SMILE = [(0.132, -0.017, 0.065), (0.133, -0.006, 0.059), (0.133, 0.006, 0.059), (0.132, 0.017, 0.065)]
EYES = (0.05, -0.05)


def shell(body, s):
    """Rev.B shell per link; s = +1 left, -1 right."""
    ys = lambda v: f"{v * s:.3f}"                                       # noqa: E731
    shapes = {
        "pelvis": [g("rbox", "0.1 0.175 0.045", "0 0 0.15", "white"),
                   g("rbox", "0.075 0.04 0.07", "0 0 0.03", "white"),
                   g("rbox", "0.01 0.06 0.022", "0.098 0 0.15", "navy")],
        "torso_link": [g("rbox", "0.105 0.14 0.045", "0 0 0.03", "navy"),                 # waist joint assembly
                       g("rbox", "0.115 0.138 0.07", "0 0 0.125", "white"),               # abdominal assembly
                       g("rbox", "0.128 0.142 0.014", "0 0 0.205", "navy"),               # chest structural frame
                       g("rbox", "0.145 0.145 0.13", "0 0 0.315", "white"),               # upper torso shell
                       g("rbox", "0.02 0.11 0.075", "0.133 0 0.33", "pearl"),
                       g("rbox", "0.03 0.11 0.12", "-0.142 0 0.3", "navy"),               # rear battery bay
                       g("cylinder", "0.065 0.01", "0 0 0.452", "orange"),
                       g("rbox", "0.005 0.045 0.024", "0.156 0 0.3", "grey"),
                       g("rbox", "0.004 0.038 0.017", "0.159 0 0.3", "visor"),
                       g("box", "0.002 0.026 0.003", "0.163 0 0.3", "cyan"),
                       g("rbox", "0.003 0.018 0.012", "0.156 -0.07 0.385", "red"),
                       g("sphere", "0.005", "0.158 -0.07 0.385", "yellow")],
        "neck_link": [g("cylinder", "0.045 0.03", "0 0 -0.01", "navy")],
        "head_link": [g("rbox", "0.125 0.145 0.1175", "0 0 0.1175", "white"),
                      g("rbox", "0.018 0.115 0.066", "0.112 0 0.1", "visor"),
                      g("rbox", "0.004 0.04 0.006", "0.126 0 0.192", "black"),
                      *[g("ellipsoid", "0.004 0.031 0.038", f"0.13 {y} 0.108", "glow") for y in EYES],
                      *[g("ellipsoid", "0.004 0.026 0.032", f"0.132 {y} 0.108", "eye") for y in EYES],
                      *[g("ellipsoid", "0.004 0.011 0.014", f"0.134 {y} 0.102", "visor") for y in EYES],
                      *[g("sphere", "0.005", f"0.136 {y - 0.009:.3f} 0.12", "highlight") for y in EYES],
                      *[g("capsule", "0.004", None, "eye", fromto=" ".join(map(str, a + b)))
                        for a, b in zip(SMILE, SMILE[1:])],
                      *[g("cylinder", "0.042 0.012", f"0 {y} 0.1", "orange", euler="90 0 0") for y in (0.148, -0.148)],
                      *[g("cylinder", "0.026 0.006", f"0 {y} 0.1", "navy", euler="90 0 0") for y in (0.161, -0.161)]],
        "hip_roll_link": [g("rbox", "0.075 0.065 0.07", "0 0 -0.02", "navy")],
        "thigh_link": [g("rbox", "0.06 0.06 0.04", "0 0 -0.08", "navy"),
                       g("rbox", "0.085 0.08 0.135", "0 0 -0.235", "white"),
                       g("capsule", "0.012", None, "navy", fromto="-0.07 0 -0.08 -0.07 0 -0.4")],
        "shank_link": [g("cylinder", "0.06 0.065", "0 0 0", "navy", euler="90 0 0"),
                       g("rbox", "0.014 0.05 0.05", "0.063 0 0", "white"),
                       g("rbox", "0.004 0.03 0.012", "0.077 0 0.005", "orange"),
                       g("rbox", "0.035 0.06 0.07", "-0.062 0 -0.1", "navy"),
                       g("rbox", "0.072 0.068 0.14", "0 0 -0.2", "white"),
                       g("cylinder", "0.045 0.016", "0 0 -0.355", "navy")],
        "foot_link": [g("cylinder", "0.045 0.012", "0 0 -0.015", "white"),
                      g("rbox", "0.135 0.072 0.032", "0.03 0 -0.044", "white"),
                      g("rbox", "0.14 0.077 0.012", "0.03 0 -0.063", "navy"),
                      g("rbox", "0.012 0.03 0.014", "-0.108 0 -0.045", "orange")],
        "shoulder_pitch_link": [g("cylinder", "0.066 0.035", "0 0 0", "navy", euler="90 0 0"),          # joint core
                                g("rbox", "0.066 0.008 0.066", f"0 {ys(0.04)} 0", "white"),       # shoulder cap
                                g("cylinder", "0.038 0.003", f"0 {ys(0.051)} 0", "orange", euler="90 0 0")],
        "shoulder_roll_link": [g("rbox", "0.05 0.045 0.04", "0 0 -0.07", "navy")],
        "upper_arm_link": [g("rbox", "0.055 0.052 0.115", "0 0 -0.195", "white")],
        "forearm_link": [g("cylinder", "0.05 0.045", "0 0 0", "navy", euler="90 0 0"),
                         g("rbox", "0.05 0.048 0.095", "0 0 -0.13", "white"),
                         g("cylinder", "0.04 0.016", "0 0 -0.24", "navy"),
                         g("rbox", "0.026 0.045 0.045", "0 0 -0.295", "white"),           # palm, 5-finger hand
                         *[g("capsule", "0.009", None, "grey", fromto=f"0 {y} -0.335 0 {y} -0.375")
                           for y in (-0.03, -0.01, 0.01, 0.03)],
                         *[g("capsule", "0.008", None, "navy", fromto=f"0 {y} -0.378 0.004 {y} -0.41")
                           for y in (-0.03, -0.01, 0.01, 0.03)],
                         g("capsule", "0.01", None, "grey", fromto="0.022 0 -0.285 0.04 0 -0.33")],
    }
    return "".join(shapes.get(body, []))


def mjcf():
    saved = {k: getattr(A, k) for k in OVERRIDES}
    saved_shell = A.shell
    try:
        for k, v in OVERRIDES.items():
            setattr(A, k, v)
        A.shell = shell
        return A.mjcf()
    finally:
        for k, v in saved.items():
            setattr(A, k, v)
        A.shell = saved_shell


def main():
    text = mjcf()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.name} is out of date: run yuhou01b_mjcf.py")
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
