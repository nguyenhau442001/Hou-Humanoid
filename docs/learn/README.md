# Học lại từ gốc — YuHou-01

Mỗi bài là một việc nhỏ đã làm thật trên YuHou-01, theo cùng một khuôn: **chạy → thấy gì → vì sao → tự thử**.
Script chạy được ngay từ gốc repo, không cần ROS. Bản HTML (hình nhúng sẵn, đọc trên điện thoại): mở file `.html`
cùng tên sau khi chạy `python3 docs/engineering/md_html.py`.

**[Sổ công thức](00_cong_thuc.md):** mọi công thức động học, cân bằng, điều khiển ở một chỗ, kèm quy ước trục và dấu góc khớp.

| Bài | Học gì | Script |
| --- | --- | --- |
| [01 — Đọc một model MuJoCo](01_doc_model.md) | nq, nv, nu, cảm biến, keyframe; model "train được" cần gì | [`l01_read_model.py`](code/l01_read_model.py) |
| [02 — Motor và tendon](02_motor_tendon.md) | khớp thường, cổ chân song song, equality | [`l02_motors_tendons.py`](code/l02_motors_tendons.py) |
| [03 — Cảm biến và tư thế home](03_cam_bien_va_home.md) | kiểm tra bằng m·g, vì sao gối khuỵu | [`l03_sensors_home.py`](code/l03_sensors_home.py) |
| [04 — Từ joystick tới khớp](04_joystick_toi_khop.md) | vì sao humanoid cần cả chuỗi tầng, RL thay tầng nào | — |
| [05 — IK chân](05_ik_chan.md) | định lý cos, toán mẫu, kiểm tra bằng FK và MuJoCo | [`l05_leg_ik.py`](code/l05_leg_ik.py) |
| [06 — Cân bằng và ZMP](06_can_bang_zmp.md) | con lắc ngược, vì sao tăng tốc làm ngã ngửa, 3 lớp giữ thăng bằng | [`l06_zmp_check.py`](code/l06_zmp_check.py) |
| [07 — Bộ điều khiển PD](07_bo_dieu_khien_pd.md) | lò xo và giảm chấn, sai số = tải / kp, vì sao không dùng PID | [`l07_pd_step.py`](code/l07_pd_step.py) |
| [08 — Footstep planner](08_footstep_planner.md) | đồng hồ nhịp thay phiên chân, vị trí dấu chân từ joystick | [`l08_footsteps.py`](code/l08_footsteps.py) |
| [09 — Góc khớp tại t = T1](09_tu_the_tai_t1.md) | chân trụ + chân đá: tách roll và pitch, kiểm tra trên robot thật | [`l09_pose_at_t1.py`](code/l09_pose_at_t1.py) |

Thứ tự tiếp theo: quỹ đạo chân đá theo thời gian → dồn trọng tâm bằng LIPM → dậm chân tại chỗ → bước tới.
