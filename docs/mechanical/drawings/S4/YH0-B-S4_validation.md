# YH0-B-S4 · kiểm tra bản vẽ tự động

Sinh bởi `hardware/mechanical/drawings_parts.py S4`. Lỗi: **0**.

| Kiểm tra | Kết quả | Chi tiết |
| --- | --- | --- |
| tờ 1 [front] 64 = giá trị trên CAD | đạt | 64.000 |
| tờ 1 [front] 29.5 = giá trị trên CAD | đạt | 29.500 |
| tờ 1 [left] 12 = giá trị trên CAD | đạt | 12.000 |
| tờ 1 [top] 40 = giá trị trên CAD | đạt | 40.000 |
| tờ 1 [top] 12 = giá trị trên CAD | đạt | 12.000 |
| tờ 1 [top] 6 = giá trị trên CAD | đạt | 6.000 |
| tờ 1 [front] 46 = giá trị trên CAD | đạt | 46.000 |
| tờ 1 [front] 9 = giá trị trên CAD | đạt | 9.000 |
| tờ 1 [front] 16.75 = giá trị trên CAD | đạt | 16.750 |
| kích thước bao = hộp bao chính xác của khối đặc | đạt | CAD [12.  64.  29.5], ghi [12.0, 29.5, 64.0] |
| mỗi đặc tính trong bảng là một lỗ có thật trên khối đặc | đạt | 4 đặc tính |
| mã đặc tính không trùng | đạt | A1, A2, B1, B2 |
| bảng = mọi lỗ của chi tiết trong CAD | đạt | 4 |
| thẳng hàng đứng/bằng (cùng X giấy cho cùng điểm) | đạt | 0.0e+00 |
| thẳng hàng đứng/cạnh (cùng Y giấy cho cùng điểm) | đạt | 0.0e+00 |
| góc thứ nhất: hình bằng nằm dưới, hình cạnh nằm phải hình đứng, không chạm nhau | đạt | bằng y1 184 < đứng y0 226; cạnh x0 176 > đứng x1 124 |
| tờ 1 hình front: trong khung, không chạm khung tên | đạt | [60, 226, 124, 255] |
| tờ 1 hình top: trong khung, không chạm khung tên | đạt | [60, 172, 124, 184] |
| tờ 1 hình left: trong khung, không chạm khung tên | đạt | [176, 226, 188, 255] |
| tờ 1 hình iso: trong khung, không chạm khung tên | đạt | [328, 66, 382, 121] |
| tỉ lệ tờ 1 hình front là tỉ lệ ISO 5455 | đạt | 1:1 |
| tỉ lệ tờ 1 hình top là tỉ lệ ISO 5455 | đạt | 1:1 |
| tỉ lệ tờ 1 hình left là tỉ lệ ISO 5455 | đạt | 1:1 |
| tờ 1: chữ nằm trong khung | đạt | ok |
| tờ 1: chữ không chồng nhau | đạt | ok |
| tờ 2 hình A: trong khung, không chạm khung tên | đạt | [55, 230, 119, 259] |
| tờ 2 hình B: trong khung, không chạm khung tên | đạt | [169, 230, 181, 259] |
| tỉ lệ tờ 2 hình A là tỉ lệ ISO 5455 | đạt | 1:1 |
| tỉ lệ tờ 2 hình B là tỉ lệ ISO 5455 | đạt | 1:1 |
| tờ 2: chữ nằm trong khung | đạt | ok |
| tờ 2: chữ không chồng nhau | đạt | ok |
| khung tên đủ trường | đạt | đủ |
| đánh số tờ liên tục | đạt |  |
