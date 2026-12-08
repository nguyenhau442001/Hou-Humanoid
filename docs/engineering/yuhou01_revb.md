# YuHou-01 Rev.B: athletic, human-scale redesign

Rev.B takes YuHou-01 from the plump A+ look (Rev.A) to an adult, athletic build at the same 1.74 m, and keeps the YuHou face.
It is a simulation model only: no part has been drawn in CAD, no actuator bought. Rev.A stays in the repo as the reference.

| File | What it is |
|---|---|
| `software/ai/sim/mujoco/yuhou01_mjcf.py`, `yuhou01.xml` | Rev.A, unchanged |
| `software/ai/sim/mujoco/yuhou01b_mjcf.py`, `yuhou01b.xml` | Rev.B: only what differs from Rev.A |
| `software/ai/sim/mujoco/check_yuhou01.py --rev b` | mass, height, stand and squat torques, CoM support margin |
| `software/ai/sim/mujoco/clearance_yuhou01.py --rev b` | shell-to-shell collisions over 18 poses |
| `software/ai/sim/mujoco/render_yuhou01.py --rev b` | the images on this page |

![Rev.B front, three-quarter, side, rear](../images/yuhou01/revb_views.png)

## 1. What was wrong with A+ (Rev.A)

- Mascot proportions: a 260 mm head (6.7 heads tall), short arm segments, small feet. Scaled up, it reads as a big toy.
- The shell blocks the joints. `clearance_yuhou01.py --rev a` finds 11 of 18 poses with shell collisions: the thigh hits
  the pelvis by 38 mm in a 90° squat and 53 mm when sitting, the ankle cuff hits the boot by 35 mm in a squat, the
  shoulder cap hits the upper arm by 8 mm when the arm is raised, and the head hits the chest by 23 mm when looking down only 18°.
- The knee is weak: holding a 90° squat needs 61.5 Nm, 1.54 × the rated torque of its RS04.

## 2. Rev.B specification (1.74 m)

| | Brief target | Rev.B model |
|---|---|---|
| Height | 1740 mm | 1740 mm |
| Head height | 230–240 mm | 235 mm (7.4 heads) |
| Shoulder width, over the caps | 450–480 mm | 478 mm |
| Hip width, over the pelvis shell | 340–370 mm | 350 mm |
| Foot length | 270–290 mm | 280 mm |
| Fingertips when standing | near mid-thigh | 690 mm above the floor, mid-thigh is 709 mm |
| Arm span | 1700–1780 mm | about 1830 mm: too long, see section 8 |
| Mass | new budget | 51.1 kg (Rev.A 47.5 kg) |
| Joints | | 23, as Rev.A |

![Rev.A next to Rev.B, front and side](../images/yuhou01/reva_vs_revb.png)

## 3. Look

- Head: the YuHou face kept at 88 % size: rounded-rectangle shell, navy visor, cyan oval eyes with pupil, glow and
  highlight, small smile, forehead camera window, orange ear modules with navy centres.
- Shoulders: two layers. A navy joint core, a white cap and an orange round joint cover. No ball shoulders.
- Torso: five separate modules, no one-piece shell: upper torso shell, navy chest frame band, abdominal shell, navy
  waist joint assembly, pelvis housing. Navy battery bay on the back. Small chest display and a small VN flag.
- Arms: longer upper arm (320 mm), navy elbow and wrist, five-finger hand (visual only in the model, no finger joints).
- Legs: navy hip housings left visible, white thigh shell, a white knee guard over the navy knee drum with an orange
  accent, a navy ankle actuator pack on the back of the shank, white boot on a navy sole with an orange heel tab.

![Head](../images/yuhou01/revb_head.png)
![Shoulder and knee](../images/yuhou01/revb_joints.png)

## 4. Joint and actuator packaging

Actuator ratings are from the RobStride datasheets; none is bought.

| Joint | Rev.B actuator | Rated / peak Nm | Change from Rev.A |
|---|---|---|---|
| Hip yaw | RS03 | 20 / 60 | |
| Hip roll, hip pitch | RS04 | 40 / 120 | |
| Knee | RS04 + 2:1 linkage (rod on the back of the thigh) | 80 / 240 | was RS04 direct, 40 / 120 |
| Ankle pitch | 2 × RS03 + parallel linkage, motors high on the shank | 40 / 120 | |
| Ankle roll | RS03 | 20 / 60 | |
| Waist yaw | RS04 | 40 / 120 | |
| Shoulder pitch, roll | RS03 | 20 / 60 | |
| Shoulder yaw, elbow, neck | RS02 | 6 / 17 | |

