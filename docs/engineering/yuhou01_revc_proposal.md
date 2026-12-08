# YuHou-01: Rev.B review and Rev.C proposal

Status: proposal for review. Rev.B is not changed; nothing here is implemented yet.
Rev.B stays reproducible: `yuhou01b_mjcf.py` writes `yuhou01b.xml`, CI checks it.

Evidence comes from three tools, all run on the Rev.B model:

| Tool | What it computes |
|---|---|
| `check_yuhou01.py --rev b` | servo-held stand and squat in physics: joint torque against rated and peak |
| `statics_yuhou01.py --rev b` | one-foot stance, solved so the CoM is over the stance foot; joint loads with a sideways acceleration added |
| `clearance_yuhou01.py --rev b --sweep --random 2000` | shell collisions: 18 poses, each joint swept alone, random poses inside the limits |

All of it is statics or quasi-statics. None of it shows the robot is safe to walk.

## 1. Naming

Done in its own commit (`refactor: rename HAU-01 to HOU-01 (now YuHou-01)`), no design change in it.

- Files moved with `git mv`, so `git log --follow` keeps their history: `yuhou01_mjcf.py`, `yuhou01b_mjcf.py`, `yuhou01.xml`,
  `yuhou01b.xml`, `check_yuhou01.py`, `clearance_yuhou01.py`, `render_yuhou01.py`, `test_yuhou01_mujoco.py`,
  `docs/engineering/yuhou01_revb.md`, `docs/images/yuhou01/`.
- MuJoCo model names are now `yuhou01` and `yuhou01b`; CI steps, README and docs follow. No `HAU` reference is left.
- External references: GitHub redirects the old repository URL to Hou-Humanoid, so old clones and links keep working.
  The old file names were never used outside this repository.
- Renamed on 2026-12-08: the 570 mm scale model, once Bazan/Mico, is now YuHou-00 (`yuhou00_*`, drawings `YH0-*`).

## 2. Rev.B weaknesses

### Engineering (in order of severity)

1. **The hip shell blocks the hip.** Swept alone from standing, hip roll is free only from −4° to +20° (limit −30° to
   +45°) and hip yaw only ±13° (limit ±45°): the navy hip-roll housing hits the pelvis shell. Standing on one foot needs
   −8° of hip roll, so as shelled, Rev.B cannot stand on one leg, let alone walk. In 2000 random poses inside the
   limits, 99 % collide, mostly hip housing against pelvis (84 %). The 18-pose check passed because its poses use hip roll only up to
   10°, and with the hip flexed, which swings the housing clear; none uses hip yaw.
2. **Hip roll is undersized.** On one foot with the CoM over the foot, the stance hip roll carries 55 Nm, 1.38 × the
   RS04 rating. My earlier 42 Nm hand estimate was low: it ignored the lifted leg, whose mass sits on the far side of
   the pelvis, and the 8° tilt of the stance leg. With a sideways acceleration of the body it rises to 61.5 Nm at
   1.4 m/s² (walking sway) and 68.7 Nm at 3 m/s² (a light push), 0.57 × peak. Over a walking cycle (60 % single
   support at 61.5 Nm, 40 % double support at about 20 Nm, my assumption) the RMS torque is about 49 Nm, 1.23 × rated:
   the actuator would overheat in continuous walking.
3. **Ankle roll is undersized, and the foot sets the real limit.** A foot 154 mm wide can hold at most
   M·g·w/2 = 51.1 × 9.81 × 0.077 = 39 Nm of ankle roll before it rolls onto its edge; one RS03 is rated 20 Nm (1.93 ×).
   On one foot, the robot can resist only about g·(w/2)/h = 0.8 m/s² of sideways acceleration; above that it has to
   step. Static support margin (115 mm on two feet) says nothing about this.
4. **Knee 2:1 linkage.** 80 / 240 Nm nominal; with about 90 % linkage efficiency, 72 / 216 Nm. Speed halves: RS04
   167 rpm rated → 83 rpm (8.7 rad/s) at the knee, about 10.5 rad/s no-load. Enough for walking (knee swing about
   5–7 rad/s at 1 m/s), not for running. A four-bar ratio changes with angle; it has to be at least 2:1 from 30° to
   110° of knee bend, where the load is. Reflected inertia grows 4×, so impacts are stiffer.
5. **No wrist.** The arm ends at the elbow; the five-finger hand is a shape with no joints.
6. **Arm reach load.** Arm held out at 90° with a 2 kg object: about 24 Nm at the shoulder pitch (hand estimate),
   1.2 × the RS03 rating. To be simulated.
7. **Coverage.** 18 poses were checked, no trajectory. Cables and service access are not in the model at all.

### Industrial design

