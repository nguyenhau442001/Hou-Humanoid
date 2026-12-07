#!/usr/bin/env python3
"""Render YuHou-01 (Rev.A or Rev.B) standing, held by its servos for a second: front, side, rear and three-quarter
views side by side, or one pose from the clearance set.

    MUJOCO_GL=egl python3 sim/mujoco/render_yuhou01.py --rev b --out yuhou01b_views.png
    MUJOCO_GL=egl python3 sim/mujoco/render_yuhou01.py --rev b --pose "squat 90" --views 3q --out squat.png
"""
import argparse
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_yuhou01 as check  # noqa: E402
from clearance_yuhou01 import POSES, STAND  # noqa: E402

VIEWS = {"front": 180, "3q": 145, "side": 90, "rear": 0}


def render(sp, views, pose=None, width=720, height=1080, lookat=0.88, distance=3.0):
    m = check.load(sp)
    if pose is None:
        d, _, _ = check.settle(m, check.pose(m, 10), 1.0)
    else:
        d = mujoco.MjData(m)
        for name, q in {**STAND, **POSES[pose]}.items():
            d.qpos[m.joint(name).qposadr[0]] = q
        mujoco.mj_forward(m, d)
        d.qpos[2] -= min(d.site(f"{s}_sole").xpos[2] for s in "lr")
        mujoco.mj_forward(m, d)
    r = mujoco.Renderer(m, height, width)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0, 0, lookat]
    cam.distance, cam.elevation = distance, -6
    out = []
    for v in views:
        cam.azimuth = VIEWS[v]
        r.update_scene(d, cam)
        out.append(r.render())
    return np.hstack(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", choices=sorted(check.SPECS), default="b")
    ap.add_argument("--views", default="front,side,rear,3q")
    ap.add_argument("--pose", choices=sorted(POSES))
    ap.add_argument("--lookat", type=float, default=0.88, help="height the camera aims at, m")
    ap.add_argument("--distance", type=float, default=3.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    img = render(check.SPECS[a.rev], a.views.split(","), a.pose, lookat=a.lookat, distance=a.distance)
    Image.fromarray(img).save(a.out)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
