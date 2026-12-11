#!/usr/bin/env python3
"""YuHou-01 Rev.C, Phase 2 (upper body), as a MuJoCo model. Builds on the Phase 1 model (yuhou01c_mjcf.py) and changes
only the arms, wrists and hands; the pelvis, legs, lower-body actuators and the Phase 1 file yuhou01c.xml stay as they
are.
Plan and hand calculations: docs/engineering/yuhou01_revc_phase2_plan.md;
results: docs/engineering/yuhou01_revc_phase2.md.

- Arm: upper arm 290 mm, forearm 220 mm (elbow to wrist centre), wrist centre to fingertip 180 mm: arm span 1,750 mm
  with the shoulder joints unchanged (370 mm apart).
- Actuators: shoulder pitch RS04 (35 / 120 Nm, enclosed rating); shoulder roll, shoulder yaw and elbow RS03
  (20 / 60 Nm).
- Wrist: pitch (flexion, about x) and yaw (deviation, about y), driven by two Dynamixel XM430-W350-R (4.1 Nm stall,
  0.82 Nm continuous at 20 % of stall, 82 g, RS-485) in the forearm, in place of the first choice of two RS00 (310 g):
  0.91 kg less for both arms. Through a parallel linkage, modelled as two fixed tendons
  (motor angle = 1.5 x (pitch +- yaw)).
- Hand: palm 85 x 80 x 30 mm, fingers 90 mm (40 + 28 + 22; 72 mm fingers could not hold a 50 mm cylinder); four
  fingers, each with 3 joints coupled to one actuator (linkage-driven: the middle and
  tip joints follow the knuckle through equality constraints); thumb with opposition and flexion actuators, its tip
  joint coupled to flexion. Six hand actuators, torque-limited: fingers 1.7 Nm (10 N at a fingertip at 45 deg per
  joint, plus 10 % linkage loss), thumb opposition 0.4 Nm.
- No forearm roll: the 2-DoF wrist of the brief has none.

    python3 sim/mujoco/yuhou01c2_mjcf.py           # writes yuhou01c2.xml
    python3 sim/mujoco/yuhou01c2_mjcf.py --check   # exit 1 if yuhou01c2.xml is out of date
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yuhou01_mjcf as A  # noqa: E402
import yuhou01c_mjcf as C  # noqa: E402

PHASE1_SHELL = C.shell

OUT = HERE / "yuhou01c2.xml"
H = A.H
g = A.g
UPPER_ARM, FOREARM = 0.290, 0.220
WRIST_RATIO = 1.5
FINGERS = (("index", 0.030), ("middle", 0.010), ("ring", -0.010), ("little", -0.030))
PROX, MID, DIST = 0.040, 0.028, 0.022                 # finger segment lengths, m (90 mm finger)
PALM_LEN = 0.080                                      # wrist centre 10 mm above the palm, palm 70 mm + knuckle

ACT = {**C.ACT, "XM430": (0.82, 4.1, 20.0, 0.5), "FINGER": (1.7, 2.3, 6.0, 0.06), "THUMB_OPP": (0.4, 0.6, 2.0, 0.02)}
ARM = [("shoulder_pitch", "0 1 0", -180, 60, "RS04"), ("shoulder_roll", "1 0 0", -60, 165, "RS03"),
       ("shoulder_yaw", "0 0 1", -90, 90, "RS03"), ("elbow", "0 1 0", -145, 0, "RS03"),
       *[(f"{f}_mcp", "1 0 0", -90, 10, "FINGER") for f, _ in FINGERS],
       ("thumb_opp", "0 0 1", -90, 0, "THUMB_OPP"), ("thumb_mcp", "1 0 0", -80, 10, "FINGER")]
WRIST = [("wrist_pitch", "1 0 0", -70, 60), ("wrist_yaw", "0 1 0", -25, 30)]
COUPLED = [*[(f"{f}_pip", f"{f}_mcp", 1.0) for f, _ in FINGERS], *[(f"{f}_dip", f"{f}_pip", 0.8) for f, _ in FINGERS],
           ("thumb_ip", "thumb_mcp", 0.9)]
MASS = {**C.MASS, "torso": C.MASS["torso"] + 2 * (1.42 - 0.88),            # shoulder pitch RS04 instead of RS03
        "shoulder_pitch": 1.1, "shoulder_roll": 1.1, "upper_arm": 1.4, "wrist": 0.05,
        "forearm": round(1.1 - 2 * (0.310 - 0.082), 3),                    # two XM430 (82 g) instead of two RS00
        "palm": 0.36, "proximal": 0.02, "middle": 0.012, "distal": 0.008}


def jnt(name, side, axis, lo, hi):
    return A.joint(f"{side}_{name}_joint", axis, lo, hi, side)


def finger(side, name, x):
    rng = {"mcp": (-90, 10), "pip": (-100, 5), "dip": (-90, 5)}
    m = MASS
    return f"""
              <body name="{side}_{name}_proximal" pos="{x} 0 -{PALM_LEN:.3f}">{jnt(f"{name}_mcp", side, "1 0 0", *rng["mcp"])}
                <geom type="capsule" fromto="0 0 0 0 0 -{PROX}" size="0.009" mass="{m['proximal']}" rgba="{A.NAVY}"/>
                <body name="{side}_{name}_middle" pos="0 0 -{PROX}">{jnt(f"{name}_pip", side, "1 0 0", *rng["pip"])}
                  <geom type="capsule" fromto="0 0 0 0 0 -{MID}" size="0.0085" mass="{m['middle']}" rgba="{A.NAVY}"/>
                  <body name="{side}_{name}_distal" pos="0 0 -{MID}">{jnt(f"{name}_dip", side, "1 0 0", *rng["dip"])}
                    <geom type="capsule" fromto="0 0 0 0 0 -{DIST}" size="0.008" mass="{m['distal']}"
                          friction="1.0 0.02 0.01" rgba="{A.NAVY}"/>
                    <site name="{side}_{name}_tip" pos="0 0 -{DIST + 0.008:.3f}"/>
                  </body>
                </body>
              </body>"""


def thumb(side):
    s = 1 if side == "l" else -1
    m = MASS
    return f"""
              <body name="{side}_thumb_base" pos="0.035 {-0.012 * s:.3f} -0.03">{
                  jnt("thumb_opp", side, "0 0 1", -90, 0)}
                <geom type="sphere" size="0.012" mass="{m['proximal']}" rgba="{A.NAVY}"/>
                <body name="{side}_thumb_proximal" euler="0 -35 0">{jnt("thumb_mcp", side, "1 0 0", -80, 10)}
                  <geom type="capsule" fromto="0 0 0 0 0 -0.035" size="0.01" mass="{m['middle']}" rgba="{A.NAVY}"/>
                  <body name="{side}_thumb_distal" pos="0 0 -0.035">{jnt("thumb_ip", side, "1 0 0", -80, 10)}
                    <geom type="capsule" fromto="0 0 0 0 0 -0.028" size="0.009" mass="{m['distal']}"
                          friction="1.0 0.02 0.01" rgba="{A.NAVY}"/>
                    <site name="{side}_thumb_tip" pos="0 0 -0.036"/>
                  </body>
                </body>
              </body>"""


def hand(side):
    """Hand on its own (also used by the grasp rig): palm faces -y on the left hand, +y on the right."""
    s = 1 if side == "l" else -1
    return f"""
            <body name="{side}_hand_link">{jnt("wrist_yaw", side, *WRIST[1][1:])}
              <geom type="box" size="0.042 0.015 0.033" pos="0 0 -0.059" mass="{MASS['palm']}" rgba="{A.WHITE}"
                    friction="1.0 0.02 0.01"/>
              <site name="{side}_palm" pos="0 {-0.03 * s:.3f} -0.055"/>{
                  ''.join(finger(side, f, x) for f, x in FINGERS)}{thumb(side)}
            </body>"""


def arm(side, y):
    j = {n: A.joint(f"{side}_{n}_joint", a, lo, hi, side) for n, a, lo, hi, _ in ARM[:4]}
    m = MASS
    return f"""
      <body name="{side}_shoulder_pitch_link" pos="0 {y} {A.SHOULDER_Z}">{j['shoulder_pitch']}
        <geom type="sphere" size="0.07" mass="{m['shoulder_pitch']}" rgba="{A.WHITE}"/>
        <body name="{side}_shoulder_roll_link">{j['shoulder_roll']}
          <geom type="cylinder" size="0.05 0.035" pos="0 0 -0.07" mass="{m['shoulder_roll']}" rgba="{A.NAVY}"/>
          <body name="{side}_upper_arm_link">{j['shoulder_yaw']}
            <geom type="capsule" fromto="0 0 -0.08 0 0 -{UPPER_ARM - 0.05:.3f}" size="0.05" mass="{m['upper_arm']}"
                  rgba="{A.WHITE}"/>
            <body name="{side}_forearm_link" pos="0 0 -{UPPER_ARM}">{j['elbow']}
              <geom type="capsule" fromto="0 0 -0.03 0 0 -{FOREARM - 0.08:.3f}" size="0.042" mass="{m['forearm']}"
                    rgba="{A.WHITE}"/>
              <body name="{side}_wrist_link" pos="0 0 -{FOREARM}">{jnt("wrist_pitch", side, *WRIST[0][1:])}
                <geom type="sphere" size="0.022" mass="{m['wrist']}" rgba="{A.NAVY}"/>{hand(side)}
              </body>
            </body>
          </body>
        </body>
      </body>"""


def arm_envelopes(body, s):
    """Real actuator envelopes of the arm (RS04 120 x 56, RS03 106 x 56, XM430 28.5 x 46.5 x 34 mm), collision-only."""
    y = lambda v: f"{v * s:.3f}"                                        # noqa: E731
    shapes = {
        "torso_link": [C.env("cylinder", "0.06 0.028", f"0 {v} {A.SHOULDER_Z}", "RS04", euler="90 0 0")
                       for v in (0.097, -0.097)],                                       # shoulder pitch, both sides
        "shoulder_pitch_link": [C.env("cylinder", "0.053 0.028", "0 0 -0.02", "RS03", euler="0 90 0")],  # sh. roll
        "shoulder_roll_link": [C.env("cylinder", "0.053 0.028", "0 0 -0.108", "RS03")],                # sh. yaw
        "upper_arm_link": [C.env("cylinder", "0.053 0.028", "0 0 -0.20", "RS03", euler="90 0 0")],  # elbow (+ rod)
        "forearm_link": [C.env("box", "0.017 0.01425 0.02325", f"0.0 {y(0.02)} -0.09", "XM430"),   # wrist XM430 a
                         C.env("box", "0.017 0.01425 0.02325", f"0.0 {y(-0.02)} -0.09", "XM430")],  # wrist XM430 b
    }
    return "".join(shapes.get(body, []))


def shell(body, s):
    """Phase 2 arm and hand shells: functional covers over the new links, no cosmetic work yet."""
    return arm_shell(body, s) + arm_envelopes(body, s)


def finger_shell(body):
    """Navy capsules over each finger segment, the same as its collision capsule: every segment shows, not only the
    tips (the collision capsules sit in the hidden group 3)."""
    if body.endswith("thumb_base"):
        return g("sphere", "0.012", "0 0 0", "navy")
    length, r = {"thumb_proximal": (0.035, 0.01), "thumb_distal": (0.028, 0.009), "proximal": (PROX, 0.009),
                 "middle": (MID, 0.0085), "distal": (DIST, 0.008)}[
        next(k for k in ("thumb_proximal", "thumb_distal", "proximal", "middle", "distal") if body.endswith(k))]
    return g("capsule", f"{r:g}", None, "navy", fromto=f"0 0 0 0 0 {-length:g}")


def arm_shell(body, s):
    y = lambda v: f"{v * s:.3f}"                                        # noqa: E731
    new = {
        "upper_arm_link": [g("rbox", "0.055 0.05 0.095", "0 0 -0.175", "white")],
        "forearm_link": [g("cylinder", "0.048 0.045", "0 0 0", "navy", euler="90 0 0"),
                         g("rbox", "0.047 0.045 0.075", "0 0 -0.11", "white"),
                         g("cylinder", "0.034 0.008", "0 0 -0.185", "navy")],   # ends 27 mm above the wrist
        "wrist_link": [g("sphere", "0.026", "0 0 0", "navy")],
        "hand_link": [g("rbox", "0.044 0.017 0.033", "0 0 -0.059", "white"),       # starts 26 mm below it
                      g("rbox", "0.036 0.003 0.026", f"0 {y(-0.018)} -0.059", "grey")],
    }
    if body in new:
        return "".join(new[body])
    if "thumb" in body or any(k in body for k in ("proximal", "middle", "distal")):
        return finger_shell(body)

    return PHASE1_SHELL(body, s)


def wrist_tendons():
    ten, act = [], []
    for side in "lr":
        for k, sign in (("a", 1), ("b", -1)):
            t = f"{side}_wrist_{k}"
            ten.append(f'    <fixed name="{t}"><joint joint="{side}_wrist_pitch_joint" coef="{WRIST_RATIO}"/>'
                       f'<joint joint="{side}_wrist_yaw_joint" coef="{sign * WRIST_RATIO}"/></fixed>')
            rated, peak, kp, kv = ACT["XM430"]
            act.append(f'    <position name="{t}" tendon="{t}" kp="{kp}" kv="{kv}" forcerange="-{peak} {peak}"/>')
    return "\n".join(ten), "\n".join(act)


def couplings():
    eq = []
    for side in "lr":
        for follower, leader, ratio in COUPLED:
            eq.append(f'    <joint joint1="{side}_{follower}_joint" joint2="{side}_{leader}_joint" '
                      f'polycoef="0 {ratio} 0 0 0"/>')
    return "  <equality>\n" + "\n".join(eq) + "\n  </equality>\n"


# Touch volume, half-size, m: the sole box (0.14 x 0.055) + 10 mm, so corner contacts never sit on the site edge
# (with an exact-size pad a 0.02 deg tilt at "home" dropped half of the weight).
SOLE_PAD = "0.15 0.065 0.012"


def sensors(xml):
    """What the real robot can measure, for RL observations: an IMU on the pelvis (the existing "imu" site) and a
    touch pad under each sole. The pad is a box site around the foot collision box's sole, 10 mm larger: a touch
    sensor only counts contacts inside its site, so the point site at the sole centre would miss the corners."""
    for s in "lr":
        sole = f'<site name="{s}_sole" pos="0.03 0 -0.075"/>'
        xml = xml.replace(sole, sole + f'<site name="{s}_foot_touch" type="box" size="{SOLE_PAD}" '
                                       f'pos="0.03 0 -0.075" rgba="0 0 0 0"/>')
    block = ['  <sensor>',
             '    <framequat name="imu_quat" objtype="site" objname="imu"/>',
             '    <gyro name="imu_gyro" site="imu"/>',
             '    <accelerometer name="imu_acc" site="imu"/>',
             '    <velocimeter name="imu_linvel" site="imu"/>',
             '    <touch name="l_foot_touch" site="l_foot_touch"/>',
             '    <touch name="r_foot_touch" site="r_foot_touch"/>',
             '  </sensor>']
    return xml.replace("</mujoco>", "\n".join(block) + "\n</mujoco>")


HOME = {"hip_pitch": -0.25, "knee": 0.50, "ankle_pitch": -0.25}   # rad; hip + knee + ankle = 0 keeps the sole flat


def home_key(xml):
    """The "home" keyframe: knees slightly bent (a straight knee sits at its limit and near a singularity, so a policy
    reset there cannot start a step), the pelvis lowered until the soles touch the floor, and every position
    actuator's target set to its length in that pose, so the robot holds it from the first step."""
    import mujoco
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    for s in "lr":
        for joint, q in HOME.items():
            d.joint(f"{s}_{joint}_joint").qpos = q
    mujoco.mj_kinematics(m, d)
    d.qpos[2] -= min(d.site(f"{s}_sole").xpos[2] for s in "lr")    # sole site = bottom of the foot box
    mujoco.mj_forward(m, d)
    qpos = " ".join(f"{v:.4f}" for v in d.qpos)
    ctrl = " ".join(f"{v:.4f}" for v in d.actuator_length)
    return f'  <keyframe>\n    <key name="home" qpos="{qpos}"\n         ctrl="{ctrl}"/>\n  </keyframe>\n'


