# YuHou-01 Rev.C Phase 2: upper body (arms, wrists, hands)

Simulation-only results for the model `software/ai/sim/mujoco/yuhou01c2.xml` (generator `yuhou01c2_mjcf.py`). The plan
written before any model change is `yuhou01_revc_phase2_plan.md`; this report records what was built, what was measured
and what changed from the plan. Nothing here is a claim about walking: all numbers are statics, kinematics or a
fixed-palm grasp rig.

Untouched: Rev.A (`yuhou01.xml`), Rev.B (`yuhou01b.xml`), the A+ reference, the Phase 1 model `yuhou01c.xml`, the hip
geometry, the ankle linkage and every lower-body actuator position (all generators pass `--check`). Height stays
1,740 mm. The YuHou face and the white / navy / orange palette are unchanged. No cosmetic shell work was done: the arm
shells are working volumes for clearance checks.

## Phase 1 status (unchanged)

3 PASS, 3 PARTIAL, 2 BLOCKED, 0 OPEN. Phase 1 is not closed.

| Gate | Status |
| --- | --- |
| P1.3 ankle kinematics, P1.5 one-foot statics, P1.8 model | PASS |
| P1.2 hip workspace, P1.4 ankle torque, P1.7 cables | PARTIAL |
| P1.1 hip thermal (0.58 K/W model unvalidated), P1.6 pelvis bearings and bolts (vendor data) | BLOCKED |

## Phase 2 results

| Item | Result | Status |
| --- | --- | --- |
| Arm span | 1,746 mm (target 1,750), shoulder joints still 370 mm apart | PASS |
| Arm rest | 12° holds with arm-to-hip clearance; 6° puts the upper arm into the pelvis (6 mm) | PASS |
| Reachability (11 targets) | 9 of 9 arm-only targets pass; cross-body targets pass only with waist yaw | PARTIAL |
| Wrist range | pitch −70° to +60°, yaw −25° to +30°, no hand/forearm contact over the full range | PASS |
| Hand grasp (rig) | 50 mm cylinder held to 5 kg, slips at 8 kg (friction 1.0 assumed) | PASS (rig only) |
| Precision pinch | thumb–index tip gap 2 mm reachable; index tip 12.2 N at 1.7 Nm | PASS (rig only) |
| Arm actuator sizing | all arm joints ≤ 0.61 of rated with 2 kg, shoulder roll 0.75 with 1 kg held sideways | PASS |
| Self-collision | arm-to-body contact is possible inside the joint limits | OPEN (control-level avoidance) |
| Mass budget | 54.7 kg after the wrist actuator change (budget 55 kg) | PASS |
| Lower-body effect | hip roll walking RMS 0.82 of the enclosed rating; sway at 1.4 m/s² is 1.02 of it; depends on P1.1 | BLOCKED (by P1.1) |

PARTIAL and OPEN items are not counted as PASS.

## 1. Architecture

| Segment | Joints (axis) | Range | Actuator | Where it sits |
| --- | --- | --- | --- | --- |
| Shoulder | pitch (y) | −180° to +60° | RS04 (35 / 120 Nm) | in the torso, y 97 mm |
| | roll (x) | −60° to +165° | RS03 (20 / 60 Nm) | shoulder roll link |
| | yaw (z, along the upper arm) | ±90° | RS03 | top of the upper arm |
| Upper arm | 290 mm | | | |
| Elbow | pitch | −145° to 0° | RS03 | bottom of the upper arm |
| Forearm | 220 mm, elbow to wrist centre | | 2 × XM430-W350-R for the wrist | forearm, near the elbow |
| Wrist | pitch (x), yaw (y) | −70°..+60°, −25°..+30° | 2 × XM430 + parallel linkage, 1.5:1 | rods to the wrist |
| Hand | 4 fingers × 3 joints, thumb opposition + 2 joints | 0°..90° per finger joint | 6 actuators in the palm | palm 85 × 80 × 30 mm, fingers 90 mm |

Mass: 54.7 kg (Phase 1 model 51.5 kg). Arm, wrist and hand add 3.2 kg. The first build was 55.6 kg with RS00 wrist
motors; section 9 records the change.

## 2. Wrist

- Axes: pitch (flexion/extension) about the forearm x axis, yaw (radial/ulnar deviation) about y. The two axes cross at
  the wrist centre, 220 mm below the elbow.
- Drive: two Dynamixel XM430-W350-R (4.1 Nm stall at 12 V, 82 g, 28.5 × 46.5 × 34 mm, RS-485) in the forearm, each
  driving a rod to the wrist cross. Motor angle = 1.5 × (pitch ± yaw): equal motion of the two motors pitches the hand,
  opposite motion yaws it. Modelled as two fixed tendons (constant Jacobian at neutral).
