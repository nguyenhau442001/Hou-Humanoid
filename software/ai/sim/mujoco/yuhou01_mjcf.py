#!/usr/bin/env python3
"""YuHou-01, the human-size humanoid (1.74 m, about 48 kg), as a MuJoCo model. Simulation only: no CAD yet, so this
file is the single source of the dimensions, the mass budget and the assumed actuators, and yuhou01.xml is generated
from it.

Dimensions: segment heights of a 1.74 m adult (Drillis and Contini ratios), shoulders widened for the A3 look.
Shell: the A+ look, a plump YuHou-00 Design C (rounded boxes, navy joint drums, orange accents, oval LED eyes), as
visual-only geoms; mass and contact stay on the simple geoms, hidden in group 3.
Actuators: never bought, taken from the RobStride datasheets (rated / peak torque, mass):
    RS04  40 / 120 Nm, 1.42 kg    hip roll, hip pitch, knee, waist yaw
    RS03  20 /  60 Nm, 0.88 kg    hip yaw, ankle roll, shoulder pitch and roll
    RS02   6 /  17 Nm, 0.41 kg    shoulder yaw, elbow, neck
The ankle pitch is two RS03 driving the foot through a parallel linkage, modelled as one joint with twice the torque.

    python3 sim/mujoco/yuhou01_mjcf.py           # writes yuhou01.xml
    python3 sim/mujoco/yuhou01_mjcf.py --check   # exit 1 if yuhou01.xml is out of date
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "yuhou01.xml"

H = 1.74
HIP_Z, KNEE_Z, ANKLE_Z = 0.922, 0.496, 0.075        # joint heights above the sole, standing straight
HIP_Y, SHOULDER_Y = 0.100, 0.235
WAIST_Z, SHOULDER_Z, NECK_Z = 0.100, 0.400, 0.458   # above the pelvis origin / the waist joint
UPPER_ARM, FOREARM = 0.310, 0.250
PELVIS_BOX, TORSO_BOX, HEAD_BOX = "0.09 0.15 0.07", "0.11 0.17 0.21", "0.13 0.15 0.12"   # mass geoms, half sizes
FOOT_BOX = "0.13 0.05 0.02"
MODEL = "yuhou01"
HEAD_H = 0.26                                        # head height above the neck pitch axis

ACT = {  # rated Nm, peak Nm, then the stiff position-hold gains kp, kv of check_yuhou01.py
    "RS04": (40.0, 120.0, 800.0, 20.0),
    "RS03": (20.0, 60.0, 400.0, 10.0),
    "2xRS03": (40.0, 120.0, 800.0, 20.0),
    "RS02": (6.0, 17.0, 40.0, 1.0),
}

# joint: (axis, lower deg, upper deg, actuator), left side; the right side mirrors roll and yaw
LEG = [("hip_yaw", "0 0 1", -45, 45, "RS03"), ("hip_roll", "1 0 0", -30, 45, "RS04"),
       ("hip_pitch", "0 1 0", -120, 40, "RS04"), ("knee", "0 1 0", 0, 150, "RS04"),
       ("ankle_pitch", "0 1 0", -50, 30, "2xRS03"), ("ankle_roll", "1 0 0", -20, 20, "RS03")]
ARM = [("shoulder_pitch", "0 1 0", -180, 60, "RS03"), ("shoulder_roll", "1 0 0", -10, 180, "RS03"),
       ("shoulder_yaw", "0 0 1", -90, 90, "RS02"), ("elbow", "0 1 0", -145, 0, "RS02")]
BODY = [("waist_yaw", "0 0 1", -90, 90, "RS04"), ("neck_yaw", "0 0 1", -80, 80, "RS02"),
        ("neck_pitch", "0 1 0", -30, 40, "RS02")]

# kg per link, actuators included (see the docstring for which actuator sits where)
MASS = {"pelvis": 5.2, "hip_yaw": 2.0, "hip_roll": 2.0, "thigh": 3.6, "shank": 2.6, "ankle": 0.2, "foot": 1.0,
        "torso": 10.5, "shoulder_pitch": 1.1, "shoulder_roll": 0.6, "upper_arm": 1.0, "forearm": 0.8,
        "neck": 0.3, "head": 1.7}

WHITE, NAVY = "0.93 0.95 0.96 1", "0.18 0.29 0.48 1"


MESHES = {}
SMILE = [(0.152, -0.02, 0.07), (0.153, -0.007, 0.063), (0.153, 0.007, 0.063), (0.152, 0.02, 0.07)]


RB_RES = 16                                           # supersphere resolution of the rounded boxes


def g(kind, size, pos, mat, shape="0.4 0.4", **kw):
    if kind == "rbox":                                # rounded box: a supersphere mesh, size = half extents; shape =
        name = "rb_" + size.replace(" ", "_").replace(".", "")      # its exponents (e, n), 1 = round, 0 = square
        name += "" if shape == "0.4 0.4" else "_s" + shape.replace(" ", "_").replace(".", "")
        MESHES[name] = f'<mesh name="{name}" builtin="supersphere" params="{RB_RES} {shape}" scale="{size}"/>'
        kind, size, kw = "mesh", None, {"mesh": name, **kw}
    if size is None:
        extra = "".join(f' {k}="{v}"' for k, v in kw.items())
        at = f' pos="{pos}"' if pos else ""
        return f'<geom class="vis" type="{kind}"{at} material="{mat}"{extra}/>'
    extra = "".join(f' {k}="{v}"' for k, v in kw.items())
    at = f' pos="{pos}"' if pos else ""
    return f'<geom class="vis" type="{kind}" size="{size}"{at} material="{mat}"{extra}/>'


def shell(body, s):
    """The A+ shell (the plump YuHou-00 Design C look): rounded-box shell, navy drums at the joints, orange collar,
    ear pods, shoulder caps, knee pads and heel tabs, oval LED eyes on a navy visor. Visual geoms only (no mass, no
    contact), per link; s = +1 left, -1 right."""
    ys = lambda v: f"{v * s:.3f}"                                       # noqa: E731
    shapes = {
        "pelvis": [g("rbox", "0.105 0.155 0.075", "0 0 0.025", "white")],
        "torso_link": [g("rbox", "0.1 0.14 0.03", "0 0 0.02", "navy"),
                       g("rbox", "0.11 0.15 0.08", "0 0 0.11", "white"),
                       g("rbox", "0.13 0.175 0.16", "0 0 0.29", "white"),
                       g("cylinder", "0.08 0.012", "0 0 0.452", "orange"),
                       g("rbox", "0.006 0.055 0.03", "0.13 0 0.2", "grey"),
                       g("rbox", "0.004 0.046 0.022", "0.134 0 0.2", "visor"),
                       g("box", "0.002 0.032 0.003", "0.138 0 0.2", "cyan"),
                       g("rbox", "0.004 0.03 0.021", "0.131 -0.095 0.35", "red"),
                       g("sphere", "0.009", "0.134 -0.095 0.35", "yellow")],
        "neck_link": [g("cylinder", "0.05 0.04", "0 0 -0.005", "navy")],
        "head_link": [g("rbox", "0.145 0.17 0.13", "0 0 0.13", "white"),
                      g("rbox", "0.02 0.135 0.078", "0.13 0 0.112", "visor"),
                      g("rbox", "0.006 0.05 0.01", "0.142 0 0.225", "black"),
                      *[g("ellipsoid", "0.004 0.036 0.044", f"0.15 {y} 0.122", "glow") for y in (0.058, -0.058)],
                      *[g("ellipsoid", "0.004 0.03 0.037", f"0.152 {y} 0.122", "eye") for y in (0.058, -0.058)],
                      *[g("ellipsoid", "0.004 0.013 0.017", f"0.154 {y} 0.115", "visor") for y in (0.058, -0.058)],
                      *[g("sphere", "0.006", f"0.156 {y - 0.01:.3f} 0.136", "highlight") for y in (0.058, -0.058)],
                      *[g("capsule", "0.0045", None, "eye", fromto=" ".join(map(str, a + b)))
                        for a, b in zip(SMILE, SMILE[1:])],
                      *[g("cylinder", "0.048 0.014", f"0 {y} 0.115", "orange", euler="90 0 0")
                        for y in (0.172, -0.172)],
                      *[g("cylinder", "0.03 0.006", f"0 {y} 0.115", "navy", euler="90 0 0") for y in (0.187, -0.187)]],
        "hip_roll_link": [g("rbox", "0.07 0.06 0.06", "0 0 -0.02", "navy")],
        "thigh_link": [g("rbox", "0.078 0.076 0.17", "0 0 -0.21", "white")],
        "shank_link": [g("cylinder", "0.058 0.062", "0 0 0", "navy", euler="90 0 0"),
                       g("rbox", "0.012 0.042 0.036", "0.06 0 0.005", "orange"),
                       g("rbox", "0.07 0.07 0.15", "0 0 -0.2", "white"),
                       g("cylinder", "0.062 0.028", "0 0 -0.39", "navy")],
        "foot_link": [g("cylinder", "0.052 0.02", "0 0 -0.01", "white"),
                      g("rbox", "0.14 0.07 0.04", "0.035 0 -0.035", "white"),
                      g("rbox", "0.146 0.075 0.012", "0.035 0 -0.063", "navy"),
                      g("rbox", "0.012 0.03 0.014", "-0.108 0 -0.045", "orange")],
        "shoulder_pitch_link": [g("cylinder", "0.075 0.045", "0 0 0", "white", euler="90 0 0"),
                                g("cylinder", "0.068 0.008", f"0 {ys(0.05)} 0", "orange", euler="90 0 0")],
        "upper_arm_link": [g("rbox", "0.056 0.056 0.11", "0 0 -0.17", "white")],
        "forearm_link": [g("cylinder", "0.05 0.05", "0 0 0", "navy", euler="90 0 0"),
                         g("rbox", "0.05 0.05 0.09", "0 0 -0.13", "white"),
                         g("cylinder", "0.043 0.016", "0 0 -0.235", "navy"),
                         g("rbox", "0.04 0.048 0.06", "0 0 -0.3", "white")],
    }
    return "".join(shapes.get(body, []))


MATERIALS = """
    <material name="white" rgba="0.93 0.95 0.96 1" specular="0.4" shininess="0.6"/>
    <material name="pearl" rgba="0.86 0.89 0.92 1" specular="0.4" shininess="0.6"/>
    <material name="navy" rgba="0.18 0.29 0.48 1" specular="0.3" shininess="0.4"/>
    <material name="orange" rgba="0.94 0.48 0.24 1" specular="0.3" shininess="0.4"/>
    <material name="grey" rgba="0.79 0.82 0.86 1"/>
    <material name="visor" rgba="0.04 0.07 0.15 1" specular="0.9" shininess="0.95" reflectance="0.2"/>
    <material name="cyan" rgba="0.5 0.85 1 1" emission="1"/>
    <material name="red" rgba="0.85 0.15 0.11 1"/>
    <material name="eye" rgba="0.42 0.8 1 1" emission="0.55"/>
    <material name="glow" rgba="0.62 0.84 0.95 1" emission="0.4"/>
    <material name="highlight" rgba="1 1 1 1" emission="1"/>
    <material name="black" rgba="0.02 0.02 0.03 1" specular="0.8" shininess="0.9"/>
    <material name="yellow" rgba="1 0.87 0 1" emission="0.5"/>
    <texture name="grid" type="2d" builtin="checker" rgb1="0.78 0.8 0.83" rgb2="0.72 0.74 0.77" width="512"
             height="512"/>
    <material name="floor" texture="grid" texrepeat="8 8" reflectance="0.1"/>"""


def dress(xml):
    """Collision/mass geoms go to group 3 (hidden); each body gets its A3 shell after its joint."""
    xml = re.sub(r'(<geom [^>]*?mass="[^"]+"[^>]*?)\s+rgba="[0-9. ]+"/>', r'\1 class="col"/>', xml)

    def add(m):
        name = m.group(1)
        side = -1 if name.startswith("r_") else 1
        base = name[2:] if name[:2] in ("l_", "r_") else name
        return m.group(0) + shell(base, side)
    MESHES.clear()
    xml = re.sub(r'<body name="(\w+)"[^>]*>(?:<joint [^>]*/>|<freejoint [^>]*/>)?', add, xml)
    return xml.replace("<!--MESHES-->", "\n    ".join(MESHES[k] for k in sorted(MESHES)))


def joint(name, axis, lo, hi, side):
    s = -1 if side == "r" and axis in ("1 0 0", "0 0 1") else 1
    lo, hi = (lo, hi) if s > 0 else (-hi, -lo)
    return f'<joint name="{name}" axis="{axis}" range="{lo} {hi}"/>'


def leg(side, y):
    j = {n: joint(f"{side}_{n}_joint", a, lo, hi, side) for n, a, lo, hi, _ in LEG}
    m = MASS
    thigh, shank = HIP_Z - KNEE_Z, KNEE_Z - ANKLE_Z
    return f"""
    <body name="{side}_hip_yaw_link" pos="0 {y} 0">{j['hip_yaw']}
      <geom type="cylinder" size="0.055 0.03" pos="0 0 0.02" mass="{m['hip_yaw']}" rgba="{NAVY}"/>
      <body name="{side}_hip_roll_link">{j['hip_roll']}
        <geom type="cylinder" size="0.06 0.03" euler="0 90 0" mass="{m['hip_roll']}" rgba="{NAVY}"/>
        <body name="{side}_thigh_link">{j['hip_pitch']}
          <geom type="capsule" fromto="0 0 -0.03 0 0 -{thigh - 0.05:.3f}" size="0.075" mass="{m['thigh']}"
                rgba="{WHITE}"/>
          <body name="{side}_shank_link" pos="0 0 -{thigh:.3f}">{j['knee']}
            <geom type="capsule" fromto="0 0 -0.03 0 0 -{shank - 0.06:.3f}" size="0.06" mass="{m['shank']}"
                  rgba="{WHITE}"/>
            <body name="{side}_ankle_link" pos="0 0 -{shank:.3f}">{j['ankle_pitch']}
              <geom type="sphere" size="0.03" mass="{m['ankle']}" rgba="{NAVY}"/>
              <body name="{side}_foot_link">{j['ankle_roll']}
                <geom name="{side}_foot" type="box" size="{FOOT_BOX}" pos="0.03 0 -{ANKLE_Z - 0.02:.3f}"
                      mass="{m['foot']}" friction="1.0 0.02 0.01" rgba="{NAVY}"/>
                <site name="{side}_sole" pos="0.03 0 -{ANKLE_Z:.3f}"/>
              </body>
            </body>
          </body>
        </body>
      </body>
    </body>"""


def arm(side, y):
    j = {n: joint(f"{side}_{n}_joint", a, lo, hi, side) for n, a, lo, hi, _ in ARM}
    m = MASS
    return f"""
      <body name="{side}_shoulder_pitch_link" pos="0 {y} {SHOULDER_Z}">{j['shoulder_pitch']}
        <geom type="sphere" size="0.07" mass="{m['shoulder_pitch']}" rgba="{WHITE}"/>
        <body name="{side}_shoulder_roll_link">{j['shoulder_roll']}
          <geom type="cylinder" size="0.045 0.03" pos="0 0 -0.06" mass="{m['shoulder_roll']}" rgba="{NAVY}"/>
          <body name="{side}_upper_arm_link">{j['shoulder_yaw']}
            <geom type="capsule" fromto="0 0 -0.08 0 0 -{UPPER_ARM - 0.04:.3f}" size="0.05" mass="{m['upper_arm']}"
                  rgba="{WHITE}"/>
            <body name="{side}_forearm_link" pos="0 0 -{UPPER_ARM}">{j['elbow']}
              <geom type="capsule" fromto="0 0 -0.03 0 0 -{FOREARM + 0.12:.3f}" size="0.045"
                    mass="{m['forearm']}" rgba="{WHITE}"/>
            </body>
          </body>
        </body>
      </body>"""


def actuators():
    out = []
    names = [(f"{s}_{n}_joint", a) for s in "lr" for n, *_, a in LEG]
    names += [(f"{s}_{n}_joint", a) for s in "lr" for n, *_, a in ARM]
    names += [(f"{n}_joint", a) for n, *_, a in BODY]
    for name, a in names:
        _, peak, kp, kv = ACT[a]
        out.append(f'    <position name="{name}" joint="{name}" kp="{kp}" kv="{kv}" forcerange="-{peak} {peak}"/>')
    return "\n".join(out)


def mjcf():
    j = {n: joint(f"{n}_joint", a, lo, hi, "l") for n, a, lo, hi, _ in BODY}
    return dress(f"""<!-- generated by {MODEL}_mjcf.py: do not edit by hand -->
