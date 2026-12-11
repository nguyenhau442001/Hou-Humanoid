# Bài 06 — Cân bằng: ZMP phải nằm trong bàn chân

![Ba trường hợp của con lắc ngược](img/l06_zmp.svg)

Robot đứng được coi như một **con lắc ngược**: khối trọng tâm (CoM) ở trên đầu cột, cột đứng trên bàn chân. Quy
tắc duy nhất: **ZMP (Zero Moment Point) phải nằm trong vùng bàn chân đang chạm đất.** Ra ngoài là bàn chân lật quanh
mép và robot ngã.

```
ZMP = x_CoM − (z_CoM / g) · ẍ_CoM          (LIPM: mô hình con lắc ngược tuyến tính)
```

## Chạy

```bash
python3 docs/learn/code/l06_zmp_check.py
```

```
ZMP measured (contacts) x =   +9.0 mm
CoM projected           x =   +8.7 mm   <- standing still: must be equal
heel -109 mm, toe +171 mm, CoM height z = 0.958 m
largest forward acceleration before tipping over the heel: 1.20 m/s^2
```

ZMP đo thật = **tâm áp lực** của các điểm chạm đất: `Σ(lực_z · vị_trí) / Σ lực_z`. Đứng yên thì ẍ = 0 nên ZMP
nằm ngay dưới trọng tâm. Đó là phép kiểm tra.

## Thấy gì, vì sao

| Trường hợp | Tính | Kết quả |
| --- | --- | --- |
| 1. Đứng yên | ẍ = 0 → ZMP = x_CoM | vững |
| 2. Đẩy cần đột ngột, ẍ = +2 m/s² | 0,03 − (0,95/9,81) × 2 = −0,16 m, sau gót (−0,11) | **ngã ngửa** dù muốn đi tới |
| 3. Nghiêng người 15 cm rồi tăng tốc | 0,15 − 0,097 × 2 = −0,04 m | vững |

- **Tăng tốc tới làm ZMP lùi ra sau.** Vì thế người luôn ngả tới trước khi chạy, và trọng tâm phải dịch chuyển
  *trước* khi ZMP cần dịch.
- **Gia tốc tối đa của YuHou** khi đứng `home`: `(x − gót) · g / z = 1,20 m/s²`. Lệnh joystick giật mạnh hơn mức này
  là ngã. **Node teleop phải giới hạn gia tốc, không chỉ vận tốc.**

## Bài học từ một lỗi thật

Lần chạy đầu sau 3 s: ZMP +11,7 mm, CoM +9,4 mm, lệch 2,3 mm. Không phải lỗi: robot còn lắc rất chậm sau khi thả,
trọng tâm vẫn có gia tốc, và độ lệch chính là số hạng `(z/g)·ẍ`. Sau 10 s lệch còn 0,3 mm. **Đo "đứng yên" thì phải
chắc là nó đã đứng yên.**

## Khi bấm joystick: 3 lớp giữ thăng bằng

```
joystick ─▶ giới hạn gia tốc ─▶ vx thay đổi mượt
  1. Lập kế hoạch: footstep → ZMP mong muốn đi từ chân này sang chân kia
     preview control tính trọng tâm "nhìn trước" ~1,5 s, dịch trước khi ZMP cần dịch
  2. Phản hồi, đo ZMP thật bằng cảm biến chạm chân + IMU:
     lệch nhỏ → cổ chân ấn mũi/gót (ankle strategy)
     lệch vừa → xoay hông bù (hip strategy)
     lệch lớn → bước thêm một bước (capture point)
  3. PD từng khớp → motor (bài 07)
```

## Tự thử

- Trong script, đổi `home` thành tư thế đứng thẳng (`mujoco.mj_resetData(m, d)`). Gia tốc tối đa tăng hay giảm, vì sao?
- Nếu robot đứng trên một chân, vùng ZMP được phép thay đổi thế nào?