OVERRIDES = {"MODEL": "yuhou01c2", "ACT": ACT, "ARM": ARM, "MASS": MASS, "UPPER_ARM": UPPER_ARM, "FOREARM": FOREARM}
RATED = {**C.RATED, **{f"{s}_wrist_{k}": ACT["XM430"][0] for s in "lr" for k in "ab"}}
LEG, BODY = C.LEG, C.BODY


def mjcf():
    saved_over, saved_shell, saved_arm = dict(C.OVERRIDES), C.shell, A.arm
    try:
        C.OVERRIDES.update(OVERRIDES)
        C.shell, A.arm = shell, arm
        xml = C.mjcf()
    finally:
        C.OVERRIDES.clear()
        C.OVERRIDES.update(saved_over)
        C.shell, A.arm = saved_shell, saved_arm
    ten, act = wrist_tendons()
    xml = xml.replace("  </tendon>", f"{ten}\n  </tendon>")
    xml = xml.replace("  </actuator>", f"{act}\n  </actuator>")
    xml = xml.replace("</mujoco>", couplings() + "</mujoco>").replace(
        "<!-- generated by yuhou01c_mjcf.py", "<!-- generated by yuhou01c2_mjcf.py")
    xml = sensors(xml)
    return xml.replace("</mujoco>", home_key(xml) + "</mujoco>")


def main():
    text = mjcf()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.name} is out of date: run yuhou01c2_mjcf.py")
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
