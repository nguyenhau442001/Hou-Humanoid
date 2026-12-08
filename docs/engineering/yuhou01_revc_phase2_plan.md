# YuHou-01 Rev.C, Phase 2 plan: upper body

> Changed during implementation (see `yuhou01_revc_phase2.md`): fingers 90 mm and palm 80 mm (72 mm fingers could
> not hold a 50 mm cylinder), forearm 220 mm to keep the span, finger actuator 1.7 Nm, shoulder roll −60° to +165°,
> elbow on RS03; cross-body reach needs waist yaw.

Written before any model change, as the Phase 2 authorization asks. Hand calculations here are checked against the
simulation in `yuhou01_revc_phase2.md` once the model exists.

Phase 1 statuses do not change in Phase 2: P1.3, P1.5, P1.8 PASS; P1.2, P1.4, P1.7 PARTIAL; P1.1 (hip thermal) and
P1.6 (pelvis bearings) BLOCKED. The hip, ankle, lower-body actuators, 1,740 mm height, YuHou face and colours stay as
they are. Rev.A, Rev.B and the Phase 1 model (`yuhou01c.xml`) are not edited; Phase 2 is a new file, `yuhou01c2.xml`.

## 1. Upper-body dimensions

| | Rev.C Phase 1 | Phase 2 proposal | Why |
|---|---|---|---|
| Shoulder joint spacing | 370 mm | 370 mm (kept) | authorization; the 12° arm rest already clears |
| Upper arm (shoulder to elbow) | 320 mm | 290 mm | arm span |
| Forearm (elbow to wrist centre) | 250 mm (hand included) | 230 mm | arm span; room for two wrist motors |
| Wrist centre to fingertip | none (no wrist) | 170 mm: 10 mm wrist, 90 mm palm, 70 mm finger | hand |
| Arm span | 1,830 mm | **1,750 mm** = 2 × (185 + 290 + 230 + 170) | target |
| Fingertips, standing, arms 12° out | 690 mm | 747 mm (mid-thigh 709 mm) | within 40 mm of mid-thigh |
| Hand | none | palm 85 × 90 × 30 mm, 4 fingers + thumb | |

## 2. Mechanical assembly layout (shoulder to fingertip)

| Assembly | Joint, axis (arm hanging) | Range | Actuator | Where the actuator sits |
|---|---|---|---|---|
| Shoulder | pitch, y | −180° to +60° | RS04 | in the chest, beside the torso frame |
| | roll, x | −10° to +165° | RS03 | shoulder pitch link |
| | yaw, z (along upper arm) | ±90° | RS03 | shoulder roll link |
| Upper arm | elbow, y | −145° to 0° | RS03 | upper arm, near the shoulder (mass close to the shoulder) |
| Forearm | wrist pitch (flexion), x; wrist yaw (deviation), y | pitch −70° to +60°, yaw −25° to +30° | 2 × RS00 + parallel linkage | forearm, near the elbow; rods run to the wrist |
| Wrist | cross-pin universal joint with hard stops | as above | (none) | removable with 4 bolts + 2 rod pins |
| Hand | 4 fingers (3 joints each), thumb (opposition + flexion, 3 joints) | finger flexion 0° to 90° per joint | 6 actuators in the palm | palm, one connector at the wrist |

The wrist assembly comes off the forearm (4 bolts, 2 rod pins) and the hand comes off the wrist (4 bolts, one connector)
without opening the forearm. There is no forearm roll (pronation): the brief asks for a 2-DoF wrist; the gap is noted as a
manipulation risk.

## 3. Actuator sizing (hand calculation)

Requirement, assumed until the user sets it: hold 2 kg in the hand for 10 s with the arm straight forward (static);
the arm's own weight with no payload is continuous duty.

