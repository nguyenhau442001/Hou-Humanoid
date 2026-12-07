#!/usr/bin/env python3
"""YuHou-01 Rev.C Phase 2 actuator sizing for the arm (yuhou01c2.xml): static joint torques in the load cases of the
Phase 2 plan, from the model's masses plus a payload at the palm centre, against each actuator's rated and peak
torque. Also the lower-body effect of the heavier upper body (one-foot hip roll).

    python3 sim/mujoco/phase2_yuhou01c.py
"""
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_yuhou01 as check  # noqa: E402
import yuhou01c2_mjcf as P2  # noqa: E402
import statics_yuhou01 as statics  # noqa: E402

D = math.radians
PAYLOAD = 2.0                                          # kg held in the hand (assumed requirement, see the plan)
CASES = {   # left arm pose (deg) and payload
    "arm forward, straight, 2 kg": ({"shoulder_pitch": -90}, PAYLOAD),
    "arm sideways, straight, no payload": ({"shoulder_roll": 90}, 0.0),
    "arm sideways, straight, 1 kg": ({"shoulder_roll": 90}, 1.0),
    "arm forward, elbow 90 deg sideways, 2 kg": ({"shoulder_pitch": -90, "shoulder_yaw": 90, "elbow": -90}, PAYLOAD),
    "upper arm down, forearm forward, 2 kg": ({"elbow": -90}, PAYLOAD),
    "arm forward, hand level, 2 kg (wrist)": ({"shoulder_pitch": -90}, PAYLOAD),
}
JOINTS = ["shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow", "wrist_pitch", "wrist_yaw"]


def torques(m, d, payload):
    g = np.array([0.0, 0.0, -statics.G])
    palm = d.site("l_palm").xpos
    out = {}
    for n in JOINTS:
        jid = m.joint(f"l_{n}_joint").id
        p, axis = d.xanchor[jid], d.xaxis[jid]
        load = statics.subtree(m, m.jnt_bodyid[jid])
        tau = sum(np.cross(d.xipos[k] - p, m.body_mass[k] * g) @ axis for k in load)
        tau += np.cross(palm - p, payload * g) @ axis
        out[n] = abs(tau)
    return out


def main():
    m = check.load(check.SPECS["c2"])
    d = mujoco.MjData(m)
    rating = {"shoulder_pitch": "RS04", "shoulder_roll": "RS03", "shoulder_yaw": "RS03", "elbow": "RS03"}
    print("Arm, static joint torque / rated / peak (the wrist row is per XM430, through the 1.5:1 two-motor linkage)")
    for name, (pose, payload) in CASES.items():
        mujoco.mj_resetData(m, d)
        for j, v in pose.items():
            d.qpos[m.joint(f"l_{j}_joint").qposadr[0]] = D(v)
        mujoco.mj_forward(m, d)
        t = torques(m, d, payload)
        cells = []
        for j in JOINTS[:4]:
            rated, peak = P2.ACT[rating[j]][:2]
            cells.append(f"{j} {t[j]:5.1f} Nm ({t[j] / rated:.2f}/{t[j] / peak:.2f})")
        wrist = max(t["wrist_pitch"], t["wrist_yaw"]) / (2 * P2.WRIST_RATIO)   # both motors share the load
        rated, peak = P2.ACT["XM430"][:2]
        cells.append(f"wrist motor {wrist:4.1f} Nm ({wrist / rated:.2f}/{wrist / peak:.2f})")
        print(f"  {name}:\n    " + "; ".join(cells))
    print("\nLower body: one-foot hip roll with the Phase 2 upper body (Phase 1 model in brackets)")
    _, now = statics.run(check.SPECS["c2"], (0.0, 1.4, 3.0), verbose=False)
    _, before = statics.run(check.SPECS["c"], (0.0, 1.4, 3.0), verbose=False)
    for a in (0.0, 1.4, 3.0):
        t1, t0 = now[a]["l_hip_roll_joint"], before[a]["l_hip_roll_joint"]
        print(f"  sideways {a:3.1f} m/s2: {t1:5.1f} Nm = {t1 / 63:.2f} of 63 Nm ({t0:5.1f} Nm = {t0 / 63:.2f})")
    rms = math.sqrt(0.6 * now[1.4]["l_hip_roll_joint"] ** 2 + 0.4 * 20 ** 2)
    print(f"  walking RMS {rms:.1f} Nm at the joint = {rms / 63:.2f} of the enclosed rating "
          f"(needs a verified {rms / (2 * 0.9) / 0.7:.1f} Nm actuator rating for 0.70)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
