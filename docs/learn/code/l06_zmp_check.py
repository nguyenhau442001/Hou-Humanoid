#!/usr/bin/env python3
"""Lesson 06: ZMP. Standing still, the ZMP measured from the foot contact forces (the centre of pressure) must sit
right under the centre of mass; then the largest forward acceleration before the robot tips back over its heel.

    python3 docs/learn/code/l06_zmp_check.py
"""
import mujoco
import numpy as np

from common import LOCO

G = 9.81
m = mujoco.MjModel.from_xml_path(str(LOCO))
d = mujoco.MjData(m)
mujoco.mj_resetDataKeyframe(m, d, m.key("home").id)
for _ in range(5000):                                      # 10 s: the robot sways slowly after the drop; while the
    mujoco.mj_step(m, d)                                   # CoM still accelerates, ZMP and CoM differ by (z/g)*a

# Centre of pressure = sum(force_z * position) / sum(force_z) over the contacts with the floor
f6 = np.zeros(6)
fz, px = [], []
for i in range(d.ncon):
    mujoco.mj_contactForce(m, d, i, f6)                    # f6[0] = normal force (the floor is flat: = force_z)
    fz.append(f6[0])
    px.append(d.contact[i].pos[0])
cop = float(np.dot(fz, px) / np.sum(fz))
com = d.subtree_com[1]                                     # whole-robot centre of mass
print(f"ZMP measured (contacts) x = {cop * 1000:+6.1f} mm")
print(f"CoM projected           x = {com[0] * 1000:+6.1f} mm   <- standing still: must be equal")

# Support area along x: heel and toe of the foot collision box
foot = d.body("l_foot_link")
geom = [g for g in range(m.ngeom) if m.geom_bodyid[g] == foot.id and m.geom_contype[g]][0]
centre_x, half = d.geom_xpos[geom][0], m.geom_size[geom][0]
heel, toe = centre_x - half, centre_x + half
print(f"heel {heel * 1000:+.0f} mm, toe {toe * 1000:+.0f} mm, CoM height z = {com[2]:.3f} m")

# ZMP = x - (z/g)*a  >= heel   ->   a_max = (x - heel) * g / z
a_max = (com[0] - heel) * G / com[2]
print(f"largest forward acceleration before tipping over the heel: {a_max:.2f} m/s^2")
