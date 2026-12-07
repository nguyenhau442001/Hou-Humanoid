# YuHou-01 Rev.C, Phase 1: hip and ankle

Rev.A (`yuhou01.xml`) and Rev.B (`yuhou01b.xml`) are unchanged; Rev.C is `yuhou01c_mjcf.py` → `yuhou01c.xml`. Everything below
is statics, quasi-statics, kinematics or an unvalidated thermal model. **Nothing here shows that Rev.C can walk.**

Gate statuses: **PASS** full evidence; **PARTIAL** part verified, conditions still open; **OPEN** not enough evidence;
**BLOCKED** waiting on external data or a physical test. PARTIAL is never counted as PASS.

Baselines used everywhere on this page:

- Mass: 51.5 kg (Rev.C model). Ankle sizing uses the 55 kg Phase 1 budget ceiling, to leave room for Phase 2.
- RS04 rating: 35 Nm, the datasheet figure for the smaller (220 × 200 mm) heat sink, because the motor sits inside a
  shell. Through a 2:1 stage at η = 0.9 that is 63 Nm at the joint, peak 216 Nm. The model uses the same numbers.
  The 40 Nm figure (345 × 345 mm sink) applies only once the thermal path of Decision 1 is verified.

Reproduce every number:

```zsh
python3 software/ai/sim/mujoco/phase1_yuhou01c.py        # P1.1 transmission, P1.6 frame and interfaces, P1.7 cables
python3 software/ai/sim/mujoco/thermal_yuhou01c.py       # P1.1 thermal path (Decision 1)
python3 software/ai/sim/mujoco/ankle_linkage.py        # P1.3, P1.4 ankle (add --search to rank geometries)
python3 software/ai/sim/mujoco/statics_yuhou01.py --rev c                      # P1.5 one-foot equilibrium
python3 software/ai/sim/mujoco/clearance_yuhou01.py --rev c --sweep --envelopes # P1.2 workspace and envelopes
python3 -m pytest software/ros2/src/humanoid_control/test/test_yuhou01_mujoco.py   # P1.8 gate tests
```

## Summary

| Gate | Status | Key evidence | What closes it |
|---|---|---|---|
| P1.1 Hip roll actuator and transmission | **BLOCKED** | RMS 0.76 of the enclosed 35 Nm rating; thermal path B meets the derived ≤ 0.58 K/W requirement in an unvalidated model, with 0.02 K/W margin | thermal test on a pelvis mock-up; vendor winding limit |
| P1.2 Hip workspace and collision | **PARTIAL** | hip yaw ±45°, roll −12° to +27°, pitch −120° to +32°; envelope gaps ≥ 5 mm | holds only under two operating conditions (below); shank crossing at yaw-in + flexion |
| P1.3 Ankle linkage kinematics | **PASS** | full workspace, no singularity, transmission angle 43° to 132°, det margin 0.66 | |
| P1.4 Ankle torque mapping | **PARTIAL** | every load case ≤ 0.59 of peak with the new geometry; controller guard implemented | load cases are assumptions until a gait is simulated; margin is only 0.01 |
| P1.5 One-foot static equilibrium | **PASS** | hip roll 51.3 Nm = 0.81 of 63 Nm; each ankle motor 4.6 Nm | |
| P1.6 Pelvis structure and interfaces | **BLOCKED** | beam 5.5 MPa; interface loads computed; adapter flanges sized | RS04 / RS03 output bearing ratings from RobStride |
| P1.7 Cables and service | **PARTIAL** | loop lengths and routing rules per joint | check in CAD |
| P1.8 Model and regression | **PASS** | `yuhou01c.xml`, 6 gate tests, Rev.A and Rev.B unchanged | |

Count: 3 PASS, 3 PARTIAL, 0 OPEN, 2 BLOCKED.

Corrections from the previous version of this report:

