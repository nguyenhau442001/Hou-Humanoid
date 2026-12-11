# Bài 02 — Motor nào kéo khớp nào: khớp thường và tendon

![Cổ chân song song: 2 motor, 1 tendon, 2 chuyển động](img/l02_parallel_ankle.svg)

## Chạy

```bash
python3 docs/learn/code/l02_motors_tendons.py
```

```
Khop khong motor va khong bi rang buoc (equality):
                                                  <- trống: khớp nào cũng có motor hoặc bị ràng buộc
Motor chan + than (kieu truyen, kp, kv, mo-men toi da N.m):
  l_hip_roll_joint       joint  kp=  1600 kv= 40.0 max=  216
  l_ankle_a              tendon kp=   400 kv= 10.0 max=   60
```

## Thấy gì, vì sao

- **Hông, gối:** motor gắn thẳng vào khớp (`joint`).
- **Cổ chân, cổ tay:** 2 motor kéo qua **tendon**: `a = pitch + roll`, `b = pitch − roll`. Không gian motor khác
  không gian khớp. Khi train RL phải chọn policy xuất lệnh ở không gian nào (Unitree xuất góc khớp, firmware đổi
  sang góc motor).
- **Ngón tay:** khớp giữa và khớp đầu ngón bị **equality** ràng buộc theo khớp gốc, như một thanh truyền.

## Bài học từ một lỗi thật

Bản đầu của script báo "cổ chân phải không có motor". Model không sai, script sai: nó đọc `actuator_trnid` như ID
khớp, trong khi với tendon đó là ID tendon. **Khi kết quả lạ, nghi ngờ công cụ đo trước khi nghi ngờ robot.**

## Tự thử

- `<position>` chỉ giới hạn mô-men cực đại (`forcerange`), không giảm mô-men khi quay nhanh. Motor thật thì có.
  Thiếu điều này, policy học được động tác gì mà robot thật không làm được?
