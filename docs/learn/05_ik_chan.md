# Bài 05 — IK chân: từ vị trí bàn chân ra góc khớp

![Tam giác hông, gối, cổ chân](img/l05_ik_triangle.svg)

```
Động học thuận (FK):  góc khớp  ──▶  vị trí bàn chân    dễ: cộng các đoạn lại
Động học ngược (IK):  vị trí bàn chân  ──▶  góc khớp    khó hơn: giải ngược bằng tam giác
```

## Chạy

```bash
python3 docs/learn/code/l05_leg_ik.py              # bàn chân thẳng dưới hông 0,822 m
python3 docs/learn/code/l05_leg_ik.py 0.10 0.80    # bàn chân ra trước 10 cm, thấp 0,80 m
```

```
1. d     = sqrt(0.0^2 + 0.822^2)                 = 0.8220 m
2. inner = acos((L1^2 + L2^2 - d^2)/(2 L1 L2)) = 2.6545 rad (152.1 deg)
   knee  = pi - inner                          = 0.4871 rad (27.9 deg)
3. phi   = atan2(x, z) = 0.0000   alpha = 0.2421 rad (13.9 deg)
   hip   = -(phi + alpha)                      = -0.2421 rad (-13.9 deg)
4. ankle = -(hip + knee)                       = -0.2450 rad (-14.0 deg)
FK check     : x = 0.0000  z = 0.8220   (wanted 0.0, 0.822)
MuJoCo check : x = 0.0000  z = 0.8220   foot tilt 0.00 deg
```

## Toán mẫu, từng bước (đùi L1 = 0,426 m, cẳng chân L2 = 0,421 m, chân tại x = 0, z = 0,822 m)

**1. Khoảng cách hông → cổ chân.** `d = √(x² + z²) = 0,822 m`. Có nghiệm khi `d ≤ L1 + L2 = 0,847 m`.

**2. Góc gối (định lý cos).** `d² = L1² + L2² − 2·L1·L2·cos(góc trong)`, chuyển vế:

```
cos(góc trong) = (0,1815 + 0,1772 − 0,6757) / (2 × 0,426 × 0,421) = −0,3170 / 0,3587 = −0,8837
góc trong      = acos(−0,8837) = 2,6545 rad (152,1°)
knee           = π − 2,6545   = 0,4871 rad (27,9°)     ← robot đo độ gập so với chân thẳng (180°)
```

**3. Góc hông = hướng tới cổ chân + độ nghiêng của đùi trong tam giác.**

```
φ = atan2(x, z) = atan2(0; 0,822) = 0
cos α = (L1² + d² − L2²) / (2·L1·d) = 0,6799 / 0,7003 = 0,9708   →   α = 0,2421 rad (13,9°)
hip = −(φ + α) = −0,2421 rad      ← YuHou: hông gập ra trước là góc âm
```

**4. Cổ chân giữ đế phẳng.** `ankle = −(hip + knee) = −(−0,2421 + 0,4871) = −0,2450 rad`

**Kiểm tra ngược bằng FK (luôn làm):**

```
x = L1·sin(0,2421) + L2·sin(0,2421 − 0,4871) = 0,1022 − 0,1022 = 0,000 m   ✔
z = L1·cos(0,2421) + L2·cos(−0,2450)          = 0,4136 + 0,4084 = 0,822 m   ✔
```

MuJoCo đặt 3 góc này lên YuHou-01 thật: cổ chân cách hông đúng 0,822 m, bàn chân nghiêng 0,00°.

## Để ý

- Hông (−0,242) và cổ chân (−0,245) lệch nhau vì đùi dài hơn cẳng chân 5 mm. Nếu L1 = L2, tam giác cân, hai góc
  bằng nhau.
- `d > 0,847 m` thì **không có nghiệm**: IK thật phải báo lỗi hoặc kẹp lại, không được trả về NaN.
- Chân thật có 6 khớp: bài này là 3 khớp pitch (tới, lùi). Hip roll và ankle roll lo phần nghiêng trái/phải,
  hip yaw lo phần xoay hướng.

## Tự thử

- Tính tay với x = 0,10, z = 0,80 rồi so với `l05_leg_ik.py 0.10 0.80`. Lần này φ ≠ 0: đó là lý do bước 3 cần φ.
- Chạy `l05_leg_ik.py 0 0.9`. Đọc lỗi và giải thích bằng tam giác.