- The model now carries each motor's datasheet mass on the motor (RS04 1.42 kg, RS03 0.88 kg), not spread over its
  link's simple collision shape; body masses are unchanged, but link CoMs moved up to 86 mm (hip yaw link), the
  whole-body CoM 23 mm up. The leg shells also close at the hip and ankle now (`assembly_yuhou01c.py`). Every load
  on this page was rerun: one-foot hip roll 50.5 → 51.3 Nm, walking RMS 0.73 → 0.76 of the enclosed rating, and the
  thermal requirement tightens from ≤ 0.73 to ≤ 0.58 K/W, which design B meets with 0.02 K/W margin. `thermal_yuhou01c.py`
  now takes the RMS load from the model instead of a copied 25.6 Nm.
- Hip extension is now free to +32° (was reported as the full +40°): the 85 mm hip ball needs the thigh block to
  start 83 mm below the hip axis, where it meets the hip yaw link at +32° (target +30°). The old "full" was an artefact: the clearance check subtracted
  standing contact per body pair, so any touch at qpos0 hid later contacts between other shells of the same two
  links. It now matches per shell pair.
- Shells restyled, visual only (masses, joints and every load on this page unchanged): a white pelvis (belt and white
  hip yaw covers) so the leg starts at the hip ball, a navy waist band showing under a shorter chest
  shell, one block each for thigh and shank, and the chest screen and flag 1-3 mm proud instead of 6-12 mm. Shell
  meshes are finer (supersphere resolution 32), which moves some free ranges by 1° (hip pitch +32°).
- The hip pitch RS04 moved in from 78 mm to 56 mm off the leg axis, so its cover sits 3 mm proud of the hip ball
  instead of 25 mm. No joint range changes; the cross-step forearm contact with the hip housing (3 mm) is gone.
- P1.5 divided the hip roll load by 72 Nm (the 40 Nm rating). With the enclosed rating it is 51.3 / 63 = 0.81, which
  is what P1.1 already said. The model now uses 63 Nm too.
- The foot-edge limit used 51.1 kg (Rev.B). At Rev.C's 51.5 kg it is 37.9 Nm; at the 55 kg budget, 40.5 Nm.
- "Arms must rest at least 20° out" was wrong. The 30 mm contact was at 6°, and 20° was only the pose I swept from.
  Measured properly (Phase 2 study below), 12° is enough.

## Operating conditions Rev.C relies on

1. The swing leg is lifted with at least 7° of hip abduction (hip spacing study).
2. Arms rest at least 12° out (arm rest study).
3. Hip yaw inward beyond about 20° is not combined with hip flexion while the other leg is beside it: the shank motor
   packs can touch (envelope overlap 37 mm at yaw −25°, roll −6°, pitch −35°).
4. The ankle guard below limits ankle loads and calls for a step near the foot edge.

## Decisions (approved, with their evidence)

### Decision 3: hip joint spacing 200 mm, housing width about 430 mm

Two different numbers: the hip joint spacing is 200 mm; the outside width over the hip pitch housings is about 430 mm.

| Spacing | One-foot hip roll | Stance roll | Swing-leg abduction needed | Pelvis beam stiffness |
|---|---|---|---|---|
| 200 mm | 51.3 Nm | −7.4° | 7° | 385 kNm/rad |
| 220 mm | 56.4 Nm | −8.1° | 6° | 350 kNm/rad |
| 240 mm | 61.4 Nm | −8.8° | 5° | 321 kNm/rad |

Actuator layout from the hip centre: hip roll RS04 160 mm above on the yaw link, belt behind the hip pitch motor;
hip pitch RS04 outboard (centre 56 mm out); hip yaw RS03 260 mm above in the pelvis; waist RS04 above them; knee RS04
150 mm below. The actuator stack reaches 290 mm above the hip axis. The shell may be reshaped later, but the joints and
actuators do not move to make the robot look narrower.

### Decision 1: hip roll thermal path

