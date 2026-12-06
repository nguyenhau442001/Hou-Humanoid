# HOU-01 Rev.C Phase 2: upper body (arms, wrists, hands)

Simulation-only results for the model `software/ai/sim/mujoco/hou01c2.xml` (generator `hou01c2_mjcf.py`). The plan
written before any model change is `hou01_revc_phase2_plan.md`; this report records what was built, what was measured
and what changed from the plan. Nothing here is a claim about walking: all numbers are statics, kinematics or a
fixed-palm grasp rig.

Untouched: Rev.A (`hou01.xml`), Rev.B (`hou01b.xml`), the A+ reference, the Phase 1 model `hou01c.xml`, the hip
geometry, the ankle linkage and every lower-body actuator position (all generators pass `--check`). Height stays
1,740 mm. The Mico face and the white / navy / orange palette are unchanged. No cosmetic shell work was done: the arm
shells are working volumes for clearance checks.

## Phase 1 status (unchanged)

3 PASS, 3 PARTIAL, 2 BLOCKED, 0 OPEN. Phase 1 is not closed.

| Gate | Status |
| --- | --- |
| P1.3 ankle kinematics, P1.5 one-foot statics, P1.8 model | PASS |
| P1.2 hip workspace, P1.4 ankle torque, P1.7 cables | PARTIAL |
| P1.1 hip thermal (0.56 K/W model unvalidated), P1.6 pelvis bearings and bolts (vendor data) | BLOCKED |

## Phase 2 results

| Item | Result | Status |
| --- | --- | --- |
| Arm span | 1,746 mm (target 1,750), shoulder joints still 370 mm apart | PASS |
| Arm rest | 12° holds with forearm-to-hip clearance; 6° touches the hip housing (24 mm) | PASS |
| Reachability (11 targets) | 9 of 9 arm-only targets pass; cross-body targets pass only with waist yaw | PARTIAL |
| Wrist range | pitch −70° to +60°, yaw −25° to +30°, no hand/forearm contact over the full range | PASS |
| Hand grasp (rig) | 50 mm cylinder held to 5 kg, slips at 8 kg (friction 1.0 assumed) | PASS (rig only) |
| Precision pinch | thumb–index tip gap 2 mm reachable; index tip 12.2 N at 1.7 Nm | PASS (rig only) |
| Arm actuator sizing | all arm joints ≤ 0.62 of rated with 2 kg, shoulder roll 0.80 with 1 kg held sideways | PASS |
| Self-collision | arm-to-body contact is possible inside the joint limits | OPEN (control-level avoidance) |
| Lower-body effect | mass 55.6 kg (budget 55); hip roll walking RMS 0.80 of the enclosed rating | BLOCKED (decision needed) |

PARTIAL and OPEN items are not counted as PASS.

## 1. Architecture

| Segment | Joints (axis) | Range | Actuator | Where it sits |
| --- | --- | --- | --- | --- |
| Shoulder | pitch (y) | −180° to +60° | RS04 (35 / 120 Nm) | in the torso, y 97 mm |
| | roll (x) | −60° to +165° | RS03 (20 / 60 Nm) | shoulder roll link |
| | yaw (z, along the upper arm) | ±90° | RS03 | top of the upper arm |
| Upper arm | 290 mm | | | |
| Elbow | pitch | −145° to 0° | RS03 | bottom of the upper arm |
| Forearm | 220 mm, elbow to wrist centre | | 2 × RS00 for the wrist | forearm, near the elbow |
| Wrist | pitch (x), yaw (y) | −70°..+60°, −25°..+30° | 2 × RS00 + parallel linkage, 1.5:1 | rods to the wrist |
| Hand | 4 fingers × 3 joints, thumb opposition + 2 joints | 0°..90° per finger joint | 6 actuators in the palm | palm 85 × 80 × 30 mm, fingers 90 mm |

Mass: 55.6 kg (Phase 1 model 51.5 kg). Arm, wrist and hand add 4.1 kg.

## 2. Wrist

- Axes: pitch (flexion/extension) about the forearm x axis, yaw (radial/ulnar deviation) about y. The two axes cross at
  the wrist centre, 220 mm below the elbow.
- Drive: two RS00 (5 / 14 Nm, 310 g, 57 × 57 × 51 mm) in the forearm, each driving a rod to the wrist cross. Motor
  angle = 1.5 × (pitch ± yaw): equal motion of the two motors pitches the hand, opposite motion yaws it. Modelled as
  two fixed tendons (constant Jacobian at neutral).
- Torque: 2 kg held with the hand level and the arm forward needs 0.5 Nm per motor (0.10 of rated). The motors are
  oversized for torque; RS00 is chosen for the closed CAN-bus actuator family, not for load.
