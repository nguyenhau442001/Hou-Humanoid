# Bài 07 — Bộ điều khiển PD: tầng thấp nhất trong mỗi motor

![PD: lò xo và giảm chấn](img/l07_pd.svg)

```
τ = kp · (q* − q)  −  kd · q̇
       └─ P: lò xo ─┘   └ D: giảm chấn ┘
```

- **P (tỉ lệ):** như lò xo kéo khớp về góc mong muốn q*. Lệch càng nhiều kéo càng mạnh. Gối YuHou kp = 1600: lệch
  0,01 rad là 16 N·m.
- **D (vi phân):** như giảm chấn, khớp quay càng nhanh hãm càng mạnh. Chống vọt lố và rung.
- **MuJoCo:** mỗi dòng `<position kp="1600" kv="40">` của YuHou chính là một bộ PD (MuJoCo gọi kd là `kv`).

## Chạy

```bash
python3 docs/learn/code/l07_pd_step.py
```

```
step 0.3 rad, load 20.0 N m, J 0.3 kg m^2
case                       kp    kd  rise 90%  overshoot  final error  = load/kp
YuHou knee (stiff)       1600  40.0     58 ms         0%      0.0125     0.0125
same kp, little kd       1600   3.0     29 ms        66%      0.0125     0.0125
soft (RL-like)            100   5.0     never         0%      0.2000     0.2000
```

## Thấy gì, vì sao

- **Thiếu kd:** lên nhanh gấp đôi nhưng vọt lố 66 %: đó là rung lắc.
- **Sai số cuối = tải / kp.** Khi khớp đứng yên, lò xo phải tự gánh tải trọng lực: `kp · sai_số = tải`. kp = 1600
  chỉ lệch 0,0125 rad; kp = 100 lệch 0,2 rad và **không bao giờ tới đích**.
- **Đánh đổi:** kp cao bám chính xác nhưng cứng như tượng, va chạm mạnh. Vì thế ở bài 03 YuHou chịu được cú đẩy
  200 N: nó cứng, chứ chưa biết giữ thăng bằng. kp thấp thì mềm, an toàn, nhưng phải có người bù tải: tính trước mô-men
  (*feedforward*) hoặc để policy RL tự học bù. Khi train RL người ta thường dùng kp thấp.
- **Vì sao robot chân dùng PD chứ không PID:** chân chạm đất làm khớp bị chặn, thành phần I cộng dồn sai số (*windup*)
  rồi giật mạnh khi chân nhấc lên. Trọng lực được bù bằng feedforward thay vì I.

## Tự thử

- Tìm kd nhỏ nhất cho gối (kp = 1600) mà vẫn không vọt lố. So với `2·√(kp·J)` (giảm chấn tới hạn).
- Cho kp = 100 và thêm feedforward `tau += LOAD` vào luật điều khiển. Sai số cuối còn bao nhiêu?
