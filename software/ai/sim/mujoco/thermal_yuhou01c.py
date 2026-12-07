#!/usr/bin/env python3
"""YuHou-01 Rev.C hip roll thermal path (Decision 1): a steady-state lumped model, NOT validated. It turns the two RS04
datasheet ratings into a requirement on the robot's own heat path, then checks one proposed design against it.

Method
1. The datasheet rates the RS04 at 40 Nm on a 345 x 345 mm aluminium plate and 35 Nm on 220 x 200 mm. Copper loss
   goes with torque squared, so at its rating each set-up removes the same winding temperature rise:
   tau_rated^2 x (R_int + R_plate) is the same for both plates. With R_plate = 1 / (h x 2 x area) (both faces,
   natural convection and radiation, h assumed), the two points give R_int, the motor's own winding-to-flange path.
2. The hip roll needs RMS / rating <= 0.70: rating >= RMS / 0.70. The largest external resistance (flange to air)
   that still gives that rating follows from the same relation.
3. A proposed path (gap pad, aluminium bracket into the pelvis frame, frame to air inside a vented shell with a small
   fan) is compared with that requirement, and the frame and belt temperatures are estimated.

Absolute temperatures need the winding limit, which the sources found do not give: dT_RATED (winding rise at the
rating) is an assumption, so the temperatures are illustrative; the resistance requirement does not depend on it.

    python3 sim/mujoco/thermal_yuhou01c.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase1_yuhou01c as P1  # noqa: E402

TAU_BIG, A_BIG = 40.0, 0.345 * 0.345                  # Nm, m^2 plate (one face)
TAU_SMALL, A_SMALL = 35.0, 0.220 * 0.200
H_PLATE = (6.0, 8.0, 10.0, 12.0)                       # W/m^2K, natural convection + radiation; spread, not known
RMS_ACT = round(P1.hip_roll()[3][3] / (P1.R * P1.ETA), 1)   # Nm, hip roll RMS at the actuator, from the model
TARGET = 0.70
DT_RATED = 80.0                                        # K winding rise at the rating: an assumption
T_AMB = 30.0                                           # degC inside a room, plus the shell


def r_int(h):
    rb, rs = 1 / (h * 2 * A_BIG), 1 / (h * 2 * A_SMALL)
    k = (TAU_BIG / TAU_SMALL) ** 2                    # = (R_int + rs) / (R_int + rb)
    return (rs - k * rb) / (k - 1), rb


def requirement(h):
    ri, rb = r_int(h)
    need = RMS_ACT / TARGET                            # rating the robot's set-up must reach
    r_ext_max = (ri + rb) * (TAU_BIG / need) ** 2 - ri
    return ri, rb, need, r_ext_max


# proposed paths, per hip roll RS04: (name, bracket section m^2, frame area m^2, h frame W/m^2K)
PAD = {"k": 3.0, "t": 0.001, "area": 0.009}           # gap pad 3 W/mK, 1 mm, on the flange face (about 0.009 m^2)
BRACKET_K, BRACKET_LEN = 167.0, 0.05                   # 6061, 50 mm from the flange to the frame
DESIGNS = [
    ("A closed shell, 8 mm bracket", 0.10 * 0.008, 0.20, 4.0),
    ("A vented shell, 8 mm bracket", 0.10 * 0.008, 0.20, 8.0),
    ("A vented + fan, 8 mm bracket", 0.10 * 0.008, 0.20, 20.0),
    ("B vented + fan, 16 mm bracket, finned frame", 0.10 * 0.016, 0.30, 25.0),
]
# frame heat in units of one hip roll loss: two hip rolls, plus yaw and waist motors at low load (assumption)
HEAT_SOURCES = 2.0 + 0.5


def design(section, frame_area, h_frame):
    r_pad = PAD["t"] / (PAD["k"] * PAD["area"])
    r_br = BRACKET_LEN / (BRACKET_K * section)
    r_air = 1 / (h_frame * frame_area)
    return r_pad, r_br, r_air


def main():
    print("Requirement from the datasheet ratings (RMS / rating <= 0.70):")
    print(f"  {'h, W/m2K':>8s} {'R_int K/W':>9s} {'rating needed':>13s} {'R_ext max K/W':>13s}")
    reqs = {}
    for h in H_PLATE:
        ri, rb, need, rmax = requirement(h)
        reqs[h] = (ri, rmax)
        print(f"  {h:8.0f} {ri:9.2f} {need:11.1f} Nm {rmax:13.2f}")
    worst_rmax = min(r for _, r in reqs.values())
    ri_ref = reqs[8.0][0]
    print(f"  -> the robot's heat path, flange to air, must be at most {worst_rmax:.2f} K/W "
          f"(the strictest h); R_int about {ri_ref:.1f} K/W")
    loss_rated = DT_RATED / (ri_ref + 1 / (8.0 * 2 * A_BIG))
    loss = loss_rated * (RMS_ACT / TAU_BIG) ** 2
    print(f"\nLosses (illustrative, winding rise {DT_RATED:.0f} K at the rating assumed): {loss_rated:.0f} W per motor "
          f"at 40 Nm, {loss:.1f} W at the {RMS_ACT} Nm RMS")
    print("\nProposed path per motor: gap pad -> 6061 bracket -> pelvis frame -> air")
    for name, section, area, hf in DESIGNS:
        r_pad, r_br, r_air = design(section, area, hf)
        r_motor_path = r_pad + r_br
        r_shared = r_air * HEAT_SOURCES                 # the frame carries more than one motor's heat
        r_ext = r_motor_path + r_shared
        t_frame = T_AMB + loss * HEAT_SOURCES * r_air
        t_flange = t_frame + loss * r_motor_path
        t_wind = t_flange + loss * ri_ref
        ok = "meets" if r_ext <= worst_rmax else "misses"
        print(f"  {name:44s}: pad {r_pad:.2f} + bracket {r_br:.2f} + frame-air {r_shared:.2f} = {r_ext:.2f} K/W "
              f"({ok} {worst_rmax:.2f}); frame {t_frame:.0f} C, flange {t_flange:.0f} C, winding {t_wind:.0f} C")
    print("\nNeighbours, at the frame temperature of the vented + fan case: timing belt (polyurethane, about 80 C max),"
          " magnetic encoder (about 85 C), PVC wire (80 C) or silicone (200 C) -> keep the belt and harness on the"
          " frame side away from the motor flange, use silicone wire within 50 mm of a motor.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
