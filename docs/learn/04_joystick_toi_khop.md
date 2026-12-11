# Bài 04 — Từ joystick tới từng khớp

![Xe 2 bánh: 1 công thức. Humanoid: một chuỗi tầng](img/l04_joystick_chain.svg)

## Vì sao xe 2 bánh dễ mà humanoid khó

- **Xe luôn có đủ điểm chạm đất và tự đứng vững được**: vận tốc mong muốn đổi thẳng ra tốc độ bánh.
- **Humanoid luôn trong thế sắp ngã**: mỗi bước có lúc chỉ đứng một chân, và trọng tâm phải dời sang chân trụ
  *trước* khi nhấc chân kia. Joystick chỉ nói **ý định** ("đi tới 0,3 m/s"); các tầng phía dưới biến ý định đó
  thành **chuỗi tư thế theo thời gian**.

## Hai cách làm

| | Chuỗi cổ điển (tầng 1–4) | RL policy |
| --- | --- | --- |
| Cách hoạt động | planner → trọng tâm → quỹ đạo chân → IK | mạng neural học thẳng từ lệnh ra góc khớp |
| Ưu | hiểu và debug được từng tầng | bền, linh hoạt, là thứ ngành đang dùng |
| Nhược | cần mô hình chính xác, khó đi trên địa hình xấu | hộp đen nếu không hiểu chuỗi cổ điển |

Node teleop **không đổi** giữa hai cách: nó chỉ phát `/cmd_vel` (vx, vy, ωz) giống hệt xe 2 bánh.

## Lộ trình tự dựng chuỗi cổ điển (mỗi phần chạy được ngay trong MuJoCo)

| Phần | Làm gì | Thấy gì trong sim |
| --- | --- | --- |
| a | IK chân (bài 05) | kéo bàn chân, robot nhấc chân theo |
| b | dồn trọng tâm trái/phải | robot lắc hông, vẫn đứng 2 chân |
| c | dậm chân tại chỗ | lần đầu đứng một chân mà không ngã |
| d | bước tới, bước dài = vx · T | đẩy cần, robot đi |