| Joint | Load case | Static torque | Rev.C P1 actuator | Phase 2 proposal | / rated |
|---|---|---|---|---|---|
| Shoulder pitch | arm forward, 2 kg | 22.8 Nm | RS03 (20 Nm) → 1.14 | RS04 (35 Nm enclosed) | 0.65 |
| Shoulder roll | arm sideways, no payload | 10.6 Nm | RS03 → 0.53 | RS03 | 0.53 |
| Shoulder yaw | arm forward, elbow 90°, 2 kg | 9.6 Nm | RS02 (6 Nm) → 1.6 | RS03 (20 Nm) | 0.48 |
| Elbow | forearm horizontal, 2 kg | 9.6 Nm | RS02 → 1.6 | RS03 | 0.48 |
| Wrist (per motor, through a 1.5:1 linkage) | hand horizontal, 2 kg | 2.4 Nm at the joint | none | RS00 (5 Nm rated, 14 Nm peak, 310 g) | 0.32 |

**Conflict with the lower body (reported, not acted on):** the actuator upgrades, the wrist and the hand add about
4.2 kg, so the robot goes from 51.5 to about 55.7 kg, 0.7 kg over the 55 kg budget. The one-foot hip roll load scales
with the mass above the hip, from 50.5 to about 56 Nm, and the hip roll RMS ratio from 0.73 to about 0.81 of the enclosed
rating. To get back to 0.70 the hip roll would need about a 40.5 Nm rating at the actuator, slightly above the 40 Nm
large-heat-sink figure. That makes the BLOCKED P1.1 harder to close. Options for the user: a lower payload target, a
lighter hand or forearm, or revisiting the hip roll actuator. Nothing in the lower body changes without a decision.

## 4. Hand concept

| | Linkage-driven, motors in the palm | Tendon-driven, motors in the forearm |
|---|---|---|
| Replace one finger | unbolt the finger and its linkage; the motor stays | rethread a tendon through the wrist |
| Wear, calibration | pins and bushings, no stretch | tendons stretch and need re-tensioning |
| Mass at the hand | about 0.6 kg | about 0.3 kg, but more in the forearm |
| Wrist motion | independent of the fingers | tendons crossing the wrist couple wrist and finger motion |
| Adaptive closing | with a spring in the linkage | natural |

**Proposal: linkage-driven, motors in the palm** (maintenance and wrist independence over hand mass).

- Fingers: 4 × one actuator, each driving its finger's 3 joints through a linkage (coupled flexion).
- Thumb: 2 actuators (opposition at the base, flexion), thumb tip joint coupled to flexion.
- Actuator requirement: 10 N at the fingertip, 90 mm from the knuckle, means about 0.9 Nm at the knuckle, plus losses
  → about 1.1 Nm per finger actuator. A lead screw or worm drive is chosen so the grip holds with power off.
- Power-off: non-backdrivable, the hand keeps its grip (nothing drops); a manual release screw on each finger frees a
  trapped object.
- Force limit: motor current limit sets about 15 N maximum at a fingertip; fingertip pressure sensors detect slip.
- Measurement conditions for 40 N grip and 10 N fingertip force: as set in the Rev.C proposal.

## 5. Collision and reachability test plan

Reachability (inverse kinematics on the model, from several starting poses, joint limits respected, collision checked
afterwards):

| Test | Target for the left palm centre | Pass |
|---|---|---|
| Arms down | beside the thigh, arms 12° out | reached, no contact |
| Arms forward | 0.55 m in front of the shoulder, shoulder height | error ≤ 20 mm, no contact |
| Arms overhead | 0.15 m above the head top | error ≤ 20 mm, no contact |
| Arms sideways | 0.6 m out from the shoulder, shoulder height | error ≤ 20 mm, no contact |
| Hands meet in front of the torso | both palms 0.35 m in front of the chest, 30 mm apart | both reached, no contact |
| Cross-body reach | left palm to the right hip and to the right shoulder front | error ≤ 20 mm, no contact |
| Hand to head | palm 60 mm from the face, and on top of the head | error ≤ 20 mm, no penetration |

Also reported: reachable workspace volume of each hand (random joint samples, collision-free, 50 mm voxels), and the
joint margin to the limits at each target.

Collision: every new joint swept alone (shell-free range); random arm poses inside the limits; the 18 Phase 1 poses
still clear; actuator envelopes of the shoulder, elbow and wrist motors, against each other and the torso.

Hand (separate test rig, palm fixed): power grasp of a 50 mm cylinder held against gravity along its axis
(the largest mass it holds, and the summed contact force); precision pinch reach (thumb tip to index tip distance).