`thermal_yuhou01c.py`, a steady-state lumped model:

1. Copper loss goes with torque squared, so both datasheet ratings (40 Nm on 345 × 345 mm, 35 Nm on 220 × 200 mm)
   mean the same winding temperature rise. With each plate at R = 1 / (h · 2 · area), the two points give the motor's
   own winding-to-flange resistance R_int.
2. RMS / rating ≤ 0.70 needs a rating of at least 26.5 / 0.70 = 37.9 Nm. That sets the largest resistance the robot's
   own path (flange to air) may have:

| h on the datasheet plate (assumed) | R_int | Largest flange-to-air resistance |
|---|---|---|
| 6 W/m²K | 3.2 K/W | 1.12 K/W |
| 8 W/m²K | 2.4 K/W | 0.84 K/W |
| 10 W/m²K | 1.9 K/W | 0.69 K/W |
| 12 W/m²K | 1.6 K/W | 0.58 K/W |

   Design to the strictest value: **≤ 0.58 K/W** per hip roll motor.
3. Two designs. Path per motor: gap pad (3 W/mK, 1 mm) → 6061 bracket (50 mm) → pelvis frame → air. The frame also
   carries the other hip roll motor and the low-load yaw and waist motors, counted as 2.5 motors' heat:

| Design | Flange to air | vs ≤ 0.58 K/W | Frame | Flange | Winding |
|---|---|---|---|---|---|
| A: closed shell, 8 mm bracket | 3.54 K/W | misses | 68 °C | 73 °C | 102 °C |
| A: vented shell | 1.97 K/W | misses | 49 °C | 54 °C | 83 °C |
| A: vented shell + 40 mm fan | 1.04 K/W | misses | 38 °C | 43 °C | 72 °C |
| **B: vented + fan, 16 mm bracket, finned frame (0.3 m²)** | **0.56 K/W** | **meets, 0.02 margin** | 34 °C | 37 °C | 66 °C |

   Temperatures are illustrative only. They assume 30 °C inside the shell and an 80 K winding rise at the rating,
   because the sources found give no winding limit. The resistance requirement does not depend on that assumption.
4. Neighbours: the belt (polyurethane, about 80 °C), the encoder (about 85 °C) and the wiring sit on the frame side,
   away from the motor flange. Use silicone-insulated wire within 50 mm of a motor. The thermal interface is a separate
   pad face, not one of the bolted assembly faces, so a motor comes out without touching the heat path.

What closes P1.1 (BLOCKED until then):

- A pelvis mock-up with design B. One RS04 runs the hip roll duty cycle (26.5 Nm RMS at the actuator) to steady state.
  Log the motor thermistor, winding resistance (temperature), flange, frame, belt, encoder and harness temperatures.
- Correlate the model, then find the torque that reaches the vendor's winding limit in this set-up (the verified
  rating). The gate passes when RMS / verified rating ≤ 0.70, so the verified rating must be at least 37.9 Nm.
- Ask RobStride for the winding and thermistor limits.

### Decision 2: ankle, two RS03, longer search and a controller guard

The search was widened to rod levers of 50–100 mm, crank radii of 50–80 mm and the rod attachment 20 mm above or
below the axis. It kept only geometries with a transmission angle of at least 40° everywhere, a condition number of at
most 1.5, and |det J| at least half its neutral value (singularity margin). Longer levers did not win: they push the
crank travel toward dead points. The best geometry spreads the two loops wider instead.

| | Previous | New |
|---|---|---|
| Geometry: lever / loop half-spacing / crank / attachment height | 60 / 50 / 60 mm / 0 | 60 / 60 / 60 mm / −20 mm |
| Transmission angle | 36° to 128° | 43° to 132° |
| Condition number | ≤ 1.31 | ≤ 1.34 |
| Singularity margin, min \|det J\| / neutral | (not measured) | 0.66 |
| Joint torque per 1 Nm on each motor, neutral | 2.00 pitch, 1.67 roll | 2.00 pitch, 2.00 roll |

