# Bài 03 — Kiểm tra cảm biến bằng vật lý, và tư thế `home`

![Tấm đệm touch: sai và đúng](img/l03_touch_pad.svg)

## Chạy

```bash
python3 docs/learn/code/l03_sensors_home.py
```

```
imu_acc       [ 0.12 -0.    9.81]  <- at rest: only gravity, 9.81 on z
feet total    536.5 N   m*g = 536.5 N   <- must be equal
l foot tilt   0.02 deg
r foot tilt   0.02 deg
pelvis height 0.893 m
```

## Thấy gì, vì sao

- **Đứng yên, gia tốc kế chỉ đo trọng lực** (9,81 trên trục z). Nếu ra số khác: IMU đặt sai trục hoặc robot đang
  trượt.
- **Tổng lực 2 chân = m·g = 54,69 × 9,81 = 536,5 N.** Đây là phép kiểm tra mạnh nhất: định luật Newton không thể
  sai, nên nếu số không khớp thì cảm biến hoặc model sai.
- **`home`: hông −0,25, gối +0,50, cổ chân −0,25 rad.** Ba khớp pitch cùng quay quanh trục y nên góc cộng dồn;
  tổng bằng 0 thì đế chân song song mặt đất. Gối hơi khuỵu vì gối thẳng nằm ở giới hạn và gần điểm kỳ dị: không
  hạ người được thì không bước được.
- Policy RL chỉ được thấy cảm biến thật (IMU, encoder, chạm chân). `imu_linvel` chỉ dành cho critic khi train
  (*asymmetric actor-critic*): IMU thật không đo trực tiếp vận tốc.

## Bài học từ một lỗi thật

Lần đầu tấm đệm touch có kích thước đúng bằng hộp bàn chân. Ở tư thế thẳng, tổng lực đúng 536,5 N; ở tư thế
`home`, bàn chân lệch 0,02° và **chỉ đọc được 268 N, đúng một nửa**: hai góc chạm đất rơi ra ngoài mép site. Sửa:
tấm đệm rộng hơn bàn chân 10 mm. **Kiểm tra bằng vật lý ở nhiều tư thế, không chỉ một.**

## Tự thử

- Đẩy robot sang trái 0,1 s rồi in lực từng chân mỗi 0,1 s. Chân nào gánh nhiều hơn, và vì sao?
