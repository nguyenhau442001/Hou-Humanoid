#!/usr/bin/env python3
"""Lesson 03: check sensors with physics, and the home pose. python3 docs/learn/code/l03_sensors_home.py"""
import mujoco
import numpy as np

from common import model_path

m = mujoco.MjModel.from_xml_path(model_path())
d = mujoco.MjData(m)
mujoco.mj_resetDataKeyframe(m, d, m.key("home").id)        # start from the "home" pose, not from qpos0
for _ in range(1000):                                      # 2 s: let the contacts settle
    mujoco.mj_step(m, d)

print("imu_acc      ", d.sensor("imu_acc").data.round(2), " <- at rest: only gravity, 9.81 on z")
feet = d.sensor("l_foot_touch").data[0] + d.sensor("r_foot_touch").data[0]
print(f"feet total    {feet:.1f} N   m*g = {sum(m.body_mass) * 9.81:.1f} N   <- must be equal")

for s in "lr":                                             # home keeps the soles flat: hip + knee + ankle = 0
    tilt = np.degrees(np.arccos(d.body(f"{s}_foot_link").xmat[8]))
    print(f"{s} foot tilt   {tilt:.2f} deg")
print(f"pelvis height {d.qpos[2]:.3f} m")