Worst motor torque, 27 × 27 grid over pitch −40° to +25° and roll ±15° (RS03: 20 Nm rated, 60 Nm peak):

| Load case | Previous | New | / rated | / peak |
|---|---|---|---|---|
| One-foot stance | 5.2 Nm | 6.7 Nm | 0.34 | 0.11 |
| Roll at the foot-edge limit (40.5 Nm, 55 kg) | 29.2 Nm | 25.6 Nm | 1.28 | 0.43 |
| Push-off, 49.5 Nm | 25.5 Nm | 25.3 Nm | 1.26 | 0.42 |
| Push-off + half the edge roll | 37.6 Nm (0.63) | 35.4 Nm | 1.77 | **0.59** |

Controller guard, `ankle_linkage.limit_ankle_torque()`, for the balance controller to call every step:

- The ground can take at most m·g·w/2 of roll (37.9 Nm today). Above 90 % of that, the roll torque is clamped and
  `step_needed` is set. The guard cannot raise the physical limit.
- Each motor is kept at or below 0.6 × peak through the actual Jacobian at the current angles. Roll is cut first and
  pitch keeps priority during push-off. Any cut also sets `step_needed`.

P1.4 stays PARTIAL. The load cases (0.9 Nm/kg push-off, half the edge roll) are assumptions until a simulated gait
replaces them, and 0.59 leaves only 0.01 of margin. RS04 at the ankle comes back only if that gait shows the optimised
RS03 linkage plus the guard cannot meet the loads.

### Decision 4: arm rest, measured (Phase 2 study)

Each arm-rest angle was tested against the Rev.C hips: does the arm touch anything while the legs sweep their target
ranges (hip yaw ±25°, roll −12° to +25°, pitch −100° to +30°) and while the waist twists?

| Geometry option | Smallest rest angle that clears | Waist twist free | Arm span |
|---|---|---|---|
| Rev.C as is | **12°** | ±90° | 1.83 m |
| Slimmer forearm (80 mm instead of 96 mm, hand section removed) | 12° | ±90° | 1.83 m |
| Recessed hip pitch cover (now adopted, centre 56 mm out) | 12° | ±90° | 1.83 m |
| Both of the above | 12° | ±90° | 1.83 m |
| Shoulders +15 mm each side | 11° | ±90° | 1.86 m |
| Shoulders +30 mm each side | standing only: 6°; not swept with legs | | 1.89 m |

Result: 12° meets the 10–12° target with the current geometry. Widening the shoulders buys 1° and costs 30–60 mm of
arm span, so it is not recommended; the arm span correction (1.83 m → 1.75 m) stays a Phase 2 item. The leg and waist
sweeps now use the 12° rest.

## P1.1 Hip roll: RS04 + 2:1 belt (BLOCKED)

| | Actuator side | Joint side |
|---|---|---|
| Rated torque, enclosed (used) | 35.0 Nm | 63.0 Nm |
| Rated torque, 345 × 345 mm sink (only after Decision 1 is verified) | 40.0 Nm | 72.0 Nm |
| Peak torque | 120 Nm | 216 Nm |
| Speed at rated torque (50 rpm; another source says 167 rpm) | 5.2 rad/s | 2.6 rad/s |
| No-load speed (200 rpm) | 20.9 rad/s | 10.5 rad/s |
| Load: one foot, static | 28.5 Nm | 51.3 Nm |
| Load: walking sway, 1.4 m/s² | 33.0 Nm | 59.4 Nm |
| Load: push, 3 m/s² | 38.1 Nm | 68.6 Nm |
| Load: RMS over a walking cycle (assumed duty) | 26.5 Nm | 47.7 Nm |

