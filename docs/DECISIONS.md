# Design Decisions

One entry per design decision, newest first, 3–5 lines each: what was chosen, why, and which alternatives were
dropped. Add the entry in the same change as the code (see `AGENTS.md` §1.2).

Template:

```markdown
## YYYY-MM-DD — <short title>
- **Chose:** <what>
- **Why:** <the reason, with the number or constraint behind it>
- **Dropped:** <alternative> — <why not>
- **Files:** <paths>
```

---

## 2026-12-08 — Agents commit after the owner reviews; the owner pushes
- **Chose:** The agent commits once the owner approves a review package: what changes, the solution and an
  alternative dropped, the full diff with check results, and the proposed message. Approval covers that diff only.
  Push, `git add .` / `-A` and `rm -rf` stay denied.
- **Why:** The owner reviews rather than stages by hand; the package keeps the understanding the old rule protected.
- **Dropped:** Owner stages with `git add -p` and commits (slower, same review); agent commits freely (no review).
- **Files:** `AGENTS.md`, `CLAUDE.md`, `docs/DECISIONS.md`

## 2026-12-07 — YuHou-01 Rev.C shells: pelvis and waist, fewer leg segments, flat chest
- **Chose:** Visual shells only. White pelvis (belt over the hip yaw RS03s, white hip yaw covers) so the leg reads from the hip ball top (1.0 m, 0.58 H; was 1.16 m, 0.66 H); a navy waist band under a chest
  shell that now starts 70 mm higher; one white block per thigh and shank; chest screen and flag 1-3 mm proud
  (were 6-12 mm). Dropped the white post between the thighs. Rev.C shells use supersphere resolution 32 (Rev.A/B stay
  16): 16 showed facets on the long leg blocks; 4x the shell vertices, clearance still runs in about 1 s.
- **Why:** The torso looked short and the legs long, but the joint heights already follow 1.74 m adult ratios
  (hip axis 0.53 H): the navy hip yaw shells read as thigh. Hip pitch free −120° to +32° (targets −100° / +30°),
  no new contacts, every load unchanged.
- **Dropped:** Lengthening the torso link 15-20 % (breaks the anthropometric spec, reruns every load); a front plate
  under the belt (owner disliked it, "apron"; it also stopped hip flexion at −111°), narrow or full width; a pelvis shell
  around the hip yaw sweep (the belt housing swings 0.2 m out at 45° yaw: 0.42 m wide hips).
- **Fingers:** every finger segment now shows a navy capsule (the old build showed only the tips, floating under
  the hand: the generator hides massed geoms ending in rgba as collision, and only the tips ended in friction).
  Masses and contacts unchanged. The finger shells now enter the clearance check: thumb opposition is shell-free
  only to −37° (its pivot sits inside the palm shell), wrist pitch hanging to −53° (was reported −65°).
- **Not z-fighting:** the grey patches on the thighs are shadow-map shadows; they vanish with shadows off.
- **Files:** `software/ai/sim/mujoco/{yuhou01_mjcf,yuhou01c_mjcf,yuhou01c2_mjcf}.py`, `yuhou01c.xml`, `yuhou01c2.xml`,
  `docs/engineering/yuhou01_revc_phase{1,2}.md`

## 2026-12-07 — YuHou webcam: the person drawn from landmarks, replay exported as video
- **Chose:** A replay draws the person as a figure from the take's landmarks (filled torso, head, limbs, fingers);
  live, the same bones are drawn thin over the camera. `--replay T --out x.mp4` writes the view as H.264 at the
  take's pace. The robot now starts with a solid shell (key a still shows frames, see-through).
- **Why:** The owner wants to see their motion beside the robot and share it without showing their face or room;
  the figure needs nothing beyond the take. OpenCV's `avc1` writer gives H.264 yuv420p, which Instagram accepts.
- **Dropped:** Recording the camera video next to the take (face and room in the file, far larger); `mp4v`
  (MPEG-4 part 2, rejected by most social uploads).
- **Files:** `software/ai/sim/mujoco/yuhou_webcam.py`

## 2026-12-07 — YuHou webcam: record and replay landmarks, not video
- **Chose:** `--record` / `--replay` in `yuhou_webcam.py` save MediaPipe's output per frame (Pose world + image
  landmarks, visibility, labelled Hands, time stamps) to one compressed `.npz` in `sim/mujoco/takes/` (in the repo),
  NaN for a missing person or hand, no pickle (`landmark_log.py`). A replay runs as fast as it can.
- **Why:** The retarget and IK can be rerun and compared on the same motion, with no camera or MediaPipe: the same
  take gives the same angles every time. MediaPipe gives float32, so float32 storage is exact (tested). Size: ~1.7 MB a minute.
- **Dropped:** Recording video (~100x larger, holds the face, reruns MediaPipe on changing time stamps; `--source
  clip.mp4` already covers it); replay at recorded speed (the owner prefers fast); pickled frame lists (unsafe to load).
- **Not replayed:** `label_hands` (the take holds labelled hands); it has its own tests.
- **Files:** `humanoid_perception/scripts/landmark_log.py`, its test, `sim/mujoco/yuhou_webcam.py`, `sim/mujoco/takes/`

