#!/usr/bin/env python3
"""YuHou-01 Rev.C ankle: two RS03 high on the shank drive ankle pitch and roll through two cranks and two rods (a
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
# deg); see docs/engineering/yuhou01_revc_phase1.md for where each comes from
MASS_NOW, MASS_BUDGET = 51.5, 55.0                     # Rev.C model mass and its Phase 1 budget ceiling, kg
EDGE = MASS_BUDGET * G * 0.075                         # roll moment at the foot-edge limit, budget mass, 150 mm foot
EDGE_NOW = MASS_NOW * G * 0.075                        # the same for today's model: 37.9 Nm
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
    ay: float = 0.06       # half spacing of the two loops
    r: float = 0.06        # crank radius
    h: float = 0.30        # crank pivots above the ankle (motors near the knee)
    az: float = -0.02      # rod attachment height above the ankle axis (below it)

    def pivot(self, i):
        return np.array([self.ax + self.r, i * self.ay, self.h])

    def attach(self, i, pitch, roll):
        cp, sp, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        return ry @ rx @ np.array([self.ax, i * self.ay, self.az])

    @property
    def rod(self):
        return self.h - self.az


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
    j0 = jacobian(g, 0.0, 0.0)
    out["det_margin"] = min(abs(r["det"]) for r in ok) / abs(np.linalg.det(j0))   # 1 = as far from singular as neutral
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
    print(f"singularity margin: |det J| >= {s['det_margin']:.2f} x its neutral value")
    print(f"pitch/roll coupling |dt1/droll| / |dt1/dpitch| <= {s['coupling_max']:.2f}")
    print(f"at neutral, both motors giving 1 Nm each: pitch {s['ratio_neutral']['pitch']:.2f} Nm or roll "
          f"{s['ratio_neutral']['roll']:.2f} Nm at the joint")
    print(f"  {'load case':42s} {'worst motor Nm':>15s} {'/rated':>7s} {'/peak':>6s}")
    for k, v in s["motor"].items():
        print(f"  {k:42s} {v:15.1f} {v / RS03_RATED:7.2f} {v / RS03_PEAK:6.2f}")


def limit_ankle_torque(pitch, roll, tau_pitch, tau_roll, mass=MASS_NOW, half_width=0.075, cap=0.6, g=None,
                       edge_share=0.9):
    """Operating-envelope guard for a balance controller (Decision 2). Given the ankle angles (rad) and the joint
    torques it asks for (Nm), return the torques the ankle may apply and whether the controller must step.

    1. Foot edge: the roll torque the ground can take is at most m g w/2. Above edge_share of that, the CoP is near
       the edge: the roll torque is clamped there and step_needed is set. Software cannot raise this limit.
    2. Motors: each RS03 is kept at or below cap x peak. Pitch keeps priority (push-off); the roll torque is reduced
       first, and step_needed is set if roll had to be cut. If pitch alone is too much, both are scaled."""
    g = g or Geometry()
    reasons = []
    edge = edge_share * mass * G * half_width
    if abs(tau_roll) > edge:
        tau_roll = math.copysign(edge, tau_roll)
        reasons.append("foot edge")
    jt = jacobian(g, pitch, roll).T
    limit = cap * RS03_PEAK
    motor = lambda tp, tr: np.max(np.abs(np.linalg.solve(jt, [tp, tr])))   # noqa: E731
    if motor(tau_pitch, tau_roll) > limit:
        if motor(tau_pitch, 0.0) <= limit:
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if motor(tau_pitch, mid * tau_roll) <= limit else (lo, mid)
            tau_roll *= lo
            reasons.append("motor cap on roll")
        else:
            k = limit / motor(tau_pitch, tau_roll)
            tau_pitch, tau_roll = tau_pitch * k, tau_roll * k
            reasons.append("motor cap on pitch and roll")
    return {"tau_pitch": tau_pitch, "tau_roll": tau_roll, "step_needed": bool(reasons), "reasons": reasons,
            "motor": motor(tau_pitch, tau_roll)}


def search(min_trans=40.0, max_cond=1.5, min_det=0.5, n=13):
    """Rank geometries by the worst motor torque over all load cases and the whole workspace. Kept only if they reach
    everywhere, keep the transmission angle at or above min_trans everywhere, stay well conditioned (cond <= max_cond),
    keep |det J| at least min_det of its neutral value (singularity margin), and fit the shank (crank <= 80 mm,
    rod attachment within the heel, 100 mm behind the axis)."""
    best = []
    for ax in (-0.05, -0.06, -0.07, -0.08, -0.09, -0.10):
        for ay in (0.04, 0.05, 0.06):
            for r in (0.05, 0.06, 0.07, 0.08):
                for az in (-0.02, 0.0, 0.02):
                    g = Geometry(ax, ay, r, 0.30, az)
                    s = summary(g, analyse(g, n))
                    if (s["reach"] < 1 or s["trans_min"] < min_trans or len(s["det_sign"]) > 1
                            or s["cond_max"] > max_cond or s["det_margin"] < min_det):
                        continue
                    best.append((max(s["motor"].values()), g, s))
    best.sort(key=lambda x: x[0])
    return best


def print_search(best):
    for worst, g, s in best[:6]:
        print(f"worst motor {worst:5.1f} Nm ({worst / RS03_PEAK:.2f} peak)  ax {g.ax} ay {g.ay} r {g.r} az {g.az}  "
              f"trans {s['trans_min']:.0f}-{s['trans_max']:.0f}  cond {s['cond_max']:.2f}  "
              f"det margin {s['det_margin']:.2f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--search", action="store_true")
    a = ap.parse_args()
    if a.search:
        print_search(search())
    else:
        g = Geometry()
        report(summary(g, analyse(g)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
