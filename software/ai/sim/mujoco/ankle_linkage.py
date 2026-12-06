#!/usr/bin/env python3
"""HOU-01 Rev.C ankle: two RS03 high on the shank drive ankle pitch and roll through two cranks and two rods (a
parallel, two-loop linkage). Kinematics, Jacobian, torque mapping and singularity check over the whole ankle workspace,
gates P1.3 and P1.4.

Frames (metres): ankle centre at the origin, x forward, y left, z up; pitch about y, then roll about x (R = Ry Rx).
Each loop i (left, right): crank pivot c_i = (ax + r, +-ay, h) on the shank, crank of radius r turning about y, tip at
c_i + r (-cos t, 0, sin t); rod of fixed length L from the crank tip to a_i = (ax, +-ay, 0) on the foot. At t = 0 the
crank is horizontal and the rod vertical, so the transmission angle is 90 deg.

Virtual work gives the torque mapping: with J = d(t1, t2)/d(pitch, roll), tau_joint = J^T tau_motor and
tau_motor = J^-T tau_joint. The two motors share every load, so nothing here assumes "two motors = twice the roll".

    python3 sim/mujoco/ankle_linkage.py            # report for the chosen geometry
    python3 sim/mujoco/ankle_linkage.py --search   # rank geometries
"""
import argparse
import math
import sys
from dataclasses import dataclass

import numpy as np

RS03_RATED, RS03_PEAK = 20.0, 60.0                     # Nm, datasheet
PITCH = (-40.0, 25.0)                                  # deg, Rev.C acceptance range (+ = toes down)
ROLL = (-15.0, 15.0)
G = 9.81

# joint loads to carry, Nm (pitch, roll), each over the part of the workspace where it can occur (pitch, roll ranges in
# deg); see docs/engineering/hou01_revc_phase1.md for where each comes from
EDGE = 55.0 * G * 0.075                                # roll moment at the foot-edge limit, 55 kg, 150 mm foot
CASES = {
    "one-foot stance (statics)": ((9.0, 0.0), PITCH, ROLL),
    "roll at the foot-edge limit, stance": ((9.0, EDGE), (-20.0, 20.0), ROLL),
    "push-off, 0.9 Nm/kg x 55 kg": ((0.9 * 55.0, 0.0), (0.0, 25.0), (-5.0, 5.0)),
    "push-off with half the edge roll": ((0.9 * 55.0, 0.5 * EDGE), (0.0, 25.0), (-5.0, 5.0)),
    "edge roll anywhere in the workspace": ((9.0, EDGE), PITCH, ROLL),
}


@dataclass
class Geometry:
    ax: float = -0.06      # rod attachment behind the ankle axis
    ay: float = 0.05       # half spacing of the two loops
    r: float = 0.06        # crank radius
    h: float = 0.30        # crank pivots above the ankle (motors near the knee)

    def pivot(self, i):
        return np.array([self.ax + self.r, i * self.ay, self.h])

    def attach(self, i, pitch, roll):
        cp, sp, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        return ry @ rx @ np.array([self.ax, i * self.ay, 0.0])

    @property
    def rod(self):
        return self.h


def crank(g, i, pitch, roll):
    """Crank angle t for loop i, the branch through t = 0 at neutral; None if the rod cannot reach."""
    d = g.pivot(i) - g.attach(i, pitch, roll)
    # |d + r u|^2 = L^2 with u = (-cos t, 0, sin t)  ->  -dx cos t + dz sin t = (L^2 - |d|^2 - r^2) / 2r
    a, b = -d[0], d[2]
    c = (g.rod ** 2 - d @ d - g.r ** 2) / (2 * g.r)
    rho = math.hypot(a, b)
    if abs(c) > rho:
        return None
    phi = math.atan2(b, a)
    sols = [phi + math.acos(c / rho), phi - math.acos(c / rho)]
    return min(sols, key=lambda t: abs(math.remainder(t, 2 * math.pi)))


def transmission_angle(g, i, pitch, roll, t):
    """Angle between crank and rod at the crank tip, deg (90 is ideal, 0 or 180 is a dead point)."""
    tip = g.pivot(i) + g.r * np.array([-math.cos(t), 0, math.sin(t)])
    rod = g.attach(i, pitch, roll) - tip
    arm = tip - g.pivot(i)
    return math.degrees(math.acos(np.clip(rod @ arm / np.linalg.norm(rod) / np.linalg.norm(arm), -1, 1)))


def jacobian(g, pitch, roll, eps=1e-6):
    j = np.zeros((2, 2))
    for col, (dp, dr) in enumerate(((eps, 0), (0, eps))):
        plus = [crank(g, i, pitch + dp, roll + dr) for i in (1, -1)]
        minus = [crank(g, i, pitch - dp, roll - dr) for i in (1, -1)]
        if None in plus + minus:
            return None
        j[:, col] = (np.array(plus) - np.array(minus)) / (2 * eps)
    return j