- The body still reads as stacked primitives: round drums at the shoulders and knees, rounded boxes for every segment.
- Shoulder housings sit on the chest instead of flowing into it.
- Torso to pelvis: the abdomen, navy frame band and waist read as three separate slabs.
- Arms: tubes of near-constant width; arm span 1830 mm, above the 1700–1780 mm target.
- Thighs: as wide at the knee as at the hip, with large navy housings showing above them.
- Feet: box shoes.

## 3. Rev.C body proportions

| | Rev.B | Rev.C proposal |
|---|---|---|
| Height | 1740 mm | 1740 mm |
| Head | 235 mm | 235 mm (YuHou face unchanged) |
| Shoulder width, over the caps | 478 mm | 470 mm |
| Hip joint spacing | 220 mm | 200 mm (hip-roll lever −20 mm) |
| Hip width, over the shell | 350 mm | 340 mm |
| Upper arm / forearm / hand to fingertip | 320 / 250 / 160 mm | 300 / 240 / 150 mm |
| Arm span | 1830 mm | 1750 mm |
| Fingertips when standing | 690 mm | 730 mm (mid-thigh is 709 mm) |
| Thigh shell width, top / at knee | 170 / 170 mm | 160 / 120 mm |
| Foot | 280 × 154 mm | 275 × 150 mm, shaped toe and heel |
| Wrist | none | 2 DoF, pitch and yaw |
| Mass budget | 51.1 kg | at most 55 kg (hip and wrist actuators added) |

## 4. Industrial design direction

- Lofted shells instead of primitives: each segment a smooth loft between two or three sections, generated in code like
  the 570 mm robot's `skin.py`, so the shell still comes from the parametric model.
- Integrated upper body: the shoulder cap follows the chest curve and fairs into it; the orange disc becomes the cover
  of the joint itself.
- Torso: the chest tapers into the abdomen, and the navy waist is a recessed band, not a slab.
- Arms taper toward elbow and wrist, with a recess at the elbow for flexion.
- Legs: thighs taper to the knee; a fairing over the hip housings; the knee guard is part of the shank shell.
- Feet: shoe shape with toe spring and a heel radius; navy sole, orange heel tab.
- Kept: YuHou face, white / navy / orange, the chest display and the small flag.
- Rule: no shell change is accepted unless the joint sweeps in section 10 still pass.

## 5. Hip roll: actuator and transmission options

Load to cover: about 55 Nm static, 61.5 Nm walking sway, 68.7 Nm light push, about 49 Nm RMS.

| Option | Rated / peak | RMS / rated | Push / peak | Cost | Verdict |
|---|---|---|---|---|---|
| A. RS04 + 2:1 linkage or belt | 80 / 240 Nm | 0.62 | 0.29 | about +0.3 kg per side (estimate), speed halved (hip roll needs about 3 rad/s) | recommended |
| B. Hip joints 20 mm closer, RS04 direct | 40 / 120 Nm | about 1.05 | 0.49 | less room between the thighs | not enough alone |
| C. Two RS04 in parallel | 80 / 240 Nm | 0.62 | 0.29 | +1.4 kg per side, wider housing, worse clearance | rejected |
| D. One larger actuator (≥ 80 Nm rated) | depends | — | — | no datasheet chosen yet, likely 2.5–3 kg | only if A fails |

Recommendation: A together with B. The housing for A must be redesigned with the pelvis so that hip roll reaches at least
−12° to +25° and hip yaw ±25° without contact (weakness 1).

The ankle needs the same treatment. Proposal: replace the separate roll RS03 with a two-motor parallel linkage, two RS03
high on the shank driving both pitch and roll. That gives roughly twice the roll torque (about 40 Nm rated, before the
linkage ratio) and takes 0.9 kg off the bottom of each leg.

## 6. Arm span

1. Upper arm from 320 to 300 mm, forearm from 250 to 240 mm, hand to fingertip from 160 to 150 mm: span 1750 mm.
2. Shoulder joint spacing stays at 370 mm, so the chest width does not change.
3. Fingertips end 730 mm above the floor, 21 mm above mid-thigh.
4. Check after the change: reach to a 750 mm table, hand to mouth, both hands meeting in front of the chest.

## 7. Five-finger hand architecture

