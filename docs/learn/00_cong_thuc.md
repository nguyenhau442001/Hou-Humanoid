# Sổ công thức — động học, cân bằng, điều khiển (YuHou-01)

Mọi công thức các bài học đã dùng, ở một chỗ. Mỗi công thức có: ký hiệu, ví dụ số thật của YuHou-01, và bài học +
hàm Python đã kiểm chứng nó. **Thêm công thức mới vào đây cùng lúc với bài học dùng nó.**

![Quy ước trục và dấu góc khớp](img/l00_conventions.svg)

**Hằng số YuHou-01:** đùi L1 = 0,426 m · cẳng chân L2 = 0,421 m · hông cách tâm pelvis ±0,10 m · tâm cổ chân cao
0,075 m · khối lượng m = 54,69 kg · g = 9,81 m/s² · trọng tâm ở `home` z ≈ 0,958 m · bàn chân: gót −0,11 m, mũi
+0,17 m (so với cổ chân).

## 1. Động học chân

### 1.1 Động học thuận (FK), mặt bên — bài 05, `l05_leg_ik.leg_fk`

```
θ1 = −hip_pitch                  (góc đùi so với phương thẳng đứng)
θ2 = −hip_pitch − knee           (góc cẳng chân)
x  = L1·sin θ1 + L2·sin θ2       (cổ chân, phía trước hông)
z  = L1·cos θ1 + L2·cos θ2       (cổ chân, phía dưới hông)
```

Ví dụ: hip −0,2421, knee 0,4871 → x = 0,000 m, z = 0,822 m.

### 1.2 Động học ngược (IK) 2 đoạn, mặt bên — bài 05, `l05_leg_ik.leg_ik`

```
d           = √(x² + z²)                                   có nghiệm khi d ≤ L1 + L2 = 0,847 m
góc_trong   = acos((L1² + L2² − d²) / (2·L1·L2))           định lý cos, góc ở gối
knee        = π − góc_trong
φ           = atan2(x, z)                                  hướng hông → cổ chân
α           = acos((L1² + d² − L2²) / (2·L1·d))            định lý cos, góc ở hông
hip_pitch   = −(φ + α)
ankle_pitch = −(hip_pitch + knee)                          đế chân phẳng
```

Ví dụ: x = 0, z = 0,822 → hip −0,2421 · knee 0,4871 · ankle −0,2450 rad.

### 1.3 IK chân 6 khớp: tách roll và pitch — bài 09, `l09_pose_at_t1.leg_joints`

Dùng được vì 3 trục hông giao nhau tại 1 điểm, 2 trục cổ chân cũng vậy.

```
(dx, dy, dz) = cổ_chân − hông             dz lấy dương theo chiều xuống
hip_roll     = atan2(dy, dz)              nhìn từ phía trước
ankle_roll   = −hip_roll
z'           = √(dy² + dz²)               chiều dài chân trong mặt nghiêng
(hip_pitch, knee, ankle_pitch) = IK_2_đoạn(x = dx, z = z')     công thức 1.2
hip_yaw      = hướng θ của dấu chân       (0 khi đi thẳng)
```

Ví dụ t = T1: chân trụ dy = 0,06, dz = 0,80 → roll +4,3°, gối 37,4°; chân đá dz = 0,75 → roll +4,6°, gối 54,7°.

### 1.3b Hông = 3 khớp bản lề, không phải khớp cầu `ball`

Ba hinge yaw → roll → pitch có trục cắt nhau cho cùng chuyển động như một khớp cầu, nhưng mỗi trục có 1 motor thật.
Thứ tự là góc Euler: đổi thứ tự là đổi kết quả. Khi hip_roll → ±90° thì trục yaw trùng trục pitch (*gimbal lock*);
giới hạn roll ±45° tránh được. Khớp `ball` của MuJoCo không có motor thật tương ứng: không dùng cho twin.

### 1.3c Trục lệch nhau dọc theo chân: vẫn giải tay được — YuHou-00

YuHou-00: trục pitch hông thấp hơn trục roll 28,4 mm; trục roll cổ chân thấp hơn trục pitch 30,7 mm. Các đoạn lệch
nằm dọc chân, tức là trong mặt nghiêng của chân, nên chỉ cần trừ ra trước khi giải tam giác:

```
(dx, dy, dz) = điểm_roll_cổ_chân − điểm_roll_hông
hip_roll     = atan2(dy, dz)                              không đổi
z'           = √(dy² + dz²) − lệch_hông − lệch_cổ_chân     trừ 2 đoạn lệch
(hip_pitch, knee, ankle_pitch) = IK_2_đoạn(dx, z')
```

Kiểm tra trên YuHou-00 (L1 = L2 = 0,115 m), 3 vị trí bàn chân: sai số 0,00 mm, đế chân nghiêng 0,00°.
**Quy tắc thiết kế hông giá rẻ:** trục yaw đi qua tâm hông; roll và pitch được lệch dọc chân; không lệch ngang
hay trước sau (lúc đó phải dùng IK số); mỗi trục có ổ bi đỡ phía đối diện servo.

