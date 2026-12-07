#!/usr/bin/env python3
"""YuHou-01 Rev.C Phase 1 calculations that are not simulations: hip roll transmission sizing (P1.1), pelvis frame
check (P1.6) and cable travel at the joints (P1.7). Loads come from statics_yuhou01.py on yuhou01c.xml; every other
input is listed below with its source or marked as an assumption.

    python3 sim/mujoco/phase1_yuhou01c.py                      # tables
    python3 sim/mujoco/phase1_yuhou01c.py --plot envelope.png  # hip roll torque-speed envelope
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_yuhou01 as check  # noqa: E402
import statics_yuhou01 as statics  # noqa: E402

RPM = 2 * math.pi / 60
# RS04, from the datasheets: peak 120 Nm; rated 40 Nm with a 345 x 345 mm heat sink, 35 Nm with 220 x 200 mm;
# no-load 200 rpm. The speed at rated torque is quoted as 50 rpm by one source and 167 rpm by another: use 50.
RS04 = {"peak": 120.0, "rated_big_sink": 40.0, "rated_small_sink": 35.0, "no_load_rpm": 200.0, "rated_rpm": 50.0}
R, ETA = 2.0, 0.9                                        # 2:1 belt; 90 % efficiency is an assumption (belts 0.95+)
# Duty cycle of walking, an assumption until a gait is simulated: 60 % single support at the sway load, 40 % double
# support at 20 Nm. Hip roll speed: about 0.7 rad/s in walking (8 deg sway at 0.8 Hz), 3 rad/s to recover a push.
SINGLE_SHARE, DOUBLE_LOAD = 0.6, 20.0
SPEED_WALK, SPEED_PUSH = 0.7, 3.0


def hip_roll(sp=check.SPECS["c"]):
    roll, rows = statics.run(sp, (0.0, 1.4, 3.0), verbose=False)
    static, sway, push = (rows[a]["l_hip_roll_joint"] for a in (0.0, 1.4, 3.0))
    rms = math.sqrt(SINGLE_SHARE * sway ** 2 + (1 - SINGLE_SHARE) * DOUBLE_LOAD ** 2)
    act = lambda t: t / (R * ETA)                                       # noqa: E731
    k = R * ETA
    rows = [
        ("rated torque (enclosed, 220 x 200 mm sink)", RS04["rated_small_sink"], RS04["rated_small_sink"] * k),
        ("rated torque (345 x 345 mm sink)", RS04["rated_big_sink"], RS04["rated_big_sink"] * k),
        ("peak torque", RS04["peak"], RS04["peak"] * k),
        ("speed at rated torque, rad/s", RS04["rated_rpm"] * RPM, RS04["rated_rpm"] * RPM / R),
        ("no-load speed, rad/s", RS04["no_load_rpm"] * RPM, RS04["no_load_rpm"] * RPM / R),
        ("load: one foot, static", act(static), static),
        ("load: walking sway 1.4 m/s2", act(sway), sway),
        ("load: push 3 m/s2", act(push), push),
        ("load: RMS over the walking cycle", act(rms), rms),
    ]
    margins = {
        "RMS / rated (35 Nm)": act(rms) / RS04["rated_small_sink"],
        "RMS / rated (40 Nm)": act(rms) / RS04["rated_big_sink"],
        "static / rated (35 Nm)": act(static) / RS04["rated_small_sink"],
        "push / peak": act(push) / RS04["peak"],
        "walking speed / speed at rated torque": SPEED_WALK / (RS04["rated_rpm"] * RPM / R),
        "push speed / no-load speed": SPEED_PUSH / (RS04["no_load_rpm"] * RPM / R),
    }
    return math.degrees(roll), rows, margins, (static, sway, push, rms)


def envelope_plot(path, loads):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    k, w0 = R * ETA, RS04["no_load_rpm"] * RPM / R
    w = np.linspace(0, w0, 100)
    peak = np.minimum(RS04["peak"] * k, RS04["peak"] * k * (1 - w / w0) * 2)    # assumed: flat, then the voltage line
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    ax.plot(w, peak, color="#2f4a7a", label="peak (assumed shape; vendor curve needed)")
    ax.plot(w, np.minimum(RS04["rated_small_sink"] * k, peak), color="#f07a3e", label="continuous, enclosed (35 Nm)")
    static, sway, push, rms = loads
    for t, s, lab, off in ((static, 0.0, "one foot, static", (6, -12)), (sway, SPEED_WALK, "walking sway", (6, 6)),
                           (push, SPEED_PUSH, "push", (6, 4)), (rms, SPEED_WALK, "RMS, walking", (6, -12))):
        ax.plot([s], [t], "o", color="#111")
        ax.annotate(lab, (s, t), textcoords="offset points", xytext=off, fontsize=8)
    ax.set_xlabel("hip roll joint speed, rad/s")
    ax.set_ylabel("hip roll joint torque, Nm")
    ax.set_title("YuHou-01 Rev.C hip roll: RS04 + 2:1 belt (eta 0.9), joint side")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(path)


def pelvis_frame(load_n, moment_nm, span_m):
    """Central pelvis beam as a 6061-T6 rectangular tube 80 x 40 x 3 mm (an assumption to size against), loaded as a
    cantilever from the waist to one hip by the leg reaction (single support, dynamic factor 2)."""
    b, h, t, e = 0.04, 0.08, 0.003, 69e9
    i = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12
    stress = moment_nm / (i / (h / 2)) / 1e6
    deflection = load_n * span_m ** 3 / (3 * e * i) * 1000
    stiffness = e * i / span_m / 1000                        # kNm/rad at the hip, from bending of the beam alone
    return stress, deflection, stiffness


def interface_loads(sp=check.SPECS["c"], daf=2.0):
    """Wrench through each stance-leg joint in one-foot stance, times a dynamic factor: the actuator takes the moment
    about the joint axis; the output bearing takes the rest (radial and axial force, overturning moment)."""
    import mujoco
    m = check.load(sp)
    d = mujoco.MjData(m)
    statics.balance(m, d)
    g = np.array([0.0, 0.0, -statics.G])
    out = {}
    for name in ("l_hip_yaw_joint", "l_hip_roll_joint", "l_hip_pitch_joint", "l_knee_joint"):
        jid = m.joint(name).id
        child = m.jnt_bodyid[jid]
        load = set(range(1, m.nbody)) - statics.subtree(m, child)
        p, axis = d.xanchor[jid], d.xaxis[jid]
        force = daf * sum(m.body_mass[k] * g for k in load)
        moment = daf * sum(np.cross(d.xipos[k] - p, m.body_mass[k] * g) for k in load)
        axial = abs(force @ axis)
        radial = float(np.linalg.norm(force - (force @ axis) * axis))
        torque = abs(moment @ axis)
        overturn = float(np.linalg.norm(moment - (moment @ axis) * axis))
        out[name] = (radial, axial, torque, overturn)
    return out


def flange_bolts(torque, radial, overturn, n=8, r=0.040, size="M5", mu=0.15):
    """Friction-grip check of an adapter flange on n bolts at radius r: preload at 60 % of the 12.9 proof load
    (torque-tightening scatter), tension from the overturning moment, slip safety under torque plus shear."""
    area = {"M4": 8.78e-6, "M5": 14.2e-6, "M6": 20.1e-6}[size]
    preload = 0.6 * 970e6 * area
    tension = 2 * overturn / (n * r)                     # most loaded bolt, moment over a bolt circle
    shear = torque / (n * r) + radial / n
    slip = mu * (preload - tension) / shear
    return preload, tension, shear, slip


CABLES = [  # joint, range used (deg), cable offset from the axis (m): routed close to the axis where the part allows
    ("waist yaw", 180, 0.03), ("hip yaw", 90, 0.02), ("hip roll", 56, 0.03), ("hip pitch", 158, 0.03),
    ("knee", 150, 0.03), ("ankle pitch (sensor cable only)", 75, 0.02), ("ankle roll (sensor cable only)", 40, 0.02),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plot")
    a = ap.parse_args()
    roll, rows, margins, loads = hip_roll()
    print(f"P1.1 hip roll, RS04 + 2:1 (eta {ETA}); one-foot stance roll {roll:.1f} deg")
    print(f"  {'item':44s} {'actuator side':>14s} {'joint side':>11s}")
    for name, act, joint in rows:
        print(f"  {name:44s} {act:14.1f} {joint:11.1f}")
    for k, v in margins.items():
        print(f"  {k:44s} {v:14.2f}")
    if a.plot:
        envelope_plot(a.plot, loads)
        print(f"  wrote {a.plot}")
    m = check.load(check.SPECS["c"])
    upper = float(m.body_subtreemass[m.body("pelvis").id]) - sum(
        float(m.body_subtreemass[m.body(b).id]) for b in ("l_hip_yaw_link",))
    print("\nP1.6 pelvis frame, single support, dynamic factor 2 (assumed tube 80 x 40 x 3 mm, 6061-T6)")
    for span in (0.10, 0.11, 0.12):
        load = 2 * upper * statics.G
        stress, defl, stiff = pelvis_frame(load, load * span, span)
        print(f"  hip half spacing {1000 * span:.0f} mm: load {load:.0f} N, moment {load * span:.0f} Nm, "
              f"stress {stress:.1f} MPa, deflection {defl:.3f} mm, bending stiffness {stiff:.0f} kNm/rad")
    print("\nP1.6 interface loads, one-foot stance x 2 (N, Nm), and an 8 x M5 12.9 adapter flange at r 40 mm")
    print(f"  {'joint':20s} {'radial':>7s} {'axial':>7s} {'torque':>7s} {'overturn':>9s} | "
          f"{'bolt preload':>12s} {'tension':>8s} {'shear/bolt':>10s} {'slip safety':>11s}")
    peak_joint = {"l_hip_yaw_joint": 60.0, "l_hip_roll_joint": 216.0, "l_hip_pitch_joint": 120.0, "l_knee_joint": 216.0}
    for name, (rad, axl, tq, ot) in interface_loads().items():
        pre, ten, sh, slip = flange_bolts(peak_joint[name], rad, ot)   # torque at the actuator's peak: worst case
        print(f"  {name:20s} {rad:7.0f} {axl:7.0f} {tq:7.1f} {ot:9.1f} | "
              f"{pre:12.0f} {ten:8.0f} {sh:10.0f} {slip:11.2f}")
    print("\nP1.7 cable travel at each joint (length change = offset x angle; service loop = 1.3 x change + 20 mm)")
    for name, rng, off in CABLES:
        dl = off * math.radians(rng) * 1000
        print(f"  {name:34s} range {rng:4.0f} deg, offset {1000 * off:3.0f} mm: change {dl:5.0f} mm, "
              f"loop {1.3 * dl + 20:5.0f} mm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
