#!/usr/bin/env python3
"""Lesson 07: a PD controller on one joint. A step of 0.3 rad on a joint with inertia J and a constant gravity load,
for three (kp, kd) pairs: how fast it gets there, how far it overshoots, and where it settles.

    python3 docs/learn/code/l07_pd_step.py

Assumed, not measured: J = 0.3 kg m^2 (roughly a shank and foot about the knee), gravity load 20 N m. The first pair
is the YuHou-01 knee actuator of yuhou01c2.xml (kp 1600, kv 40), clipped to its 216 N m peak.
"""
J, LOAD, TARGET, DT = 0.3, 20.0, 0.3, 0.0005
CASES = (("YuHou knee (stiff)", 1600.0, 40.0, 216.0),
         ("same kp, little kd", 1600.0, 3.0, 216.0),
         ("soft (RL-like)", 100.0, 5.0, 216.0))


def step_response(kp, kd, tau_max, t_end=1.5):
    q = qd = 0.0
    peak, rise = 0.0, None
    for i in range(int(t_end / DT)):
        tau = kp * (TARGET - q) - kd * qd                   # the PD law: spring towards the target, damper on speed
        tau = max(-tau_max, min(tau_max, tau))              # the motor cannot give more than its peak torque
        qdd = (tau - LOAD) / J                              # Newton for a rotating joint: J * acceleration = net torque
        qd += qdd * DT
        q += qd * DT
        peak = max(peak, q)
        if rise is None and q >= 0.9 * TARGET:
            rise = (i + 1) * DT
    return q, peak, rise


print(f"step {TARGET} rad, load {LOAD} N m, J {J} kg m^2")
print(f"{'case':22s} {'kp':>6s} {'kd':>5s} {'rise 90%':>9s} {'overshoot':>10s} {'final error':>12s} {'= load/kp':>10s}")
for name, kp, kd, tau_max in CASES:
    q, peak, rise = step_response(kp, kd, tau_max)
    over = max(0.0, peak - TARGET) / TARGET * 100
    rise_txt = f"{rise * 1000:.0f} ms" if rise else "never"
    print(f"{name:22s} {kp:6.0f} {kd:5.1f} {rise_txt:>9s} {over:9.0f}% {TARGET - q:11.4f}  {LOAD / kp:9.4f}")