- Stops: hard stops on the wrist cross at −72° / +62° pitch and −27° / +32° yaw, 2° past the software limits.
- Clearance: the forearm shell ends 27 mm above the wrist centre and the palm starts 26 mm below it, so no hand/forearm
  contact occurs anywhere in the range (checked on a 10° × 5-point grid). With the arm hanging, wrist flexion below
  −65° reaches the hip housing; this is a body pose limit, not a wrist limit.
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
(`reach_hou01.py`).

| Target | Arm only | With waist yaw |
| --- | --- | --- |
| Arms down at the 12° rest | PASS | |
| Forward 0.55 m | PASS | |
| Overhead, 0.15 m above the head | PASS | |
| Sideways 0.55 m | PASS | |
| Hands meet in front of the chest | PASS | |
| Cross-body to the right hip | FAIL (upper arm and forearm on the pelvis, 35 mm) | PASS |
| Cross-body to the right shoulder | FAIL (shoulder roll link and upper arm on the torso) | PASS |
| Hand 60 mm in front of the face | PASS | |
| Hand on top of the head | PASS | |

Collision-free workspace of one palm: 0.44 m³ (20,000 random arm poses, 50 mm voxels).

## 5. Collision

- 18 whole-body poses (`clearance_hou01.py --rev c2`): all clear except "arms at sides" at 6°, which is the known
  reason for the 12° rest.
- Joint sweeps from the rest pose: shoulder roll is free from 10° outward (forearm on the hip roll housing below that);
  wrist pitch is free to −65° with the arm hanging.
- Actuator envelopes: the shoulder stack keeps ≥ 7 mm between neighbouring envelopes at neutral.
- Random poses inside the joint limits: 78 % collide, mostly shoulder roll link or upper arm against the torso. Joint
  limits cannot prevent this without losing the reach above; the controller needs self-collision avoidance (OPEN).

## 6. Actuator sizing

Static joint torque with the Phase 2 masses (`phase2_hou01c.py`); ratios are to rated / peak.

| Case | Joint | Torque | Actuator | Ratio |
| --- | --- | --- | --- | --- |
| Arm forward, straight, 2 kg | shoulder pitch | 21.6 Nm | RS04 | 0.62 / 0.18 |
| | elbow | 8.0 Nm | RS03 | 0.40 / 0.13 |
| | wrist motor | 0.5 Nm | RS00 | 0.10 / 0.04 |
| Arm sideways, no payload | shoulder roll | 10.5 Nm | RS03 | 0.52 / 0.17 |
| Arm sideways, 1 kg | shoulder roll | 16.0 Nm | RS03 | 0.80 / 0.27 |
| Forearm sideways at 90°, 2 kg | shoulder yaw | 8.0 Nm | RS03 | 0.40 / 0.13 |

Payload limits: 2 kg with the arm forward, 1 kg held sideways at full reach.

## 7. Cable routing proposal

- One CAN bus and one 48 V pair per arm, entering the shoulder through the hollow pitch actuator bore.
- Upper arm: harness along the back face, 80 mm service loop at the shoulder roll axis, 60 mm at the elbow.
- Forearm: the two wrist RS00 tap the bus; the hand harness passes through the wrist cross with a 60 mm loop.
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

## 9. Conflict with the lower body (decision needed)

Phase 2 adds 4.1 kg above the hips. Nothing in the lower body was changed.

| One-foot hip roll | Phase 1 model | Phase 2 model | Ratio to 63 Nm (RS04 2:1, enclosed) |
| --- | --- | --- | --- |
| Static | 50.5 Nm | 54.5 Nm | 0.87 |
| Sway 1.4 m/s² | 57.2 Nm | 62.9 Nm | 1.00 |
| Push 3.0 m/s² | 64.9 Nm | 72.5 Nm | 1.15 |
| Walking RMS | | 50.4 Nm | 0.80 |

Mass is 55.6 kg against the 55 kg budget, and the walking RMS hip roll torque needs a verified 40.0 Nm actuator rating
to stay at 0.70. That rating depends on P1.1, which is BLOCKED.

Options, none applied:

1. Lighten the arm (shells, wrist motors): needs at least 0.6 kg off to meet the budget; the hip roll effect has to
   be recomputed with `phase2_hou01c.py`.
2. Payload cap: limit carried mass to 1 kg in one-foot stance; this does not change the static margin.
3. Change the hip roll drive to 2.5:1 (79 Nm joint rating at 35 Nm): moves hip geometry, so it reopens P1.2 and P1.8.
4. Accept the margin and make the thermal test of P1.1 also prove 40 Nm continuous.

## 10. Open items

- No forearm roll (pronation): the brief asks for a 2-DoF wrist. Tasks such as turning a handle need waist or shoulder
  yaw instead.
- Arm self-collision avoidance in control (78 % of random poses collide).
- Cross-body reach depends on waist yaw.
- Cable bend radius over the shoulder roll range.
- Grasp friction and finger linkage losses are assumed, not measured.
