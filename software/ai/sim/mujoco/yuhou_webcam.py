#!/usr/bin/env python3
"""YuHou-01 copies you from the Mac webcam in MuJoCo, no ROS: MediaPipe Pose + Hands -> yuhou_retarget (arms 6-DoF,
waist, neck) and yuhou_hand_retarget (five fingers) -> the yuhou01c2.xml twin, posed kinematically (no physics; the
legs hold zero). One window: you (selfie view, landmarks drawn) beside the robot seen from the front, so with mirror
on it moves like your reflection. On exit it prints the frame rate and the processing latency per stage, from the
frame leaving the camera to the robot on screen (the camera's own exposure and transfer, ~1-2 frames, comes on top).

Needs: python3 -m pip install "mediapipe==0.10.*" mujoco opencv-python. The two MediaPipe models (~10 MB) are
downloaded once to ~/.cache/yuhou. macOS asks for camera access for the terminal app on the first run.
    python3 software/ai/sim/mujoco/yuhou_webcam.py                  # q or Esc quits
    python3 software/ai/sim/mujoco/yuhou_webcam.py --pose-model lite --no-hands
    python3 software/ai/sim/mujoco/yuhou_webcam.py --source clip.mp4 --seconds 20 --headless   # benchmark

MediaPipe's hand labels assume a mirrored (selfie) image, which an unflipped webcam frame is not, so each hand takes
its label from the nearest wrist of the Pose landmarks instead (the swapped MediaPipe label if no wrist is seen).
"""
import argparse
import sys
import time
import urllib.request
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "ros2" / "src" / "humanoid_perception" / "scripts"))
import pose_retarget as pr  # noqa: E402
import yuhou_hand_retarget as hr  # noqa: E402
import yuhou_retarget as yr  # noqa: E402

MJCF = HERE / "yuhou01c2.xml"
CACHE = Path("~/.cache/yuhou").expanduser()
URL = "https://storage.googleapis.com/mediapipe-models/"
POSE_URL = URL + "pose_landmarker/pose_landmarker_{0}/float16/latest/pose_landmarker_{0}.task"
HAND_URL = URL + "hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"
STAGES = ("pose", "hands", "retarget", "render", "total")


def ensure_model(url):
    """Local path of a MediaPipe model, downloaded on first use."""
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"downloading {path.name} to {CACHE}")
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(path)
    return str(path)


def pose_of(result, min_vis):
    """(33x3 world landmarks, visibilities, {"Left"/"Right": image xy of the visible wrists}, 33x2 image xy) of the
    first person, or None."""
    if not result.pose_world_landmarks:
        return None
    world, img = result.pose_world_landmarks[0], result.pose_landmarks[0]
    lm = np.array([(p.x, p.y, p.z) for p in world])
    vis = np.array([1.0 if p.visibility is None else p.visibility for p in img])
    xy = np.array([(p.x, p.y) for p in img])
    wrists = {s: xy[i] for s, i in (("Left", pr.L_WRIST), ("Right", pr.R_WRIST)) if vis[i] >= min_vis}
    return lm, vis, wrists, xy


def hands_of(result, wrists):
    """({label: 21x3 world landmarks}, [21x2 image xy]) of the detected hands."""
    xy = [np.array([(p.x, p.y) for p in h]) for h in result.hand_landmarks]
    labels = hr.label_hands([h[hr.WRIST] for h in xy], [h[0].category_name for h in result.handedness], wrists)
    hands = {s: np.array([(p.x, p.y, p.z) for p in w])
             for s, w in zip(labels, result.hand_world_landmarks) if s is not None}
    return hands, xy


class Robot:
    """The twin posed from joint targets, rendered from the front."""

    def __init__(self, w, h):
        self.model = mujoco.MjModel.from_xml_path(str(MJCF))
        self.data = mujoco.MjData(self.model)
        self.adr = {self.model.joint(j).name: self.model.jnt_qposadr[j] for j in range(self.model.njnt)}
        self.ren = mujoco.Renderer(self.model, h, w)
        self.cam = mujoco.MjvCamera()
        self.cam.azimuth, self.cam.elevation, self.cam.distance = 180.0, -5.0, 2.6
        self.cam.lookat[:] = (0.0, 0.0, 0.95)

    def show(self, q):
        for j, v in q.items():
            self.data.qpos[self.adr[j]] = v
        mujoco.mj_kinematics(self.model, self.data)
        mujoco.mj_camlight(self.model, self.data)
        self.ren.update_scene(self.data, self.cam)
        return self.ren.render()


