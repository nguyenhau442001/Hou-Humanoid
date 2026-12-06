# HOU-01 Rev.C, Phase 1: hip and ankle

Status: Phase 1 implemented in simulation under the conditional approval. Rev.A (`hou01.xml`) and Rev.B (`hou01b.xml`)
are unchanged; Rev.C is `hou01c_mjcf.py` → `hou01c.xml`. Everything below is statics, quasi-statics or kinematics.
**Nothing here shows that Rev.C can walk.** Walking, pushes and thermal behaviour belong to Phase 3.

Reproduce every number on this page:

```zsh
python3 software/ai/sim/mujoco/phase1_hou01c.py                 # P1.1 hip transmission, P1.6 pelvis, P1.7 cables
python3 software/ai/sim/mujoco/clearance_hou01.py --rev c --sweep --envelopes   # P1.2 workspace and envelopes
python3 software/ai/sim/mujoco/ankle_linkage.py                 # P1.3, P1.4 ankle linkage
python3 software/ai/sim/mujoco/statics_hou01.py --rev c         # P1.5 one-foot equilibrium
python3 -m pytest software/ros2/src/humanoid_control/test/test_hou01_mujoco.py   # P1.8 gate tests
```

## Summary

| Gate | Status | Key number |
|---|---|---|
| P1.1 Hip roll actuator and transmission | **open** | RMS load 0.73 of the enclosed rating (target ≤ 0.70); vendor data missing for backlash and inertia |
| P1.2 Hip workspace and collision | pass, with a gait condition | hip yaw ±45°, roll −12° to +44°, pitch −120° to +38°; envelope gaps ≥ 5 mm |
| P1.3 Ankle linkage kinematics | pass | whole workspace reachable, no singularity, transmission angle 36° to 128° |
| P1.4 Ankle torque mapping | **open** | push-off combined with half the edge roll: 0.63 of peak (target ≤ 0.60) |
| P1.5 One-foot static equilibrium | pass | hip roll 50.5 Nm (0.70 of 72 Nm), each ankle motor 4.3 Nm |
| P1.6 Pelvis structure | pass for the frame beam, **open** for bearings | 5.5 MPa, 385 kNm/rad at the hip |
| P1.7 Cables and service | rules set; check in CAD | waist 143 mm loop, hip pitch 128 mm, knee 122 mm |
| P1.8 MuJoCo model and regression | pass | `hou01c.xml`, 4 gate tests, Rev.A and Rev.B unchanged |

## Decisions

### Hip joint spacing: 200 mm

- **Why:** hip roll is the joint that failed in Rev.B, and its load grows with the spacing.
- **Evidence:** same model and layout, only the spacing changed:

| Spacing | One-foot hip roll | Stance roll angle | Swing-leg abduction needed | Pelvis beam stiffness |
|---|---|---|---|---|
| 200 mm | 50.5 Nm | −7.4° | 7° | 385 kNm/rad |
| 220 mm | 55.6 Nm | −8.1° | 6° | 350 kNm/rad |
| 240 mm | 60.6 Nm | −8.9° | 5° | 321 kNm/rad |

  "Swing-leg abduction needed": the lifted leg's hip roll that keeps the two legs apart while the stance hip sways a further
  4° inward.
- **Trade-off:** the gait must lift the swing leg with at least 7° of hip abduction (1–2° more than at 220–240 mm).
  The shanks can still touch at every spacing when one leg is yawed 25° inward while flexed next to the other: the
  controller must keep hip yaw and roll out of that combination.

### Hip actuator layout

- **Why:** the 2:1 belt needs an offset motor, and the motors must clear each other over the whole hip workspace.
- **Layout** (from the hip centre, up = +z): hip roll RS04 160 mm above the hip on the yaw link, belt behind the hip pitch
  motor (x = −80 mm); hip pitch RS04 outboard (centre 78 mm out); hip yaw RS03 260 mm above the hip in the pelvis; waist
  RS04 above them in the lower torso; knee RS04 150 mm below the hip.
