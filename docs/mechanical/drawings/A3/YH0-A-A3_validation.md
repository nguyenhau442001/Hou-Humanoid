# YH0-A-A3 · kiểm tra bản vẽ tự động

Sinh bởi `hardware/mechanical/drawings_parts.py A3`. Lỗi: **0**.

| Kiểm tra | Kết quả | Chi tiết |
| --- | --- | --- |
| tờ 1 [front] 28.2 = giá trị trên CAD | đạt | 28.200 |
| tờ 1 [front] 90.1 = giá trị trên CAD | đạt | 90.100 |
| tờ 1 [left] 29 = giá trị trên CAD | đạt | 29.000 |
| tờ 1 [front] 12 = giá trị trên CAD | đạt | 12.000 |
| tờ 1 [front] 78.1 = giá trị trên CAD | đạt | 78.100 |
| tờ 1 [top] 20.9 = giá trị trên CAD | đạt | 20.900 |
| tờ 1 [top] 8.3 = giá trị trên CAD | đạt | 8.300 |
| tờ 1 [left] 8.3 = giá trị trên CAD | đạt | 8.300 |
| tờ 1 [left] 27.8 = giá trị trên CAD | đạt | 27.800 |
| tờ 1 [left] 3.2 = giá trị trên CAD | đạt | 3.200 |
| tờ 1 [front] 14 = giá trị trên CAD | đạt | 14.000 |
| tờ 1 [front] 5 = giá trị trên CAD | đạt | 5.000 |
| tờ 1 [left] 17.1 = giá trị trên CAD | đạt | 17.100 |
| kích thước bao = hộp bao chính xác của khối đặc | đạt | CAD [29.  28.2 90.1], ghi [28.2, 29.0, 90.1] |
| mỗi đặc tính trong bảng là một lỗ có thật trên khối đặc | đạt | 8 đặc tính |
| mã đặc tính không trùng | đạt | A1, B1, C1, C2, D1, D2, E1, F1 |
| bảng = mọi lỗ của chi tiết trong CAD | đạt | 8 |
| thẳng hàng đứng/bằng (cùng X giấy cho cùng điểm) | đạt | 0.0e+00 |
| thẳng hàng đứng/cạnh (cùng Y giấy cho cùng điểm) | đạt | 0.0e+00 |
| góc thứ nhất: hình bằng nằm dưới, hình cạnh nằm phải hình đứng, không chạm nhau | đạt | bằng y1 168 < đứng y0 210; cạnh x0 135 > đứng x1 74 |
| tờ 1 hình front: trong khung, không chạm khung tên | đạt | [60, 210, 74, 255] |
| tờ 1 hình top: trong khung, không chạm khung tên | đạt | [60, 153, 74, 168] |
| tờ 1 hình left: trong khung, không chạm khung tên | đạt | [135, 210, 149, 255] |
| tờ 1 hình iso: trong khung, không chạm khung tên | đạt | [348, 70, 364, 107] |
| tỉ lệ tờ 1 hình front là tỉ lệ ISO 5455 | đạt | 1:2 |
| tỉ lệ tờ 1 hình top là tỉ lệ ISO 5455 | đạt | 1:2 |
| tỉ lệ tờ 1 hình left là tỉ lệ ISO 5455 | đạt | 1:2 |
| tờ 1: chữ nằm trong khung | đạt | ok |
| tờ 1: chữ không chồng nhau | đạt | ok |
| tờ 2 hình A: trong khung, không chạm khung tên | đạt | [59, 214, 69, 231] |
| tờ 2 hình B: trong khung, không chạm khung tên | đạt | [119, 214, 134, 259] |
| tỉ lệ tờ 2 hình A là tỉ lệ ISO 5455 | đạt | 1:2 |
| tỉ lệ tờ 2 hình B là tỉ lệ ISO 5455 | đạt | 1:2 |
| tờ 2: chữ nằm trong khung | đạt | ok |
| tờ 2: chữ không chồng nhau | đạt | ok |
| khung tên đủ trường | đạt | đủ |
| đánh số tờ liên tục | đạt |  |
