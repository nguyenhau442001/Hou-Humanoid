"""YuHou-01 self-collision: the joint limits let the shells collide (arms pressed to the body, shoulder yaw +-90 deg
with the elbow bent), and the guard between the retarget and the robot keeps every commanded pose clear without
touching poses that were clear already. Skipped where MuJoCo is missing.

    python3 -m pytest software/ros2/src/humanoid_control/test/test_yuhou01_self_collision.py
"""
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE
while REPO.parent != REPO and not (REPO / ".git").exists() and not (REPO / "AGENTS.md").exists():
    REPO = REPO.parent
sys.path.insert(0, str(REPO / "software" / "ai" / "sim" / "mujoco"))
try:
    import collision_guard_yuhou01 as cg
    from check_yuhou01 import SPECS
except ImportError:
    cg = None

needs_mujoco = pytest.mark.skipif(cg is None, reason="MuJoCo not installed")


@needs_mujoco
@pytest.mark.parametrize("rev", ["c", "c2"])
def test_guard_clears_every_boundary_pose(rev):
    r = cg.run(SPECS[rev], verbose=False)
    assert r["raw_hits"] > 0.2 * r["poses"]          # the grid does reach the collisions the guard is for
    assert r["still_hit"] == []
    assert r["changed_clear"] == []


@needs_mujoco
def test_arm_let_down_stops_at_the_pelvis_and_the_other_arm_follows():
    g = cg.Guard(SPECS["c2"])
    target = {"l_shoulder_roll_joint": math.radians(-30), "r_shoulder_roll_joint": math.radians(-60),
              "r_shoulder_pitch_joint": math.radians(-90)}
    assert not g.clear({**cg.cl.STAND, **target})
    out = g(target)
    assert g.clear(out)
    assert g.blocked == {"l_arm"}
    assert math.degrees(out["l_shoulder_roll_joint"]) > 0.0        # stopped outside the pelvis
    for n in ("r_shoulder_roll_joint", "r_shoulder_pitch_joint"):  # right arm out 60 deg and forward: reached
        assert out[n] == pytest.approx(target[n])
    g.reset()
    out = g({"r_shoulder_pitch_joint": math.radians(-90)})       # a clear target alone is passed unchanged
    assert out["r_shoulder_pitch_joint"] == pytest.approx(math.radians(-90))
    assert g.blocked == set()