- **Evidence:** smallest gap between real-size envelopes (RS04 ⌀120 × 56 mm, RS03 ⌀106 × 56 mm) over a 7 × 7 × 7 grid
  of hip yaw ±25°, roll −12° to +25° and pitch −100° to +30°: 5 mm (thigh to pelvis frame), every other hip pair larger.
- **Trade-off:** the pelvis grows tall: the actuator stack reaches 290 mm above the hip axis, and the hips are about
  430 mm wide over the pitch housings (Rev.B's shell was 350 mm). That is wider than the 340–370 mm look target: the
  mechanism wins, as the approval asked.

## P1.1 Hip roll: RS04 + 2:1 timing belt

Joint torque = actuator torque × 2 × η, with η = 0.9 assumed (belts are usually above 0.95). The RS04 rating depends on
cooling: the datasheet gives 40 Nm with a 345 × 345 mm aluminium heat sink and 35 Nm with 220 × 200 mm. Inside a shell,
the 35 Nm figure is the honest one.

| | Actuator side | Joint side |
|---|---|---|
| Rated torque, enclosed (220 × 200 mm sink) | 35.0 Nm | 63.0 Nm |
| Rated torque, 345 × 345 mm sink | 40.0 Nm | 72.0 Nm |
| Peak torque | 120 Nm | 216 Nm |
| Speed at rated torque (50 rpm; one source says 167 rpm) | 5.2 rad/s | 2.6 rad/s |
| No-load speed (200 rpm) | 20.9 rad/s | 10.5 rad/s |
| Load: one foot, static | 28.1 Nm | 50.5 Nm |
| Load: walking sway, 1.4 m/s² | 31.8 Nm | 57.2 Nm |
| Load: push, 3 m/s² | 36.1 Nm | 64.9 Nm |
| Load: RMS over a walking cycle (assumed duty) | 25.6 Nm | 46.1 Nm |

| Margin | Value | Target | |
|---|---|---|---|
| RMS / enclosed rating | 0.73 | ≤ 0.70 | **fails by 0.03** |
| RMS / 40 Nm rating | 0.64 | ≤ 0.70 | passes only with the large heat sink |
| Static one foot / enclosed rating | 0.80 | ≤ 1.0 | passes |
| Push / peak | 0.30 | ≤ 0.60 | passes |
| Walking speed (0.7 rad/s) / speed at rated torque | 0.27 | ≤ 0.80 | passes |
| Push speed (3 rad/s) / no-load speed | 0.29 | ≤ 0.80 | passes on the assumed curve |

![Hip roll torque-speed envelope, joint side](../images/hou01/revc_hip_roll_envelope.png)

The duty cycle (60 % single support at the sway load, 40 % at 20 Nm) and the curve shape between the published points
are assumptions; a simulated gait and the vendor curve replace them in Phase 3.

Not yet quantified, because the sources found do not publish them: RS04 backlash, output-side inertia and torsional
stiffness. Requirements for the belt stage, to check against vendor data:

- Backlash at the hip roll ≤ 0.1° (1.6 mm at the foot, 0.9 m below): a tensioned belt, no idle gear stage.
- Transmission stiffness at the joint ≥ 10 kNm/rad: 65 Nm then deflects the hip 0.37°, 6 mm at the foot.
- Reflected inertia at the joint = 4 × the actuator's output-side inertia: the controller gains are set against that.

What would close P1.1: cooling that reaches the 40 Nm rating (heat path from the actuator to the pelvis frame), a
measured duty cycle at or below 60 % single support, or an RS04 rated by the vendor for the enclosure.

## P1.2 Hip workspace and collisions

Each leg joint swept alone with the other leg in swing (hip −30°, knee 60°, abducted 8°) and the arms 20° out:

| Joint | Limit | Free of the shell | Rev.C target |
|---|---|---|---|
| Hip yaw | ±45° | ±45° | ±25° |
| Hip roll | −30° to +45° | −12° to +44° | −12° to +25° |
| Hip pitch | −120° to +40° | −120° to +38° | −100° to +30° |
| Knee | 0° to 150° | 0° to 150° | |
| Ankle pitch | −50° to +30° | −50° to +30° | −40° to +25° |
| Ankle roll | ±20° | ±20° | ±15° |

Passed to Phase 2 (arms), not fixed here:

- With the arms hanging 10° out, the forearm hits the outboard hip pitch housing by 30 mm. The arms must rest at least
  20° out, or the shoulders must be wider.
- Waist twist is free only ±15°: the upper arm meets the taller pelvis shell.

## P1.3 and P1.4 Ankle: two RS03 and a parallel linkage

Geometry: cranks of 60 mm on two RS03 300 mm above the ankle, rods to points 60 mm behind the ankle axis and ±50 mm to the
sides. Chosen from 192 geometries by the lowest worst-case motor torque, among those that reach the whole workspace,
keep the transmission angle at or above 35° and have no singularity.

| Kinematics (pitch −40° to +25°, roll ±15°) | Result |
|---|---|
| Reachable | 100 % of the workspace |
| Transmission angle | 36° to 128° (90° at neutral) |
| Crank travel | −54° to +38° |
| det(J) | one sign everywhere: no singularity inside the workspace |
| Condition number of J | ≤ 1.31 |
| Coupling | each motor moves with pitch and roll almost equally (ratio ≤ 0.99): every load is shared, and τ_motor = J⁻ᵀ τ_joint is used for every case |
| Joint torque per 1 Nm on each motor, neutral | 2.00 Nm pitch, or 1.67 Nm roll |

Two motors do not simply give twice the roll torque: roll needs the two motors to push against each other, and at the
workspace corners the mechanical advantage drops.

| Load case (joint, Nm) | Where | Worst motor | / rated 20 Nm | / peak 60 Nm |
|---|---|---|---|---|
| One-foot stance (9 pitch) | whole workspace | 5.2 Nm | 0.26 | 0.09 |
| Roll at the foot-edge limit, 40.5 Nm (55 kg) | pitch ±20° | 29.2 Nm | 1.46 | 0.49 |
| Push-off 49.5 Nm (0.9 Nm/kg) | pitch 0° to +25°, roll ±5° | 25.5 Nm | 1.27 | 0.42 |
| Push-off + half the edge roll | same | 37.6 Nm | 1.88 | **0.63** |

- The foot, not the motors, sets the roll limit: a 150 mm foot can resist at most m·g·w/2 = 37.6 Nm at 51.1 kg
  (40.5 Nm at 55 kg). Beyond that it rolls onto its edge. On one foot the robot can resist about 0.8 m/s² of sideways
  acceleration; more needs a step.
- Push-off lasts about 15 % of a step; with 45 % stance at 5 Nm and 40 % swing near 0, the RMS motor torque is about
  10.5 Nm, 0.52 of rated (an estimate until Phase 3).
- **Open:** the combined case reaches 0.63 of peak. Options: a longer rod lever (larger mechanical advantage, smaller
  transmission angles), a controller limit on roll during push-off, or RS04s at the ankle (+1.1 kg high on the shank).
  Decision needed.

## P1.5 One foot, static equilibrium

The left foot is the base; the stance hip and ankle roll −7.4° so the CoM sits over the foot (13 mm behind its centre);
the right leg is lifted (hip −30°, knee 60°).

| Joint | Static | / rated | / peak |
|---|---|---|---|
| Hip roll (RS04 + 2:1, 72 / 216 Nm) | 50.5 Nm | 0.70 | 0.23 |
| Hip pitch (RS04) | 7.5 Nm | 0.19 | 0.06 |
| Knee (RS04 + 2:1) | 9.0 Nm | 0.13 | 0.04 |
| Ankle, each RS03 through the linkage | 4.3 Nm | 0.21 | 0.07 |
| Rev.B hip roll, for comparison | 55.1 Nm | 1.38 | 0.46 |

`statics_hou01.py` also prints the loads under 1.4 and 3 m/s² of sideways acceleration. Its ankle-roll figures there
exceed the 37.6 Nm foot-edge limit: they describe a foot that has already tipped, not a load to size for.

## P1.6 Pelvis structure

Single support with a dynamic factor of 2: 769 N from the upper body (39.2 kg) into one hip.

| Hip spacing | Moment at the waist | Stress | Deflection | Bending stiffness at the hip |
|---|---|---|---|---|
| 200 mm | 77 Nm | 5.5 MPa | 0.007 mm | 385 kNm/rad |
| 220 mm | 85 Nm | 6.1 MPa | 0.009 mm | 350 kNm/rad |
| 240 mm | 92 Nm | 6.6 MPa | 0.011 mm | 321 kNm/rad |

Assumed central beam: 6061-T6 tube 80 × 40 × 3 mm (yield 276 MPa). The beam is not critical at any spacing; a narrower
spacing makes it stiffer. **Open:** the parts that are critical are the ones without data: actuator output bearings
(radial and moment ratings) and the bolted joints between actuator flanges and frame. Get the RS04 bearing ratings before
CAD.

## P1.7 Cables and service

Cable length change at a joint = offset from the axis × range; service loop = 1.3 × change + 20 mm.

| Joint | Range | Offset | Length change | Service loop |
|---|---|---|---|---|
| Waist yaw | 180° | 30 mm | 94 mm | 143 mm (use a clock-spring or spiral) |
| Hip yaw | 90° | 20 mm | 31 mm | 61 mm |
| Hip roll | 56° | 30 mm | 29 mm | 58 mm |
| Hip pitch | 158° | 30 mm | 83 mm | 128 mm |
| Knee | 150° | 30 mm | 79 mm | 122 mm |
| Ankle pitch, sensors only | 75° | 20 mm | 26 mm | 54 mm |
| Ankle roll, sensors only | 40° | 20 mm | 14 mm | 38 mm |

Rules for CAD: route each harness within 30 mm of the joint axis; bend radius at least 10 × cable diameter (48 V power
⌀3.5 mm → 35 mm; CAN pair ⌀5 mm → 50 mm); one 48 V + CAN harness per leg with a connector at each actuator. The ankle
motors sit on the shank, so only the sole sensor cable crosses the ankle.

Service access, actuator by actuator:

| Actuator | To reach it | Leg stays on? |
|---|---|---|
| Hip yaw RS03 | pelvis rear shell | yes |
| Hip roll RS04 | pelvis rear shell, release the belt tensioner | yes |
| Hip pitch RS04 | outer hip cover | yes |
| Knee RS04 | thigh rear shell, unpin the linkage rod | yes |
| Ankle RS03 pair | shank rear shell, unpin both rods | yes |
| Waist RS04 | lower torso shell | torso supported |

## P1.8 Model and regression

- `hou01c.xml`: Rev.C with the hip layout, belt-derated hip roll and knee (72 / 216 Nm), ankle motors as two tendon
  actuators per leg (linkage Jacobian at neutral), real-size actuator envelopes in group 4, mass 51.5 kg.
- The ankle in MuJoCo uses the Jacobian at neutral; the real mapping varies (condition number up to 1.31). The worst
  cases above come from `ankle_linkage.py`, which uses the full mapping.
- Tests: `hou01c.xml` up to date; ankle linkage gate; leg workspace and envelope gate; one-foot gate. Rev.A and Rev.B
  files are compared against their generators as before, so they cannot drift.
- The two open gates (P1.1 thermal, P1.4 combined case) are not tested as passing; they stay open here.

## Decisions needed before Phase 2

1. Hip roll thermal margin (P1.1): design for the 40 Nm rating (cooling path into the pelvis frame), or accept 0.73.
2. Ankle combined case (P1.4): longer lever, controller limit, or RS04 at the ankle.
3. Hip width about 430 mm over the pitch housings, wider than the 340–370 mm look target.
4. Arms at rest at least 20° out, or wider shoulders (feeds Phase 2).
