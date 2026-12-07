"""YuHou-01 (the 1.74 m simulation-only humanoid) in MuJoCo: the model is up to date with its spec, has the target
size and mass, and the assumed actuators hold it standing and in a squat. Skipped where MuJoCo is missing.

    python3 -m pytest software/ros2/src/humanoid_control/test/test_yuhou01_mujoco.py
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE
while REPO.parent != REPO and not (REPO / ".git").exists() and not (REPO / "AGENTS.md").exists():
    REPO = REPO.parent
sys.path.insert(0, str(REPO / "software" / "ai" / "sim" / "mujoco"))
try:
    import check_yuhou01 as check
    import yuhou01_mjcf as spec
except ImportError:
    check = spec = None

needs_mujoco = pytest.mark.skipif(check is None, reason="MuJoCo not installed")


@needs_mujoco
def test_model_up_to_date():
    assert spec.OUT.read_text() == spec.mjcf()


@needs_mujoco
def test_size_mass_and_static_poses():
    r = check.run(squat_deg=60.0, seconds=2.0, verbose=False)
    assert abs(r["height"] - spec.H) < 0.005
    assert 44.0 < r["mass"] < 52.0
    for pose in r["poses"].values():
        assert pose["tilt"] < 10.0
        assert max(pose["peak"].values()) < 0.6        # holding a pose stays well inside the peak torque
    assert max(r["poses"]["stand"]["rated"].values()) < 0.5


@needs_mujoco
def test_revb_up_to_date_and_holds_squat():
    from yuhou01b_mjcf import OUT, mjcf
    assert OUT.read_text() == mjcf()
    r = check.run(squat_deg=90.0, seconds=2.0, verbose=False, sp=check.SPECS["b"])
    assert abs(r["height"] - 1.74) < 0.005
    assert max(r["poses"]["squat"]["rated"].values()) < 1.0      # the 2:1 knee holds a 90 deg squat within rating


@needs_mujoco
def test_revb_shell_clears_every_pose():
    import clearance_yuhou01 as clearance
    worst = clearance.run(check.SPECS["b"], verbose=False)
    assert all(v <= 2.0 for new in worst.values() for v in new.values())


# Rev.C Phase 1 gates (docs/engineering/yuhou01_revc_phase1.md). Gates that are still open are documented, not tested.

@needs_mujoco
def test_revc_up_to_date():
    from yuhou01c_mjcf import OUT, mjcf
    assert OUT.read_text() == mjcf()


def test_revc_ankle_linkage_gate():                     # P1.3 and P1.4: no numpy-only test needs MuJoCo
    import ankle_linkage as al
    s = al.summary(al.Geometry(), al.analyse(al.Geometry(), 15))
    assert s["reach"] == 1.0 and len(s["det_sign"]) == 1          # whole workspace reachable, no singularity
    assert s["trans_min"] >= 35 and s["trans_max"] <= 145          # clear of dead points
    assert s["trans_min"] >= 40 and s["cond_max"] <= 1.5 and s["det_margin"] >= 0.5   # Decision 2 margins
    for case, worst in s["motor"].items():                         # every case, the combined one included
        assert worst <= 0.6 * al.RS03_PEAK, case


def test_revc_ankle_guard():                            # Decision 2: the controller constraint
    import math
    import ankle_linkage as al
    calm = al.limit_ankle_torque(0.0, 0.0, 9.0, 5.0)
    assert not calm["step_needed"] and calm["tau_roll"] == 5.0
    edge = al.limit_ankle_torque(0.0, 0.0, 9.0, 45.0)               # more roll than the foot can take
    assert edge["step_needed"] and abs(edge["tau_roll"]) <= al.MASS_NOW * al.G * 0.075
    heavy = al.limit_ankle_torque(math.radians(20), math.radians(10), 70.0, 30.0)
    assert heavy["motor"] <= 0.6 * al.RS03_PEAK + 1e-6 and heavy["step_needed"]


@needs_mujoco
def test_revc_leg_workspace_gate():                     # P1.2
    import clearance_yuhou01 as clearance
    sweep = clearance.joint_sweep(check.SPECS["c"])
    targets = {"l_hip_yaw_joint": (-25, 25), "l_hip_roll_joint": (-12, 25), "l_hip_pitch_joint": (-100, 30),
               "l_ankle_pitch_joint": (-40, 25), "l_ankle_roll_joint": (-15, 15)}
    for joint, (lo, hi) in targets.items():
        free_lo, free_hi = sweep[joint][2:4]
        assert free_lo <= lo + 1 and free_hi >= hi - 1, joint
    gaps = clearance.envelope_gaps(check.SPECS["c"])
    assert all(v[0] >= 5 for k, v in gaps.items() if "shank" not in k[0])


@needs_mujoco
def test_revc_single_support_gate():                    # P1.5
    import statics_yuhou01 as statics
    _, rows = statics.run(check.SPECS["c"], (0.0, 3.0), verbose=False)
    hip = check.SPECS["c"].ACT["RS04x2"]
    assert rows[0.0]["l_hip_roll_joint"] <= 35.0 * 2 * 0.9           # static load within the enclosed rating
    assert rows[3.0]["l_hip_roll_joint"] <= 0.6 * hip[1]              # push within 0.6 of peak


# Rev.C Phase 2 (docs/engineering/yuhou01_revc_phase2.md)

@needs_mujoco
def test_revc2_up_to_date_and_proportions():
    import mujoco
    from yuhou01c2_mjcf import OUT, mjcf
    assert OUT.read_text() == mjcf()
    m = check.load(check.SPECS["c2"])
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    reach = d.body("l_shoulder_pitch_link").xpos[2] - d.site("l_middle_tip").xpos[2]
    span = 2 * (d.body("l_shoulder_pitch_link").xpos[1] + reach)
    assert 1.74 <= span <= 1.76                                    # 1,750 mm target


@needs_mujoco
def test_revc2_reachability():
    import reach_yuhou01 as reach
    m, d, nested = reach.setup(check.SPECS["c2"])
    for name, (target, both, waist) in reach.TARGETS.items():
        if "cross-body" in name and not waist:
            continue                                               # cross-body reach needs the waist, as tested next
        err, hits, _, _ = reach.solve(m, d, nested, target, both, waist, seeds=30)
        assert err <= reach.TOL and not hits, name


@needs_mujoco
def test_revc2_hand_grasp_and_fingertip():
    import hand_rig
    _, slip = hand_rig.grasp(2.0)
    assert slip < 0.01                                             # 2 kg cylinder held by friction alone
    assert check.SPECS["c2"].ACT["FINGER"][0] / hand_rig.fingertip_lever(-45.0) >= 10.0


@needs_mujoco
def test_revc2_arm_sizing():
    import mujoco
    import phase2_yuhou01c as sizing
    m = check.load(check.SPECS["c2"])
    d = mujoco.MjData(m)
    d.qpos[m.joint("l_shoulder_pitch_joint").qposadr[0]] = -1.5708
    mujoco.mj_forward(m, d)
    t = sizing.torques(m, d, 2.0)
    act = check.SPECS["c2"].ACT
    assert t["shoulder_pitch"] <= 0.7 * act["RS04"][0] and t["elbow"] <= 0.7 * act["RS03"][0]