| Margin | Value | Target |
|---|---|---|
| RMS / enclosed rating | 0.76 | ≤ 0.70: fails until Decision 1 is verified |
| Static one foot / enclosed rating | 0.81 | ≤ 1.0 |
| Push / peak | 0.32 | ≤ 0.60 |
| Walking speed 0.7 rad/s / speed at rated torque | 0.27 | ≤ 0.80 |
| Push speed 3 rad/s / no-load speed | 0.29 | ≤ 0.80 (the curve shape between the published points is assumed) |

![Hip roll torque-speed envelope, joint side](../images/yuhou01/revc_hip_roll_envelope.png)

Requirements on the belt stage, to check against vendor data (RS04 backlash and output inertia are not published in
the sources found):

- Backlash at the joint ≤ 0.1°, which is 1.6 mm at the foot.
- Stiffness ≥ 10 kNm/rad, so 65 Nm deflects the joint 0.37°.
- The reflected inertia is 4 × the actuator's output inertia; the controller is tuned for that.

## P1.2 Hip workspace (PARTIAL)

Each joint swept alone. Leg joints start from: other leg in swing (hip −30°, knee 60°, abducted 8°), arms resting 12°.

| Joint | Limit | Free of the shell | Target |
|---|---|---|---|
| Hip yaw | ±45° | ±45° | ±25° |
| Hip roll | −30° to +45° | −12° to +27° | −12° to +25° |
| Hip pitch | −120° to +40° | −120° to +32° | −100° to +30° |
| Knee | 0° to 150° | full | |
| Ankle pitch / roll | −50° to +30° / ±20° | full | −40° to +25° / ±15° |
| Waist yaw | ±90° | ±90° | |
| Shoulder yaw (Phase 2) | ±90° | ±90° | |

Envelopes (real RS04 / RS03 sizes), 7 × 7 × 7 grid over hip yaw, roll and pitch: every hip pair is at least 5 mm apart.
The shank packs overlap at the crossing pose of operating condition 3. PARTIAL because the result depends on
operating conditions 1 to 3.

## P1.3 and P1.4 Ankle (PASS / PARTIAL)

See Decision 2. Kinematics: the whole workspace is reachable, det J keeps one sign (no singularity), and the transmission
angle stays within 43° to 132°. The roll limit belongs to the foot: on one foot, more than about 0.8 m/s² of sideways
acceleration needs a step. MuJoCo drives the ankle through the Jacobian at neutral; `ankle_linkage.py` uses the full
mapping for every number on this page.

## P1.5 One foot, static (PASS)

Left foot as base. The stance hip and ankle roll −7.4° so the CoM sits over the foot (12 mm behind its centre); the
right leg is lifted (hip −30°, knee 60°).

| Joint | Static | / rated | / peak |
|---|---|---|---|
| Hip roll (63 / 216 Nm) | 51.3 Nm | 0.81 | 0.24 |
| Hip pitch (RS04, 35 / 120 Nm) | 7.7 Nm | 0.22 | 0.06 |
| Knee (63 / 216 Nm) | 8.8 Nm | 0.14 | 0.04 |
| Each ankle RS03 through the linkage | 4.6 Nm | 0.23 | 0.08 |
| Rev.B hip roll, for comparison (40 / 120 Nm) | 55.1 Nm | 1.38 | 0.46 |

## P1.6 Pelvis structure and interfaces (BLOCKED)

Frame beam (assumed 6061-T6 tube, 80 × 40 × 3 mm), single support with a dynamic factor of 2: 769 N, 77 Nm, 5.5 MPa,
385 kNm/rad at the hip for the 200 mm spacing. Not critical.

Loads through each stance-leg joint, one-foot stance × 2. The torque goes to the actuator; everything else goes to a
bearing.

| Joint | Radial | Axial | Torque | Overturning moment |
|---|---|---|---|---|
| Hip yaw (RS03) | 0 N | 769 N | 0 Nm | 104 Nm |
| Hip roll (belt, own bearings) | 814 N | 0 N | 103 Nm | 16 Nm |
| Hip pitch (RS04) | 848 N | 110 N | 16 Nm | 101 Nm |
| Knee (linkage, own bearings) | 926 N | 120 N | 18 Nm | 52 Nm |

