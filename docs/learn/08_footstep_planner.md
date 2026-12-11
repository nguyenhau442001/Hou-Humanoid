# Bài 08 — Footstep planner: chân nào bước, bước tới đâu

![Dấu chân và đồng hồ nhịp](img/l08_footsteps.svg)

Footstep planner có **hai phần tách rời**:

1. **Nhịp (lúc nào chân nào bước):** một đồng hồ chạy theo thời gian. Chân trụ và chân đá **đổi vai mỗi T giây**.
2. **Vị trí (bước tới đâu):** tính từ lệnh joystick (vx, vy, ωz).

## Chạy

```bash
python3 docs/learn/code/l08_footsteps.py               # vx = 0,3 m/s
python3 docs/learn/code/l08_footsteps.py 0 -0.1 0      # đi ngang sang phải
```

```
gait clock:
  t=0.00 s  phase=0.00  both feet down: shift the CoM onto the right foot
  t=0.25 s  phase=0.25  right stands, LEFT swings
  t=0.50 s  phase=0.50  both feet down: shift the CoM onto the left foot
  t=0.80 s  phase=0.80  left stands, RIGHT swings

footsteps (x forward, y left):
  start  L  x=+0.000  y=+0.100
  start  R  x=+0.000  y=-0.100
  step 1 L  x=+0.150  y=+0.100
  step 2 R  x=+0.300  y=-0.100
```

## Thấy gì, vì sao

**1. Đồng hồ nhịp = một máy trạng thái**

```python
phase = (t % (2*T)) / (2*T)            # 0 → 1, lặp lại mỗi 2 bước
nửa đầu:  "2 chân" (dời trọng tâm) → "phải trụ, TRÁI đá"
nửa sau:  "2 chân" (dời trọng tâm) → "trái trụ, PHẢI đá"
```

Pha "2 chân" là lúc dời trọng tâm sang chân trụ **trước** khi nhấc chân kia (bài 06, trường hợp 3).

**2. Vị trí dấu chân**

```
mỗi bước, thân (ước lượng) đi thêm:  Δx = vx·T,  Δy = vy·T,  Δθ = ωz·T
chân đá đặt tại:  thân + R(θ)·(0, ±10 cm)          (trái +, phải −)
ràng buộc:  2 chân cách nhau ≥ 14 cm;  đi ngang thì chân phía đó bước trước
```

vx = 0,3 m/s, T = 0,5 s: mỗi dấu chân trước dấu trước đó **15 cm**.

## Bài học từ một lỗi thật

Bản đầu của script: đồng hồ nói "nửa đầu chân **phải** đá", còn planner cho chân **trái** bước trước. Hai phần mỗi
phần đúng một mình, ghép lại thì robot nhấc đúng cái chân đang phải gánh trọng tâm: ngã. Sửa: một hàm `first_swing(vy)`
dùng chung cho cả hai. **Khi hai module cùng quyết định một việc, chỉ được có một nơi quyết định.**

## Liên hệ

- `yuhou00_gait.py` của YuHou-00 là đúng máy trạng thái này, chậm hơn: `T_SHIFT, T_SWING, T_SETTLE = 1.2, 1.2, 0.3` s.
- Observation RL của YuHou-00 có **gait clock `[sin, cos]`**: policy nhận đúng đồng hồ nhịp này để biết đến lượt chân
  nào, rồi tự học cách đặt chân.

## Tự thử

- `l08_footsteps.py 0 0 0.5` (xoay tại chỗ): dấu chân có bao giờ cách nhau dưới 14 cm không?
- Đổi `DS` từ 0,2 lên 0,5. Robot đi chậm và vững hơn hay nhanh hơn? Vì sao?