### 1.4 Đế chân phẳng — bài 03, 05, 09

```
hip_pitch + knee + ankle_pitch = 0        (3 khớp cùng trục y, góc cộng dồn)
hip_roll  + ankle_roll         = 0
```

### 1.5 Cổ chân song song: motor ↔ khớp — bài 02

```
a = pitch + roll          pitch = (a + b) / 2
b = pitch − roll          roll  = (a − b) / 2
```

(chân trái; chân phải đổi dấu roll, xem tendon trong `yuhou01c2.xml`)

## 2. Cân bằng

### 2.1 Tâm áp lực = ZMP đo được — bài 06, `l06_zmp_check.py`

```
ZMP_x = Σ(F_z,i · x_i) / Σ F_z,i          trên mọi điểm chạm đất i
```

### 2.2 Con lắc ngược tuyến tính (LIPM) — bài 06

```
ZMP   = x_CoM − (z_CoM / g) · ẍ_CoM       phải nằm trong bàn chân (gót → mũi)
ẍ_CoM = (g / z_CoM) · (x_CoM − ZMP)       cùng công thức, viết theo chiều "trọng tâm bị đẩy đi đâu"
```

Ví dụ: CoM ở trước ZMP 5 cm → ẍ = (9,81 / 0,958) × 0,05 = 0,51 m/s², trọng tâm ngã dần ra trước.

### 2.3 Gia tốc tối đa trước khi ngã ngửa — bài 06

```
ẍ_max = (x_CoM − x_gót) · g / z_CoM
```

YuHou ở `home`: (0,0087 + 0,109) × 9,81 / 0,958 = **1,20 m/s²**.

### 2.4 Capture point (điểm phải đặt chân để dừng lại) — bài 06

```
ω     = √(g / z_CoM)                      YuHou: √(9,81 / 0,958) = 3,20 s⁻¹
x_cp  = x_CoM + ẋ_CoM / ω
```

Ví dụ: đi 0,3 m/s → muốn dừng hẳn, phải đặt chân trước trọng tâm 0,3 / 3,20 = **9,4 cm**.

### 2.5 Kiểm tra cảm biến lực chân — bài 03

```
Σ F_chân = m · g = 54,69 × 9,81 = 536,5 N        (khi đứng yên)
a_IMU    = (0, 0, 9,81)                           (khi đứng yên)
```

## 3. Điều khiển khớp

### 3.1 Luật PD — bài 07, `l07_pd_step.step_response`

```
τ = kp · (q* − q) − kd · q̇                MuJoCo: <position kp=".." kv="..">, kv chính là kd
```

Gối YuHou: kp = 1600, kd = 40, giới hạn 216 N·m.

### 3.2 Sai số còn lại khi có tải — bài 07

```
sai_số = τ_tải / kp                        kp = 1600, tải 20 N·m → 0,0125 rad; kp = 100 → 0,2 rad
```

### 3.3 Giảm chấn tới hạn (không vọt lố) — bài 07

```
kd_tới_hạn = 2 · √(kp · J)                 kp = 1600, J = 0,3 kg·m² → 43,8
```

kd nhỏ hơn nhiều → vọt lố (kd = 3 → 66 %); kd lớn hơn nhiều → chậm.

## 4. Đi bộ và joystick

### 4.1 Đồng hồ nhịp — bài 08, `l08_footsteps.gait_state`

```
phase = (t mod 2T) / 2T                    0 → 1, mỗi chu kỳ = 2 bước
nửa đầu: [2 chân: dời trọng tâm] → [phải trụ, TRÁI đá]
nửa sau: [2 chân: dời trọng tâm] → [trái trụ, PHẢI đá]        (khi chân trái bước trước)
```

### 4.2 Vị trí dấu chân — bài 08, `l08_footsteps.footsteps`

```
θ  += ωz · T
x  += vx·T·cos θ − vy·T·sin θ
y  += vx·T·sin θ + vy·T·cos θ
chân = (x, y) + R(θ) · (0, ±W)             W = 0,10 m;  2 chân cách nhau ≥ 0,14 m
```

vx = 0,3 m/s, T = 0,5 s → mỗi dấu chân trước dấu trước 15 cm.

### 4.3 So sánh: xe 2 bánh (vì sao humanoid khó hơn) — bài 04

```
ω_trái = (vx − ωz·B/2) / r       ω_phải = (vx + ωz·B/2) / r       B: khoảng cách 2 bánh, r: bán kính
```

Ví dụ vx = 0,3, ωz = 0,5, B = 0,3, r = 0,05 → 4,5 và 7,5 rad/s. Một công thức là xong; humanoid cần cả mục 4 + 2 + 1.

## Chưa có (sẽ thêm cùng bài học)

- Quỹ đạo chân đá theo thời gian (spline nâng 5 cm, đặt xuống mượt)
- Preview control cho quỹ đạo trọng tâm (LIPM + ZMP mong muốn)
- Jacobian và IK số (khi chân không còn tách được roll/pitch, ví dụ có hip yaw ≠ 0)
