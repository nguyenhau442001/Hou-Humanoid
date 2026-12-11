#!/usr/bin/env python3
"""Lesson 01: load a MuJoCo model and read its size. python3 docs/learn/code/l01_read_model.py [model.xml]"""
import mujoco

from common import model_path

m = mujoco.MjModel.from_xml_path(model_path())
print(f"nq={m.nq}  nv={m.nv}  nu={m.nu}  bodies={m.nbody}  sensors={m.nsensor}  keyframes={m.nkey}")
print(f"total mass = {sum(m.body_mass):.2f} kg   timestep = {m.opt.timestep * 1000:.1f} ms")
for j in range(1, m.njnt):                                  # joint 0 is the free joint of the pelvis
    name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
    if any(w in name for w in ("index", "middle", "ring", "little", "thumb")):
        continue                                            # fingers: skip, they are many and alike
    lo, hi = m.jnt_range[j]
    print(f"  {name:26s} range [{lo:6.2f}, {hi:6.2f}] rad")
