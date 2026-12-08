# Mini humanoid sketches (v0.5)

**Main shell: A2 · YuHou v2.0 — cute outside, capable inside.** A1's face in Pico's suit, every part a soft
capsule or dome. Perception and expression are separate: the IMX219 camera and a VL53L0X ToF sit behind
their own forehead window, while one 2.42″ OLED behind the visor draws the eyes and mouth. Ears are I2S MEMS
mic grilles, each foot has heel and toe FSRs, the neck sits in an orange collar ring, Vietnam flag on the chest.

![YuHou, main shell](images/a2_yuhou.png)

![YuHou side, rear and feet](images/yuhou_views.png)

![YuHou expressions](images/yuhou_faces.png)

## Mechanical skeleton v2.1

Drawn from the retired 303 mm robot model (`gen_robot.py`, since removed), J01–J20 with every axis, with the YuHou shell overlaid to check the fit.
Open items from the fit check: arms sit inside the torso shell (shoulder-roll offset 5 → 13 mm proposed),
elbow and hip/ankle-roll housings need room, and the 2.42″ OLED plus the camera board do not fit the head.

![Mechanical skeleton](images/skeleton.png)

![Skeleton details](images/skeleton_details.png)

![TF frames](images/frames.png)

## Hero family

| A1 · Hero | A3 · Pico | A4 · Luno | A5 · Kiko |
| --- | --- | --- | --- |
| ![A1](images/main.png) | ![Pico](images/a3_pico.png) | ![Luno](images/a4_luno.png) | ![Kiko](images/a5_kiko.png) |

All five share the same 20-DoF skeleton, joint axes and 303 mm height; only the shell changes.

## Reference boards

Claude Design canvas source for the 20-DoF mini humanoid. Shell A (cute) is the hero,
shell B (armor) is the villain; both share the same skeleton and joint axes. All geometry is drawn in mm
from the retired 303 mm model (`gen_robot.py`, since removed; 481 g at the time). The robot that will be built is
the CAD in `hardware/mechanical/`; its mass is in [`docs/engineering/mass_budget.md`](../../docs/engineering/mass_budget.md).

| Front | Side |
| --- | --- |
| ![Front view](images/main.png) | ![Side view](images/side.png) |

### Villain · shell B

![Shell B villain](images/shell_b.png)

Pauldrons widen it to about 132 mm (A: 119) and must ride on the upper arm so shoulder roll stays free.

![20-joint servo map](images/joints.png)

![BOM](images/bom.png)

![GA drawing](images/drawing.png)

| File | Artboard |
| --- | --- |
| `A2_YuHou.dc.html` | **Main shell** · YuHou v2.0 |
| `YuHou_Views.dc.html` | YuHou side, rear and foot underside (FSR pads) |
| `YuHou_Faces.dc.html` | YuHou expression set on the OLED |
| `Skeleton.dc.html` | v2.1 mechanical skeleton J01–J20, front / side / rear, fit check |
| `Skeleton_Details.dc.html` | J01–J20 table, head packaging and sensor view, foot, pelvis, arm |
| `Frames.dc.html` | TF frames (REP-103 / REP-120), sensor frames, TF tree of the retired `humanoid.urdf` |
| `Main.dc.html` | A1 · Hero front view, with part sizes and joint heights |
| `A3_Pico.dc.html`, `A4_Luno.dc.html`, `A5_Kiko.dc.html` | Hero family variants |
| `ShellB.dc.html` | Shell B (villain) armor, front and side |
| `Side.dc.html` | Side view with depths, internal layout and CoM (146 mm) |
| `Joints.dc.html` | 20-joint map, colored by servo (DS843MG / MG90S / SG90) |
| `BOM.dc.html` | Bill of materials v0.9 (leg v4: DS3218 + DS3225 knees), cheapest prices found (Nov 2026), about 9.36M VND |
| `Drawing.dc.html` | GA drawing, first-angle projection (front, side, top), A1 at 1:1 |
| `canvas.json` | Canvas layout |
| `images/*.png` | Rendered exports of the three artboards |

The `.dc.html` files render inside Claude Design (they load its `support.js`); the SVG
inside each file is plain and can be copied out on its own.