## 2026-12-07 — YuHou arms: wrist-position IK over the angle retarget
- **Chose:** Keep the angle retarget, then move shoulder pitch/roll/yaw and elbow by damped least squares (MuJoCo
  `mj_jacBody`) so each robot wrist reaches the person's wrist relative to the chest, scaled by shoulder width
  (`yuhou_arm_ik.py`); wrist and finger angles stay as retargeted; `--no-ik` in the webcam viewer compares.
- **Why:** Palms pressed together left the robot's hands 0.81 shoulder widths apart (person 0.45): close to the
  camera MediaPipe reads the upper arm at 0.10-0.14 m (real ~0.28 m), and copied angles amplify that. With IK the
  real clip gives 0.43; with a misread elbow the wrist error falls from 10.7 cm to 0.07 mm (median).
- **Dropped:** A shoulder-yaw bias when the wrists are close (fixes one gesture only); scaling the shoulder angles
  (wrong elsewhere); full IK from scratch (loses the elbow plane the angle retarget reads, the arm's free DoF).
- **Files:** `software/ros2/src/humanoid_perception/scripts/yuhou_arm_ik.py`, its test, `yuhou_webcam.py`

## 2026-12-07 — YuHou-01 Rev.C: leg shells closed, motor masses on the motors
- **Chose:** Each RS04 / RS03 / XM430 envelope carries the motor's datasheet mass, taken off its link's collision geom
  (body totals unchanged). Shell gaps closed with an 85 mm navy ball at the hip centre (thigh block raised to 83 mm
  below the hip axis to meet it) and a cardan cylinder plus cuff at the ankle. `assembly_yuhou01c.py` gates both in CI. Added the missing right shoulder-pitch envelope in Rev.C2.
- **Why:** Link CoMs sat up to 86 mm from the motors (hip yaw link), and the legs showed 11–38 mm gaps. The hip ball
  is centred where all three hip axes cross, so no hip motion sweeps it. 85 mm is the smallest ball that keeps hip
  extension at the +30° target (+31°); 90 mm gave +38°, 80 mm +28°.
- **Dropped:** Lengthening the thigh block (hit the belt housing in hip extension, 6–13 mm); a hip-pitch cylinder on
  the thigh or hip_roll link (turned against hip_yaw in roll, or hit the pelvis post in yaw); a smaller ball over the
  unchanged thigh (keeps +38°, but leaves a visible 10-15 mm ring gap).
- **Hip pitch motor moved in:** RS04 centre 78 → 56 mm off the leg axis, so its cover stands 3 mm proud of the ball
  instead of 25 mm (owner disliked the side bump). No joint range lost; the 3 mm cross-step forearm contact is gone.
  Cost on hardware: the motor's inner face is 28 mm from the leg centre, so the hip yoke and thigh bearing must fit
  inboard of it. Dropped: a softer dome over the 78 mm motor (still 25 mm proud).
- **Also fixed:** `clearance_yuhou01.py` subtracted standing contact per body pair, so one touch at qpos0 hid later
  hits between other shells of the same links (hip pitch showed "full"); it now matches per geom pair.
- **Effect:** One-foot hip roll +2 % (51.3 Nm), walking RMS 0.76 of the enclosed rating, thermal requirement
  ≤ 0.58 K/W (was 0.73): design B now meets it with 0.02 K/W margin. Phase 1/2 reports rerun.
- **Files:** `software/ai/sim/mujoco/{yuhou01c_mjcf,yuhou01c2_mjcf,assembly_yuhou01c,thermal_yuhou01c,clearance_yuhou01,reach_yuhou01}.py`,
  `yuhou01c.xml`, `yuhou01c2.xml`, `docs/engineering/yuhou01_revc_phase{1,2}.md`, `.github/workflows/mechanical.yaml`

## 2026-12-07 — YuHou webcam viewer: full screen, joint-angle panel, body frames
- **Chose:** One 1600x1000 canvas (camera over a 27-joint angle panel, robot at 800x1000 beside it) shown full
  screen on the built-in display; body frames (x red, y green, z blue) on torso, head, upper arm, forearm, hand,
  with the shell see-through while they show; keys a / j / f toggle frames, joint arrows, full screen.
- **Why:** The retarget output was invisible as numbers; a bar per joint across its MJCF range shows at a glance
  which joint is clamped (red, within 5 % of a limit), i.e. where the robot cannot follow.
- **Dropped:** `mjFRAME_BODY` for all 58 bodies (unreadable clutter); rendering 480x600 and scaling up (only ~2 ms
  faster, visibly blurrier).
- **Camera torso frame:** pr.torso_frame (the retarget's own) drawn orthographically at the shoulder centre;
  dropped a perspective projection (no camera intrinsics, and the orthographic error at one point is small).
- **Files:** `software/ai/sim/mujoco/yuhou_webcam.py`

## 2026-12-07 — Human-in-the-loop rules for AI agents
- **Chose:** Agents plan first, work on one small branch per task, never commit or push; the owner stages with
  `git add -p` and writes the core (kinematics, control loops, TF) themselves.
- **Why:** Every line in the repo is one the owner can explain, and every commit is the owner's own.
- **Dropped:** Agents auto-committing to `main` (the earlier rule) — fast, but it produced diffs no one reviewed.
- **Files:** `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`