def analyse(g, n=27):
    rows = []
    for p in np.linspace(*PITCH, n):
        for rl in np.linspace(*ROLL, n):
            pr, rr = math.radians(p), math.radians(rl)
            t = [crank(g, i, pr, rr) for i in (1, -1)]
            j = jacobian(g, pr, rr)
            if None in t or j is None:
                rows.append({"pitch": p, "roll": rl, "reach": False})
                continue
            jt_inv = np.linalg.inv(j.T)
            motor = {k: np.max(np.abs(jt_inv @ np.array(load))) if pw[0] <= p <= pw[1] and rw[0] <= rl <= rw[1]
                     else 0.0 for k, (load, pw, rw) in CASES.items()}
            s = np.linalg.svd(j, compute_uv=False)
            rows.append({"pitch": p, "roll": rl, "reach": True,
                         "trans": [transmission_angle(g, i, pr, rr, ti) for i, ti in zip((1, -1), t)],
                         "crank": [math.degrees(x) for x in t], "motor": motor, "cond": s[0] / s[1],
                         "coupling": abs(j[0, 1] / j[0, 0]) if abs(j[0, 0]) > 1e-9 else float("inf"),
                         "det": float(np.linalg.det(j))})
    return rows


def summary(g, rows):
    ok = [r for r in rows if r["reach"]]
    out = {"reach": len(ok) / len(rows), "geometry": g}
    if not ok:
        return out
    out["trans_min"] = min(min(r["trans"]) for r in ok)
    out["trans_max"] = max(max(r["trans"]) for r in ok)
    out["cond_max"] = max(r["cond"] for r in ok)
    out["coupling_max"] = max(r["coupling"] for r in ok)
    out["crank_range"] = (min(min(r["crank"]) for r in ok), max(max(r["crank"]) for r in ok))
    out["det_sign"] = {int(np.sign(r["det"])) for r in ok}
    out["motor"] = {k: max(r["motor"][k] for r in ok) for k in CASES}
    j0 = jacobian(g, 0.0, 0.0)
    out["ratio_neutral"] = {"pitch": 2 * abs(j0[0, 0]), "roll": 2 * abs(j0[0, 1])}   # Nm at the joint per Nm per motor
    return out


def report(s):
    g = s["geometry"]
    print(f"geometry: rod attachment {1000 * g.ax:.0f} mm behind the axis, loops +-{1000 * g.ay:.0f} mm, "
          f"crank r {1000 * g.r:.0f} mm, pivots {1000 * g.h:.0f} mm above the ankle")
    print(f"workspace pitch {PITCH} deg x roll {ROLL} deg: {100 * s['reach']:.0f} % reachable")
    if s["reach"] < 1:
        return
    print(f"transmission angle {s['trans_min']:.0f}..{s['trans_max']:.0f} deg; crank travel "
          f"{s['crank_range'][0]:.0f}..{s['crank_range'][1]:.0f} deg; "
          f"Jacobian condition number <= {s['cond_max']:.2f}; "
          f"det(J) sign {sorted(s['det_sign'])} (one sign: no singularity inside)")
    print(f"pitch/roll coupling |dt1/droll| / |dt1/dpitch| <= {s['coupling_max']:.2f}")
    print(f"at neutral, both motors giving 1 Nm each: pitch {s['ratio_neutral']['pitch']:.2f} Nm or roll "
          f"{s['ratio_neutral']['roll']:.2f} Nm at the joint")
    print(f"  {'load case':42s} {'worst motor Nm':>15s} {'/rated':>7s} {'/peak':>6s}")
    for k, v in s["motor"].items():
        print(f"  {k:42s} {v:15.1f} {v / RS03_RATED:7.2f} {v / RS03_PEAK:6.2f}")


def search(min_trans=35.0):
    """Rank geometries by the worst motor torque over all load cases and the whole workspace, keeping only those
    that reach everywhere, stay clear of dead points (transmission angle >= min_trans) and have no singularity."""
    best = []
    for ax in (-0.04, -0.05, -0.06, -0.07):
        for ay in (0.035, 0.04, 0.045, 0.05):
            for r in (0.04, 0.045, 0.05, 0.055, 0.06, 0.065):
                for h in (0.25, 0.30):
                    g = Geometry(ax, ay, r, h)
                    s = summary(g, analyse(g, 15))
                    if s["reach"] < 1 or s["trans_min"] < min_trans or len(s["det_sign"]) > 1:
                        continue
                    best.append((max(s["motor"].values()), g, s))
    best.sort(key=lambda x: x[0])
    for worst, g, s in best[:5]:
        print(f"worst motor {worst:5.1f} Nm  ax {g.ax} ay {g.ay} r {g.r} h {g.h}  "
              f"trans {s['trans_min']:.0f}-{s['trans_max']:.0f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--search", action="store_true")
    a = ap.parse_args()
    if a.search:
        search()
    else:
        g = Geometry()
        report(summary(g, analyse(g)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