def draw(cv2, img, pts, color):
    h, w = img.shape[:2]
    for x, y in pts:
        cv2.circle(img, (int((1 - x) * w), int(y * h)), 3, color, -1)       # selfie view: x flipped


def report(times, wall, seen):
    n = len(times["total"])
    if n < 2:
        print("no frames processed")
        return
    print(f"{n} frames in {wall:.1f} s: {n / wall:.1f} fps; person in {seen['person']} frames, "
          f"{seen['hands'] / n:.1f} hands per frame")
    for s in STAGES:
        ms = 1000 * np.array(times[s])
        print(f"  {s:9s} median {np.median(ms):6.1f} ms   p95 {np.percentile(ms, 95):6.1f} ms")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", default="0", help="camera index or video file (default 0)")
    ap.add_argument("--pose-model", default="full", choices=("lite", "full", "heavy"))
    ap.add_argument("--no-hands", action="store_true", help="arms, waist and neck only")
    ap.add_argument("--no-mirror", action="store_true", help="your right drives the robot's right")
    ap.add_argument("--seconds", type=float, default=0.0, help="stop after this long (0: until q)")
    ap.add_argument("--headless", action="store_true", help="no window (benchmark)")
    ap.add_argument("--min-vis", type=float, default=0.5)
    args = ap.parse_args()

    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    video = vision.RunningMode.VIDEO
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=ensure_model(POSE_URL.format(args.pose_model))),
        running_mode=video, num_poses=1))
    hand = None if args.no_hands else vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=ensure_model(HAND_URL)), running_mode=video, num_hands=2))

    src = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        sys.exit(f"cannot open {args.source} (macOS: allow camera access for the terminal app in System Settings > "
                 "Privacy & Security > Camera, then restart the terminal)")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    robot = Robot(480, 480)
    mirror = not args.no_mirror
    body = yr.Retargeter(yr.load_limits(robot.model), mirror, args.min_vis)
    params = hr.load_params(robot.model)
    fingers = hr.HandRetargeter(yr.load_limits(robot.model, hr.JOINTS), params, mirror)
    times, seen = {s: [] for s in STAGES}, {"person": 0, "hands": 0}
    t0, last_ms = time.perf_counter(), -1
    title = "YuHou-01 imitation (q quits)"
    try:
        while not args.seconds or time.perf_counter() - t0 < args.seconds:
            ok, frame = cap.read()
            if not ok:
                break
            t_cap = time.perf_counter()
            t = t_cap - t0
            last_ms = max(int(t * 1000), last_ms + 1)          # VIDEO mode needs increasing timestamps
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            found = pose_of(pose.detect_for_video(image, last_ms), args.min_vis)
            t_pose = time.perf_counter()
            hands, hand_xy = hands_of(hand.detect_for_video(image, last_ms), found[2] if found else {}) \
                if hand else ({}, [])
            t_hand = time.perf_counter()
            q = body.update(found[0], found[1], t) if found else dict(body.q)
            if hand:
                q.update(hr.couple(fingers.update(hands, None, t), params))
            seen["person"] += found is not None
            seen["hands"] += len(hands)
            t_ret = time.perf_counter()
            robot_img = robot.show(q)
            t_ren = time.perf_counter()
            if not args.headless:
                img = cv2.flip(frame, 1)
                img = cv2.resize(img, (img.shape[1] * 480 // img.shape[0], 480))
                if found:
                    draw(cv2, img, found[3][:25], (0, 200, 0))
                for pts in hand_xy:
                    draw(cv2, img, pts, (0, 180, 255))
                fps = len(times["total"]) / max(t, 1e-6)
                lat = 1000 * np.median(times["total"][-30:]) if times["total"] else 0.0
                cv2.putText(img, f"{fps:4.1f} fps  {lat:3.0f} ms  hands {len(hands)}  mirror {mirror}", (10, 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0) if found else (0, 0, 255), 2)
                cv2.imshow(title, np.hstack([img, cv2.cvtColor(robot_img, cv2.COLOR_RGB2BGR)]))
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
            t_end = time.perf_counter()
            for s, dt in zip(STAGES, (t_pose - t_cap, t_hand - t_pose, t_ret - t_hand, t_ren - t_ret,
                                      t_end - t_cap)):
                times[s].append(dt)
    except KeyboardInterrupt:
        pass
    finally:
        wall = time.perf_counter() - t0
        cap.release()
        pose.close()
        if hand:
            hand.close()
        cv2.destroyAllWindows()
    report(times, wall, seen)


if __name__ == "__main__":
    main()