The knee linkage halves the knee speed (RS04 167 rpm rated becomes about 83 rpm at the knee). Whether that is enough
for running is not checked.

## 5. Structural architecture

1. Frame: carries every load. Pelvis plate frame, chest frame ring (the navy band), thigh and shank tubes between the
   actuator flanges.
2. Actuators and transmissions: bolted to the frame, not to the shell.
3. Electronics: battery in the rear torso bay, compute in the chest, one CAN bus per limb.
4. Shells: clip onto the frame, carry no load, come off one module at a time.
5. Cosmetic: visor, eyes, flag, orange covers.

In the model the masses and contacts sit on simple hidden geoms (group 3); the shell is visual only.

## 6. Evidence from simulation

`check_yuhou01.py`: the pose is held 3 s by the joint position servos (stiff hold gains, no balance controller).

| | Rev.A | Rev.B |
|---|---|---|
| Mass | 47.5 kg | 51.1 kg |
| Standing, worst joint against its rating | 0.20 (knee) | 0.10 (knee) |
| 60° squat, knee | 43.7 Nm, 1.09 × rated | 43.0 Nm, 0.54 × rated |
| 90° squat, knee | 61.5 Nm, 1.54 × rated | 60.7 Nm, 0.76 × rated |
| Standing: CoM inside the support area | 102 mm | 115 mm |

`clearance_yuhou01.py` (penetration allowed: 2 mm):

| Check from the brief | Poses | Rev.A | Rev.B |
|---|---|---|---|
| Shoulder ROM: no contact with chest or head | arms out 90 / 130 / 150°, arms up, reach, swing, hug | cap hits arm, 8 mm | clear |
| Hip ROM: no contact with pelvis | knee raise, sit, long step | thigh hits pelvis, up to 53 mm | clear |
| Knee ROM | deep squat 130°, elbows 130° | thigh hits pelvis | clear |
| Ankle ROM | squat (45° dorsiflexion), toe off (25° plantar) | cuff hits boot, 35 mm | clear |
| Squat: torso against thigh | squat 90, deep squat, sit | hits | clear |
| Walking: no leg-to-leg contact | long step, cross step (10° adduction) | thigh hits pelvis, 18 mm | clear |
| Head | look down 18°, waist twist 45° | head hits chest | clear |

Rev.B passes only with three joint limits the shell imposes:

- Head down limited to 18° (Rev.A allowed 40°). Tilt the forehead camera down to look lower.
- Shoulder roll (arm raise) limited to 165°: beyond it the upper arm touches the ear module.
- Rest pose keeps the arms at least 6° out (A-pose); straight down, the forearm touches the pelvis shell.

![Rev.B in a 90° squat](../images/yuhou01/revb_squat90.png)

## 7. Rev.A against Rev.B

| | Rev.A (A+) | Rev.B |
|---|---|---|
| Character | plump mascot | adult, athletic, YuHou face |
| Head | 260 mm, 6.7 heads | 235 mm, 7.4 heads |
| Shoulders | round drums, 470 mm joint spacing | layered caps, 370 mm joint spacing, 478 mm wide |
| Torso | one rounded block | five modules |
| Poses with shell collisions | 11 of 18 | 0 of 18 |
| Knee in a 90° squat | 1.54 × rated | 0.76 × rated |

## 8. Still to validate (CAD and hardware)

- Arm span 1830 mm is above the 1700–1780 mm target: shorten the upper arm to about 300 mm or the hand.
- Hip roll on one foot: a hand estimate (38.7 kg above the hip, CoM 110 mm from the stance foot) gives about 42 Nm,
  1.05 × the RS04 rating. Simulate single support and consider an RS04 with a reduction at the hip roll.
- Walking torques and speeds: only static holds are checked; the knee linkage speed has not been checked against a gait.
- Real actuator envelopes (RS04 120 × 120 × 56 mm, RS03 106 × 106 × 56 mm) inside the hip, knee and shoulder shells.
- Frame sizing: tube and plate sections, stiffness, FEA.
- Cable routing across every joint at its limits; wiring cannot be checked in this model.
- Assembly and service: one shell module off at a time, access to each actuator.
- Battery size and runtime; cooling openings for the actuators.
- Finger joints and hand actuation: the hand is visual only.
- Real masses from CAD to replace the budget.

The name in the code stays YuHou-01; the brief writes YuHou-01.
