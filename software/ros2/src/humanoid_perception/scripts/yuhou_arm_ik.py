"""Wrist-position IK on top of the YuHou-01 angle retarget (yuhou_retarget.py), on the MuJoCo twin.

Copying joint angles keeps the arm's shape but not where the hands end up: MediaPipe's elbow is the weakest
landmark (close to the camera it reads the upper arm at ~0.12 m for ~0.28 m), and the robot's limbs differ from the
person's, so palms pressed together left the robot's hands ~1.7x too far apart. Here the wrist, which MediaPipe sees
well, sets where the robot's wrist goes:

    target = chest_robot + R_torso_robot @ (s * v),   v = person's wrist - chest (shoulder centre), torso frame
    s      = robot shoulder width / person shoulder width

and damped least squares moves shoulder pitch, roll, yaw and elbow there, starting from the angle retarget's
answer (so the elbow keeps the plane it read, the one free DoF of a 4-joint arm reaching a 3-D point):

    dq = J^T (J J^T + lambda^2 I)^-1 e,   e = target - wrist,   J = d wrist / d (pitch, roll, yaw, elbow)

clamped to the joint limits each step. The wrist and finger angles stay as retargeted. An arm whose wrist or
either shoulder is hidden keeps the angle retarget.

    python3 -m pytest software/ros2/src/humanoid_perception/test/test_yuhou_arm_ik.py
"""
import mujoco
import numpy as np

import pose_retarget as pr
import yuhou_retarget as yr

IK_JOINTS = ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow")


class WristIK:
    """Moves the robot's wrists (l/r_wrist_link origins) to targets given in the person's torso frame."""

    def __init__(self, model, iters=10, damping=0.05, tol=0.002):
        self.m, self.d = model, mujoco.MjData(model)
        self.iters, self.lam2, self.tol = iters, damping ** 2, tol
        self.qadr = {model.joint(j).name: model.jnt_qposadr[j] for j in range(model.njnt)}
        self.lims = {n: model.jnt_range[model.joint(n).id] for n in self.qadr}
        self.wrist = {s: model.body(f"{s}_wrist_link").id for s in "lr"}
        self.shoulder = {s: model.body(f"{s}_shoulder_pitch_link").id for s in "lr"}
        self.torso = model.body("torso_link").id
        self.arm = {s: [f"{s}_{a}_joint" for a in IK_JOINTS] for s in "lr"}
        self.dof = {s: [model.jnt_dofadr[model.joint(j).id] for j in self.arm[s]] for s in "lr"}
        self._fk({})
        self.width = float(np.linalg.norm(self.d.xpos[self.shoulder["l"]] - self.d.xpos[self.shoulder["r"]]))

    def _fk(self, q):
        for j, v in q.items():
            self.d.qpos[self.qadr[j]] = v
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)

    def solve(self, q, local):
        """q {joint: rad} with each arm in `local` {"l"/"r": wrist target, metres, torso frame from the chest}
        reached as closely as the arm and its limits allow."""
        q = dict(q)
        self._fk(q)
        chest = (self.d.xpos[self.shoulder["l"]] + self.d.xpos[self.shoulder["r"]]) / 2
        rot = self.d.xmat[self.torso].reshape(3, 3)
        goal = {s: chest + rot @ v for s, v in local.items()}
        jac = np.zeros((3, self.m.nv))
        for _ in range(self.iters):
            worst = 0.0
            for s, g in goal.items():
                e = g - self.d.xpos[self.wrist[s]]
                worst = max(worst, float(np.linalg.norm(e)))
                mujoco.mj_jacBody(self.m, self.d, jac, None, self.wrist[s])
                J = jac[:, self.dof[s]]
                dq = J.T @ np.linalg.solve(J @ J.T + self.lam2 * np.eye(3), e)
                for j, step in zip(self.arm[s], dq):
                    lo, hi = self.lims[j]
                    q[j] = float(np.clip(q[j] + step, lo, hi))
            if worst < self.tol:
                break
            self._fk(q)
        return q


def wrist_targets(lm, vis, mirror, min_vis, robot_width):
    """{robot side: wrist target in the torso frame, from the chest, scaled to the robot's shoulder width} for each
    arm whose wrist and both shoulders are seen."""
    R = pr.torso_frame(lm, vis, min_vis)
    if R is None:
        return {}
    flip = np.array([1.0, -1.0, 1.0]) if mirror else np.ones(3)
    chest = (lm[pr.L_SHOULDER] + lm[pr.R_SHOULDER]) / 2
    s = robot_width / float(np.linalg.norm(lm[pr.L_SHOULDER] - lm[pr.R_SHOULDER]))
    out = {}
    for side in "lr":
        person = ("r" if side == "l" else "l") if mirror else side
        wr = yr.ARM_LANDMARKS[person][2]
        if vis[wr] >= min_vis:
            out[side] = s * flip * (R.T @ (lm[wr] - chest))
    return out


class IKRetargeter(yr.Retargeter):
    """yr.Retargeter with the shoulder and elbow angles refined so the wrists land where the person's are."""

    def __init__(self, model, limits, mirror=True, min_vis=0.5, **kw):
        super().__init__(limits, mirror, min_vis, **kw)
        self.ik = WristIK(model)

    def _raw(self, lm, vis):
        q = super()._raw(lm, vis)
        lm = np.asarray(lm, dtype=float)
        vis = np.ones(len(lm)) if vis is None else np.asarray(vis, dtype=float)
        local = wrist_targets(lm, vis, self.mirror, self.min_vis, self.ik.width)
        return self.ik.solve(q, local) if local else q
