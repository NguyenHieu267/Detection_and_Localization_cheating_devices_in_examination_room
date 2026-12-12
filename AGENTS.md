# CLAUDE_KE_HOACH.md

Đề tài HK261-DAGD1-471: phát hiện và định vị điện thoại trong phòng thi bằng 4 ESP32 đo RSSI. Quy định viết báo cáo nằm trong `AGENTS.md`.

## Nguyên tắc

1. Đọc repo trước khi sửa. Không bịa tên file, hàm, cột CSV. Không thấy thì hỏi.
2. Hỏi trước khi refactor lớn: đổi cấu trúc thư mục, schema MQTT/CSV, API gateway, xóa module.
3. Không sửa file trong `database/`. Dữ liệu đã làm sạch ghi ra file mới.
4. Không có buổi đo mới. Chỉ dùng `401c4.csv` (18/11), `401c4_02.csv` (28/11, bỏ `Z18_run01`), `302c4_02.csv` (28/11), mỗi file đi kèm `*_runs.csv`, chỉ lấy lượt `Completed`.
5. Bayes fingerprint (`localization/bayes_fingerprint.py`) là phương pháp chính. WCL + EMA (`gateway/localization.py`, `gateway/position_filter.py`) là ko dùng nữa xóa code chỗ này. MLP (nhánh `feature/MLP_model`) chỉ để so sánh.
6. Kết quả "cùng lượt đo" (93–98 %) là cận trên do rò rỉ dữ liệu, không phải độ chính xác thật. Con số chính là test khác ngày ở 401: top‑1 khoảng 30 %, top‑3 khoảng 50 %, top‑3 chứa bàn đúng hoặc bàn kề 88–96 %. Mọi bảng phải ghi rõ cách chia train/test (Hãy test lại cho tui chỗ này)
7. Hệ thống xuất top‑3 bàn kèm %. Phần % hiển thị dùng σ = 6 dB (code dùng bao nhiêu thì dùng giống code).
8. Có thể thử thêm thuật toán (ensemble, PSO, Kalman, FTM): nếu vượt trội hơn thì nói tui

## Ground truth (giữ nguyên)

Lưới 15 × 15 ô, ô 0,6 m, gốc góc trên trái, đánh số ô từ 1. Bục giảng ở dưới. ESP01 dưới phải, ESP02 dưới trái, ESP03 trên phải, ESP04 trên trái. Z1 ở góc dưới phải, đánh số rắn theo cột: Z1→Z5 đi lên, Z6→Z10 đi xuống, ..., Z25 ở góc trên trái. Tọa độ bàn là tâm các ô nó chiếm. (tham khảo file ảnh Ground truth)

```python
GROUNDTRUTH = {
    "302": dict(cols=[(2, 3), (4, 5), (7, 8), (11, 12), (13, 14)],
                rows=[(3, 3), (5, 5), (7, 7), (9, 9), (11, 12)], override={}),
    "401_1": dict(cols=[(2, 3), (4, 5), (8, 9), (11, 12), (13, 14)],
                  rows=[(2, 3), (5, 5), (7, 7), (9, 10), (11, 12)],
                  override={"Z9": (9, 9), "Z2": (9, 9)}),
    "401_2": dict(cols=[(2, 3), (4, 5), (8, 9), (11, 12), (13, 14)],
                  rows=[(2, 3), (5, 5), (7, 7), (9, 10), (11, 12)], override={}),
}
CELL = 0.6

```
Xong từ dữ liệu trên thì hãy đổi ra x,y theo m (ví dụ 1 ô là 0.6 x 0.6 m) có 15x15 ô và mỗi ô là ngang 2 ô và dài 1 ô. Thì cứ tính là 1 ô sẽ nằm trong khoảng x,y của 2 ô gạch đó. Có những ô nằm tận 4 ô thì lấy 4 ô luôn.

`localization/rooms.json` và `room_snapshot()` trong `gateway/collection.py` đang dùng hệ tọa độ khác (gốc ESP01, ESP01 ghi ở góc trên trái). Đưa về hệ ở trên.

## Việc cần làm (theo thứ tự)

1. **Pipeline dữ liệu.** Một lệnh đọc các bộ CSV, ghép ground truth, tự loại lượt xấu (không Completed, `Z18_run01`, Partial) và in lý do, rồi xuất một file sạch: `dataset, run, zone, t, ESP01..ESP04, x_m, y_m`.
Sau khi có dữ liệu gốc rôi thì tạo Thêm bước tạo cửa sổ 10 s không chồng lấn (median mỗi giây, rồi trung bình cửa sổ).
2. **Script đánh giá cho chương 4.** So sánh WCL, Bayes, MLP phân loại (softmax 25 bàn). Hai cách chia: cùng lượt (ghi là cận trên) và khác ngày (401_1 ↔ 401_2). Chỉ số: top‑1, top‑3, đúng hoặc kề, sai số TB / trung vị / P90 (m), kèm mức đoán ngẫu nhiên. Xuất bảng CSV/LaTeX, ma trận nhầm lẫn, CDF sai số. Cố định seed.
3. **Thay WCL/EMA trong gateway bằng Bayes.** Engine mới cùng giao diện với `WCLLocalizationEngine`, chọn bằng `.env`, giữ WCL. Xuất top‑3 kèm %. Bỏ EMA tọa độ, thay bằng làm mượt xác suất theo thời gian (có thể tắt). Chỉ dùng các node có dữ liệu; dưới số node tối thiểu thì không định vị. MLP phân loại chạy song song (tùy chọn).
4. **Giao diện bản đồ phòng** (`gateway/static/index.html`). 25 bàn đúng ground truth, 4 ESP32 ở góc, bục giảng. Tô màu bàn theo xác suất, ghi top‑3 kèm %. ESP32 rớt hiện đỏ, tự phát hiện khi node im quá N giây. Có nút loại thủ công một node rớt (xóa Z_run đó khỏi bản ghi).

5. Chỗ nào ko hiểu thì hỏi lại không được tự ý làm
