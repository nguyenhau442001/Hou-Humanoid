# Landmark takes

MediaPipe Pose and Hands landmarks recorded by `yuhou_webcam.py --record NAME`, one `NAME.npz` per take (format in
`humanoid_perception/scripts/landmark_log.py`). `--replay NAME` reruns retarget, IK and viewer on a take without a
camera or MediaPipe, as fast as it can. Takes hold body landmarks only, no images; keep each one short (about 2 MB a
minute).