| | Option 1: linkage, motors in the palm (recommended) | Option 2: tendons, motors in the forearm |
|---|---|---|
| Actuators | 6 in total: 4 for the four non-thumb fingers, one each (flexion through a linkage that couples the finger's 3 joints), and 2 for the thumb (flexion, opposition) | 6 to 11 |
| Where the mass sits | in the hand, about 0.5–0.6 kg | in the forearm, hand about 0.3 kg |
| Maintenance | one module, swapped at the wrist | tendons through the wrist wear and need tensioning |
| Grip | adaptive closing (underactuated), repeatable | more dexterous |

Targets: 10 N at the fingertip, 40 N grip, hand at most 0.6 kg, removable at the wrist with one mechanical and one
electrical connector, fingertip pressure sensors. The wrist (2 DoF) is a prerequisite.

How the two forces are measured:

- Grip, 40 N: power grasp around a 50 mm diameter cylindrical load cell, all four fingers and the thumb closed on it,
  palm facing down; force held for 10 s at the actuators' continuous (rated) current, hand at room temperature
  (25 °C); the value is the force at the end of the 10 s, not the peak.
- Fingertip, 10 N: index finger alone, pressing normal to a flat load cell with the finger at mid-flexion (about 45° at
  each joint); held 5 s at continuous current. The 1 s peak at peak current is reported separately.

## 8. Additional simulation scenarios

1. One-foot stance and weight shift as trajectories, in physics, with every joint's torque logged (not just statics).
2. Walking at 0.3, 0.5 and 0.8 m/s, and sideways steps, under a walking controller or RL policy: joint RMS and peak
   torque, joint speed against the available speed, ZMP and capture point.
3. Pushes of 50–100 N for 0.2 s from the side and the front, while standing and while walking.
4. Thermal: an I²t model per actuator over 10 minutes of walking.
5. Sit to stand, step onto an 18 cm stair, squat lifting a 5 kg box, arm reach with 2 kg.
6. Collisions: joint sweeps (pass/fail), pairwise sweeps of coupled joints (hip yaw × roll × pitch), random poses
   inside the task range, every walking and squat trajectory checked at each control step, with a minimum clearance of
   5 mm instead of only "no penetration".
7. Falls: which shell takes the impact, peak acceleration at the head.

## 9. Risk assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Hip housing redesign does not fit inside a 340 mm hip | medium | high | design hip and pelvis frame together first; accept a wider pelvis before a weaker joint |
| Hip roll linkage adds backlash and compliance | medium | medium | belt or preloaded linkage, measure stiffness in the model |
| Knee speed limits gait speed | medium | medium | gait at most 0.8 m/s for Rev.C; record knee speed demand |
| Ankle roll limited by the foot even with stronger motors | high | medium | stepping strategy in the controller, foot width as a parameter |
| Hand adds 0.6 kg at the end of the arm | high | medium | shoulder pitch check with payload, consider RS04 at the shoulder pitch |
| Cables pulled at joint limits | medium | high | service loop and bend-radius rules in CAD, cable length checked at the limits |
| Shells look better but block joints again | high | high | joint sweeps as a CI gate for every shell change |
| Static results mistaken for walking capability | medium | high | no claim without a dynamic simulation |

## 10. Implementation phases and acceptance criteria

| Phase | Work | Gate |
|---|---|---|
| 0 | Rename to YuHou-01 | done |
| 1 | Hip: RS04 + 2:1 hip roll, hip joints 200 mm apart, new hip housings and pelvis. Ankle: two-motor parallel linkage | statics and joint sweeps pass |
| 2 | Arms: new lengths, 2-DoF wrist, hand with 6 actuated joints in simulation | reach and payload checks pass |
| 3 | Dynamics: walking and weight shift in physics, pushes, thermal model | torque, speed, thermal criteria pass |
| 4 | Rev.C shell: lofted shells | every collision criterion still passes |
| 5 | CAD packaging: real actuator envelopes, frame sections, cables, service access | CAD review |

Acceptance criteria for Rev.C:

| Item | Criterion |
|---|---|
| Height, face, colours | 1740 mm; YuHou face; white / navy / orange |
| Continuous torque | RMS over a walking cycle at most 0.7 × rated, every joint |
| Peak torque | at most 0.6 × peak under a 3 m/s² sideways load or a 100 N, 0.2 s push |
| Joint speed | demand at most 80 % of what the transmission gives |
| Joint range free of the shell | hip roll −12° to +25°, hip yaw ±25°, hip pitch −100° to +30°, ankle pitch −40° to +25°, ankle roll ±15°, shoulder roll 6° to 160°, head down at least 18° |
| Clearance | at least 5 mm along every walking and squat trajectory; at most 1 % of random poses inside the task range in contact |
| Walking (simulation) | 60 s at 0.5 m/s and sideways steps without a fall; recovers from a 50 N, 0.2 s side push |
| Arm | span 1700–1780 mm; fingertips within 40 mm of mid-thigh; holds 2 kg at full reach within rating |
| Hand (simulation) | 40 N grip, 10 N at a fingertip, at most 0.6 kg |
| Mass | at most 55 kg |

Rev.C implementation starts only after this proposal is reviewed.

Update: the proposal was approved with conditions. Phase 1 is split into gates P1.1 to P1.8, each with its own numbers;
results in `yuhou01_revc_phase1.md`.
