# Học lại từ gốc — YuHou-01

Mỗi bài là một việc nhỏ đã làm thật trên YuHou-01, theo cùng một khuôn: **chạy → thấy gì → vì sao → tự thử**.
Script chạy được ngay từ gốc repo, không cần ROS. Bản HTML (hình nhúng sẵn, đọc trên điện thoại): mở file `.html`
cùng tên sau khi chạy `python3 docs/engineering/md_html.py`.

| Bài | Học gì | Script |
| --- | --- | --- |
| [01 — Đọc một model MuJoCo](01_doc_model.md) | nq, nv, nu, cảm biến, keyframe; model "train được" cần gì | [`l01_read_model.py`](code/l01_read_model.py) |
| [02 — Motor và tendon](02_motor_tendon.md) | khớp thường, cổ chân song song, equality | [`l02_motors_tendons.py`](code/l02_motors_tendons.py) |
| [03 — Cảm biến và tư thế home](03_cam_bien_va_home.md) | kiểm tra bằng m·g, vì sao gối khuỵu | [`l03_sensors_home.py`](code/l03_sensors_home.py) |
| [04 — Từ joystick tới khớp](04_joystick_toi_khop.md) | vì sao humanoid cần cả chuỗi tầng, RL thay tầng nào | — |
| [05 — IK chân](05_ik_chan.md) | định lý cos, toán mẫu, kiểm tra bằng FK và MuJoCo | [`l05_leg_ik.py`](code/l05_leg_ik.py) |

Thứ tự tiếp theo: dồn trọng tâm → dậm chân tại chỗ → ZMP → bước tới (bài 04, phần b–d).