- The hip yaw and hip pitch output bearings would carry about 100 Nm of overturning moment. That is more than a
  compact actuator's output bearing is usually built for, and the rating is not published. Recommendation: give hip
  yaw and hip pitch their own support bearing (crossed roller, or a preloaded angular contact pair), so the actuator
  only transmits torque. Then send RobStride these loads and ask for the RS03 / RS04 output bearing radial, axial and
  moment ratings.
- Adapter flanges (our own design), 8 × M5 class 12.9 on a 40 mm radius: preload 8.3 kN, set at 60 % of proof load to
  allow for tightening scatter. The bolts are checked at the actuator's peak torque.

| Joint | Bolt tension from moment | Shear per bolt | Slip safety |
|---|---|---|---|
| Hip yaw | 649 N | 188 N | 6.09 |
| Hip roll | 97 N | 777 N | 1.58 |
| Hip pitch | 632 N | 481 N | 2.38 |
| Knee | 326 N | 791 N | 1.51 |

  Hip roll and knee are below a slip safety of 2. Use M6 (about 2.2), or a larger bolt radius. Fatigue: bolt load
  amplitude stays small while the joint does not slip; check it in CAD with the real joint stiffness.
- BLOCKED until RobStride provides the bearing ratings, or the support bearings above are designed in.

## P1.7 Cables and service (PARTIAL)

| Joint | Range | Offset from axis | Length change | Service loop |
|---|---|---|---|---|
| Waist yaw | 180° | 30 mm | 94 mm | 143 mm (clock-spring or spiral) |
| Hip yaw | 90° | 20 mm | 31 mm | 61 mm |
| Hip roll | 56° | 30 mm | 29 mm | 58 mm |
| Hip pitch | 158° | 30 mm | 83 mm | 128 mm |
| Knee | 150° | 30 mm | 79 mm | 122 mm |
| Ankle pitch / roll (sensor cable only) | 75° / 40° | 20 mm | 26 / 14 mm | 54 / 38 mm |

Routing rules:

- Keep harnesses within 30 mm of each joint axis.
- Bend radius at least 10 × cable diameter: 35 mm for the 48 V power cable, 50 mm for the CAN pair.
- One 48 V + CAN harness per leg, with a connector at each actuator.

Service access, each actuator without removing the leg:

| Actuator | Access |
|---|---|
| Hip yaw | pelvis rear shell |
| Hip roll | pelvis rear shell, then release the belt tensioner |
| Hip pitch | outer hip cover |
| Knee | thigh rear shell, then unpin the rod |
| Ankle pair | shank rear shell, then unpin both rods |
| Waist | lower torso shell |

PARTIAL until checked in CAD.

## P1.8 Model and regression (PASS)

`yuhou01c.xml`: 51.5 kg, enclosed ratings, ankle as two tendon actuators per leg (Jacobian at neutral), real-size actuator
envelopes. Gate tests:

- `yuhou01c.xml` is up to date with its generator.
- Ankle kinematics and every load case ≤ 0.6 peak.
- Ankle guard behaviour.
- Leg workspace and envelope gaps.
- Leg shells close at every joint; each motor's mass sits on the motor (`assembly_yuhou01c.py`).
- One-foot hip roll within the enclosed rating.

Rev.A and Rev.B are still checked against their generators. BLOCKED and PARTIAL gates are not tested as passing.

## Next (in the approved order)

1. Thermal mock-up test for P1.1 (needs hardware).
2. Ask RobStride for bearing, winding and thermistor data (P1.6, P1.1).
3. Phase 2: arm span 1.83 → 1.75 m, 2-DoF wrist, hand architecture. Keep the 12° rest and the validated pelvis and
   legs fixed.