- Torque: 2 kg held with the hand level and the arm forward needs 0.5 Nm per motor, 0.61 of the 0.82 Nm continuous
  estimate (20 % of stall, the vendor's estimate) and 0.12 of stall.
- Speed: 46 rpm at the motor, about 31 rpm (185°/s) at the wrist through the 1.5:1 linkage.
- Bus: RS-485, not the CAN bus of the RobStride joints. A CAN-to-RS-485 bridge on the palm distribution board serves
  the two wrist motors.
- Stops: hard stops on the wrist cross at −72° / +62° pitch and −27° / +32° yaw, 2° past the software limits.
- Clearance: the forearm shell ends 27 mm above the wrist centre and the palm starts 26 mm below it, so no hand/forearm
  contact occurs anywhere in the range (checked on a 10° × 5-point grid). With the arm hanging, wrist flexion below
  −53° puts the index tip on the thigh; this is a body pose limit, not a wrist limit.
- Cables: the hand harness (CAN, 48 V, 2 pairs) passes through the hollow wrist cross, with a 60 mm service loop in the
  forearm sized for the combined pitch and yaw travel.
- Assembly: the wrist comes off the forearm with 4 bolts and 2 rod pins; the forearm and its motors stay in place.

## 3. Hand

Linkage-driven, actuators in the palm (plan option 1), chosen for independent replacement and no tendon routing through
the wrist.

- Four fingers (index, middle, ring, little) at 20 mm pitch, each 90 mm (40 + 28 + 22), each on one actuator; the
  middle joint follows the knuckle 1:1 and the tip joint at 0.8 through the linkage. Thumb: opposition (0° to −90°)
  and flexion actuators, tip joint coupled at 0.9.
- Six actuators: four finger units (1.7 Nm continuous, 2.3 Nm peak at the knuckle) and two thumb units (0.4 Nm
  opposition). The finger figure was raised from 1.5 Nm in the plan: 10 N at the index tip at 45° per joint needs
  1.54 Nm before linkage losses.
- Force limiting: current-limited at the actuator so the fingertip stays near 15 N; the linkage has no elastic element.
- Power-off: the finger drives are non-backdrivable (worm or lead screw), so a held object stays held. A manual release
  screw on the palm back opens each finger for recovery.
- Replaceable fingers: each finger is a module on two bolts and one push rod; the palm stays on the wrist.
- Hand-off-wrist: 4 bolts and one connector.

Grasp rig (`hand_rig.py`, palm fixed, hand parts collide only with the object):

| Test | Result |
| --- | --- |
| Power grasp, 50 mm cylinder, load along its axis | held at 2 to 5 kg, slips at 8 kg; summed contact force about 130 to 140 N |
| Precision pinch | 2 mm thumb–index tip gap at opposition −30°, thumb flexion −35°, index knuckle −57° |
| Index tip force | 12.2 N at the pinch pose, 11.1 N at 45° per joint, both at 1.7 Nm |

The 1.0 friction coefficient is an assumption for rubber pads. The 72 mm fingers of the plan could not close around a
50 mm cylinder, so the fingers became 90 mm and the forearm was shortened to keep the span.

## 4. Reachability

Damped-least-squares IK on the left palm centre, 60 random seeds, pass = error ≤ 20 mm and no shell contact
(`reach_yuhou01.py`).

| Target | Arm only | With waist yaw |
| --- | --- | --- |
| Arms down at the 12° rest | PASS | |
| Forward 0.55 m | PASS | |
| Overhead, 0.15 m above the head | PASS | |
| Sideways 0.55 m | PASS | |
| Hands meet in front of the chest | PASS | |
| Cross-body to the right hip | FAIL (upper arm and forearm on the pelvis, 29 mm) | PASS |
| Cross-body to the right shoulder | FAIL (shoulder roll link and upper arm on the torso) | PASS |
| Hand 60 mm in front of the face | PASS | |
| Hand on top of the head | PASS | |

Collision-free workspace of one palm: 0.44 m³ (20,000 random arm poses, 50 mm voxels).

## 5. Collision

- 18 whole-body poses (`clearance_yuhou01.py --rev c2`): all clear except "arms at sides" at 6°, which is the known
  reason for the 12° rest.
- Joint sweeps from the rest pose: shoulder roll is free from 7° outward (upper arm on the pelvis below that);
  wrist pitch is free to −53° with the arm hanging (index tip on the thigh); thumb opposition is free only to −37°
  of its −90° (the thumb pivot sits inside the palm shell, so the thumb swings through the palm; OPEN, hand
  layout). The precision pinch at −30° is inside that range.
- Actuator envelopes: the shoulder stack keeps ≥ 7 mm between neighbouring envelopes at neutral.
- Random poses inside the joint limits: all 2,000 collide, 84 % of them thumb into palm; beside that, mostly
  shoulder roll link or upper arm against the torso. Joint
  limits cannot prevent this without losing the reach above; the controller needs self-collision avoidance (OPEN).

## 6. Actuator sizing

Static joint torque with the Phase 2 masses (`phase2_yuhou01c.py`); ratios are to rated / peak.

| Case | Joint | Torque | Actuator | Ratio |
| --- | --- | --- | --- | --- |
| Arm forward, straight, 2 kg | shoulder pitch | 20.7 Nm | RS04 | 0.59 / 0.17 |
| | elbow | 7.7 Nm | RS03 | 0.38 / 0.13 |
| | wrist motor | 0.5 Nm | XM430 (0.82 continuous / 4.1 stall) | 0.61 / 0.12 |
| Arm sideways, no payload | shoulder roll | 9.5 Nm | RS03 | 0.47 / 0.16 |
| Arm sideways, 1 kg | shoulder roll | 15.0 Nm | RS03 | 0.75 / 0.25 |
| Forearm sideways at 90°, 2 kg | shoulder yaw | 7.7 Nm | RS03 | 0.38 / 0.13 |

Payload limits: 2 kg with the arm forward, 1 kg held sideways at full reach.

## 7. Cable routing proposal

- One CAN bus and one 48 V pair per arm, entering the shoulder through the hollow pitch actuator bore.
- Upper arm: harness along the back face, 80 mm service loop at the shoulder roll axis, 60 mm at the elbow.
- Forearm: the two wrist XM430 run on RS-485 from the bridge; the hand harness passes through the wrist cross with a
  60 mm loop.
- Hand: a palm distribution board feeds the six actuators; each finger has a single plug.
- Not yet checked: bend radius over the full shoulder roll range (165°). This needs the cable model used in P1.7.

## 8. Assembly and maintenance

| Module | Removal | Keeps in place |
| --- | --- | --- |
| Finger | 2 bolts, 1 push rod pin, 1 plug | palm, other fingers |
| Hand | 4 bolts, 1 connector at the wrist | wrist, forearm |
| Wrist | 4 bolts, 2 rod pins | forearm and wrist motors |
| Forearm | elbow output flange, 6 bolts | upper arm |
| Upper arm and elbow | shoulder yaw output flange | shoulder |
| Shoulder | 4 bolts to the torso frame, 1 bus connector | torso |

Bolt and bearing sizes are not given here: as in P1.6, they wait for vendor data.

## 9. Lower-body effect and the mass decision

Decision (owner): take 0.6 kg or more off the arms; nothing in the lower body changes.

- Why: the first Phase 2 build was 55.6 kg against the 55 kg budget.
- Evidence: the wrist RS00 ran at 0.10 of rating, so they were the largest mass with the least use. Two XM430-W350-R
  per arm (82 g each) in place of two RS00 (310 g each) remove 0.91 kg for both arms; the model is now 54.7 kg.
- Trade-off: the wrist motors now run at 0.61 of their continuous estimate instead of 0.10, the wrist is a second bus
  (RS-485) behind a bridge, and the XM430 has 15 arcmin backlash.

| One-foot hip roll | Phase 1 model | Phase 2, RS00 wrists | Phase 2, XM430 wrists | Ratio to 63 Nm |
| --- | --- | --- | --- | --- |
| Static | 51.3 Nm | 54.5 Nm | 54.4 Nm | 0.86 |
| Sway 1.4 m/s² | 59.4 Nm | 62.9 Nm | 64.4 Nm | 1.02 |
| Push 3.0 m/s² | 68.6 Nm | 72.5 Nm | 75.8 Nm | 1.20 |
| Walking RMS | | 50.4 Nm | 51.4 Nm | 0.82 |

The mass budget is met, but the hip roll margin barely moves: the mass comes off both arms equally, so the moments of
the stance-side and swing-side arms about the stance hip nearly cancel, and only the smaller total weight helps. Keeping walking RMS at 0.70 still needs a verified 40.8 Nm continuous
rating at the actuator, which is what the P1.1 thermal test has to prove. Hip roll stays tied to P1.1 (BLOCKED).

The Phase 1 and XM430 columns are from the current model, which carries each motor's mass on the motor (see the
Phase 1 corrections); the RS00 column is the earlier build and was not rerun. With the motor masses placed, the
walking sway case is now above the enclosed rating (1.02), so the sway peak also depends on the P1.1 verified rating.

## 10. Open items

- No forearm roll (pronation): the brief asks for a 2-DoF wrist. Tasks such as turning a handle need waist or shoulder
  yaw instead.
- Arm self-collision avoidance in control (78 % of random poses collide).
- Cross-body reach depends on waist yaw.
- Cable bend radius over the shoulder roll range.
- Grasp friction and finger linkage losses are assumed, not measured.
