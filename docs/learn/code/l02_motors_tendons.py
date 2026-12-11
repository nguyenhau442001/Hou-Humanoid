#!/usr/bin/env python3
"""Lesson 02: which motor drives which joint, through a joint or a tendon. python3 l02_motors_tendons.py"""
import mujoco

from common import model_path

m = mujoco.MjModel.from_xml_path(model_path())
J, T = mujoco.mjtTrn.mjTRN_JOINT, mujoco.mjtTrn.mjTRN_TENDON
driven = set()
for a in range(m.nu):
    tid = m.actuator_trnid[a, 0]
    if m.actuator_trntype[a] == J:                       # motor gan thang vao khop
        driven.add(tid)
    elif m.actuator_trntype[a] == T:                     # motor keo qua tendon -> nhieu khop
        adr, num = m.tendon_adr[tid], m.tendon_num[tid]
        driven.update(m.wrap_objid[adr:adr + num])
coupled = {m.eq_obj1id[e] for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT}
print("Khop khong motor va khong bi rang buoc (equality):")
for j in range(1, m.njnt):
    if j not in driven and j not in coupled:
        print("  ", mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j))
print("\nMotor chan + than (kieu truyen, kp, kv, mo-men toi da N.m):")
for a in range(m.nu):
    n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a)
    if any(k in n for k in ("hip", "knee", "ankle", "waist")):
        kind = "tendon" if m.actuator_trntype[a] == T else "joint"
        print(f"  {n:22s} {kind:6s} kp={m.actuator_gainprm[a, 0]:6.0f} kv={-m.actuator_biasprm[a, 2]:5.1f} "
              f"max={m.actuator_forcerange[a, 1]:5.0f}")