<mujoco model="{MODEL}">
  <compiler angle="degree" inertiafromgeom="true"/>
  <option timestep="0.002" integrator="implicitfast"/>
  <default>
    <geom contype="1" conaffinity="0" condim="3"/>
    <joint damping="0.5" armature="0.02"/>
    <default class="col"><geom group="3" rgba="0.6 0.6 0.6 0.4"/></default>
    <default class="vis"><geom contype="0" conaffinity="0" group="1" mass="0"/></default>
  </default>
  <asset>{MATERIALS}
    <!--MESHES-->
  </asset>
  <visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/></visual>
  <worldbody>
    <light pos="1.5 -1.5 4" dir="-0.35 0.35 -1" diffuse="0.8 0.8 0.8" castshadow="true"/>
    <light pos="-2 2 3" dir="0.5 -0.5 -0.6" diffuse="0.35 0.35 0.4" castshadow="false"/>
    <geom name="floor" type="plane" size="10 10 0.1" contype="0" conaffinity="1" material="floor"/>
    <body name="pelvis" pos="0 0 {HIP_Z}">
      <freejoint name="root"/>
      <site name="imu" pos="0 0 0.05"/>
      <geom type="box" size="{PELVIS_BOX}" pos="0 0 0.04" mass="{MASS['pelvis']}" rgba="{WHITE}"/>
{leg('l', HIP_Y)}
{leg('r', -HIP_Y)}
    <body name="torso_link" pos="0 0 {WAIST_Z}">{j['waist_yaw']}
      <geom type="box" size="{TORSO_BOX}" pos="0 0 {float(TORSO_BOX.split()[2]) + 0.02:g}" mass="{MASS['torso']}"
            rgba="{WHITE}"/>
{arm('l', SHOULDER_Y)}
{arm('r', -SHOULDER_Y)}
      <body name="neck_link" pos="0 0 {NECK_Z}">{j['neck_yaw']}
        <geom type="cylinder" size="0.04 0.03" pos="0 0 -0.02" mass="{MASS['neck']}" rgba="{NAVY}"/>
        <body name="head_link">{j['neck_pitch']}
          <geom type="box" size="{HEAD_BOX}" pos="0 0 {HEAD_H / 2:g}" mass="{MASS['head']}" rgba="{WHITE}"/>
          <site name="head_top" pos="0 0 {HEAD_H:g}"/>
        </body>
      </body>
    </body>
    </body>
  </worldbody>
  <actuator>
{actuators()}
  </actuator>
</mujoco>
""")


def main():
    text = mjcf()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.name} is out of date: run yuhou01_mjcf.py")
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
