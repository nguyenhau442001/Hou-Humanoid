# Bài 01 — Đọc một model MuJoCo

![qpos và qvel của YuHou-01](img/l01_qpos.svg)

## Chạy

```bash
python3 docs/learn/code/l01_read_model.py
```

```
nq=64  nv=63  nu=39  bodies=59  sensors=6  keyframes=1
total mass = 54.69 kg   timestep = 2.0 ms
  l_hip_yaw_joint            range [ -0.79,   0.79] rad
  ...
```

## Thấy gì, vì sao

| Số | Nghĩa | Vì sao RL quan tâm |
| --- | --- | --- |
| `nq = 64` | 7 số cho pelvis (vị trí + quaternion) + 57 góc khớp | trạng thái mà policy quan sát |
| `nv = 63` | quaternion có 4 số nhưng xoay chỉ có 3 bậc | vận tốc cũng là dữ liệu quan sát |
| `nu = 39` | số motor điều khiển được | kích thước output của mạng neural |
| `sensors` | những gì robot thật đo được | policy chỉ được dùng những thứ này |
| `keyframes` | tư thế đặt sẵn (`home`) | RL reset về đây sau mỗi lần ngã |

Bài học: **model nhìn đẹp trong viewer chưa có nghĩa là train RL được.** Bản đầu tiên của YuHou-01 có `sensors=0`,
`keyframes=0`; bài 03 kể chuyện vá hai lỗ hổng đó.

## Tự thử

- Chạy với model locomotion: `python3 docs/learn/code/l01_read_model.py software/ai/sim/mujoco/yuhou01c2_loco.xml`.
  Vì sao `nq` còn 34 và `nu` còn 27?
- Khớp nào có range không đối xứng quanh 0 (ví dụ gối `[0; 2,62]`)? Vì sao gối không gập ngược được?
