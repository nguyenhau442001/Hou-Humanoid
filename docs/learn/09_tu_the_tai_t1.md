# Bài 09 — Góc từng khớp chân tại một thời điểm: t = T1

| Nhìn vào mặt robot | Góc 3/4 |
| :---: | :---: |
| <img src="img/l09_t1_front.png" width="300" alt="YuHou-01 tại T1, phía trước"> | <img src="img/l09_t1_side.png" width="300" alt="YuHou-01 tại T1, góc 3/4"> |

**t = T1:** chân phải trụ, chân trái đang ở giữa pha đá (bài 08). Hình trên là YuHou-01 thật trong MuJoCo, đặt đúng
các góc tính ra dưới đây.

## Bước 0 — Dữ liệu từ các planner

| Thứ | Giá trị | Lấy từ đâu |
| --- | --- | --- |
| Pelvis | x = 0, y = −0,06, z = 0,875 m | planner trọng tâm: nằm trên chân trụ, lệch 6 cm sang phải |
| Cổ chân phải | (0; −0,10; 0,075) | dấu chân, đặt phẳng trên sàn |
| Cổ chân trái | (0; +0,10; 0,125) | giữa quỹ đạo đá: đi ngang qua chân trụ, nhấc 5 cm |
| Hông trái / phải | pelvis ± (0; 0,10; 0) | kích thước YuHou-01 |

## Bước 1 — Vector hông → cổ chân

```
PHẢI: hông (0; −0,16; 0,875) → cổ chân (0; −0,10; 0,075):  dx = 0,  dy = +0,06,  dz = 0,800
TRÁI: hông (0; +0,04; 0,875) → cổ chân (0; +0,10; 0,125):  dx = 0,  dy = +0,06,  dz = 0,750
```

## Bước 2 — Tách thành 2 hình chiếu (vì trục hông và trục cổ chân giao nhau tại 1 điểm)

![Mặt trước: roll. Mặt bên: pitch](img/l09_geometry.svg)

**Mặt trước (roll):** chân nghiêng sang bên một góc

```
hip_roll   = atan2(dy, dz)       PHẢI: atan2(0,06; 0,80) = +0,0749 rad (+4,3°)
                                 TRÁI: atan2(0,06; 0,75) = +0,0798 rad (+4,6°)
ankle_roll = −hip_roll           để đế chân phẳng
z'         = √(dy² + dz²)        PHẢI: 0,802 m      TRÁI: 0,752 m   ← chiều dài chân trong mặt nghiêng
```

Cả hai chân nghiêng **cùng chiều**, như một hình bình hành: dời pelvis sang phải là cả hai chân cùng ngả.

**Mặt bên (pitch):** đúng IK 2 đoạn của bài 05, với x = dx, z = z'

```
PHẢI (z' = 0,802): hip_pitch −0,3245   knee +0,6531 (37,4°)   ankle_pitch −0,3285
TRÁI (z' = 0,752): hip_pitch −0,4741   knee +0,9543 (54,7°)   ankle_pitch −0,4802
```

Chân đá ngắn đi 5 cm (vì nhấc lên) → gối gập thêm 17°. **Nhấc chân = gập gối, không phải co cả chân lên.**

## Kết quả và kiểm tra

```bash
python3 docs/learn/code/l09_pose_at_t1.py             # thêm --render để chụp lại 2 ảnh (cần MUJOCO_GL=egl trên Linux)
```

```
MuJoCo check (twin ankle vs wanted, sole tilt):
    l: error 0.00 mm, sole tilt 0.00 deg
    r: error 0.00 mm, sole tilt 0.00 deg
```

Đặt 12 góc lên robot thật: cổ chân về đúng chỗ, đế chân phẳng tuyệt đối.

## Để ý

- **hip_yaw = 0** vì đi thẳng. Khi xoay (ωz ≠ 0), yaw lấy từ hướng θ của dấu chân (bài 08).
- Đây là **một khung hình**. Đi bộ thật là chạy lại phép tính này 100–200 lần mỗi giây, với pelvis và cổ chân trái
  đổi theo thời gian (quỹ đạo).
- Pelvis lệch 6 cm là con số minh họa. Giá trị thật do planner trọng tâm (LIPM, bài 06) tính, sao cho ZMP nằm trong
  bàn chân phải.

## Tự thử

- Đổi cổ chân trái thành x = +0,15 (sắp chạm đất ở dấu kế tiếp). Gối trái gập nhiều hơn hay ít hơn, vì sao?
- Đổi pelvis y = −0,10 (nằm ngay trên chân phải). hip_roll chân phải còn bao nhiêu?
