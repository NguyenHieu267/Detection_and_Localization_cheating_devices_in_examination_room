# Định vị bàn thi bằng Bayes fingerprint

Phần này do **Võ Minh Quân** thực hiện. Mục đích: từ dữ liệu RSSI thô mà gateway ghi ở chế độ thu (`COLLECTION_MODE=true`), tìm điện thoại đang nằm ở **bàn nào** trong phòng thi, và đo sai số.

WCL + EMA trong gateway chỉ dùng để xem vị trí sơ bộ realtime. Trong phòng thi thật, WCL sai 2,8–3,2 m, nên định vị tới từng bàn dùng Bayes fingerprint.

## 1. Công thức (chỉ dùng một công thức, một tham số σ)

Với vector RSSI đang đo `r = (r1, r2, r3, r4)` của 4 ESP32 và vân tay `F_c` của bàn `c`:

```
D²_c = Σ_i (r_i − F_c,i)²                                  khoảng cách tới vân tay bàn c
w_c  = exp(−D²_c / 2σ²) / Σ_k exp(−D²_k / 2σ²)             xác suất (trọng số) của bàn c
x̂ = Σ_c w_c · x_c ,   ŷ = Σ_c w_c · y_c                    vị trí ước lượng
```

Bàn kết quả là bàn gần `(x̂, ŷ)` nhất. Sai số là khoảng cách tới tâm bàn thật. Tọa độ bàn thật **chỉ dùng để chấm sai số**, không dùng để tính.

σ = 1,5 dB, cố định cho mọi phòng.

## 2. Nguồn gốc công thức

| Phần công thức | Lấy từ | Vị trí trong bài |
|---|---|---|
| Bản đồ vân tay đo trước, khoảng cách Euclid `D` trong không gian tín hiệu, trung bình cửa sổ trượt, "error distance" | RADAR — P. Bahl, V. N. Padmanabhan, *RADAR: An In-Building RF-based User Location and Tracking System*, IEEE INFOCOM 2000, pp. 775–784 | Mục 4 (tr. 4); trung bình k láng giềng: mục 4.1.2 (tr. 5) |
| Luật Bayes, prior đều, nhân Gauss `exp(−D²/2σ²)`, vị trí = kỳ vọng `Σ w_c x_c` | T. Roos, P. Myllymäki, H. Tirri, P. Misikangas, J. Sievänen, *A Probabilistic Approach to WLAN User Location Estimation*, Int. J. Wireless Information Networks 9(3):155–164, 2002 | Mục 2 (Bayes, prior đều, phương trình (2)); mục 4 (nhân Gauss, phương trình (4)) |
| Mô hình Gauss cho RSSI, chuẩn hóa trọng số, "center of mass" | M. Youssef, A. Agrawala, *The Horus WLAN Location Determination System*, MobiSys 2005, pp. 205–218 | Mục 3.2–3.4.1 (Bayes, Gauss); mục 3.5.1 (center of mass, phương trình (6)); mục 5.3 (prior đều) |

Link:
- RADAR: https://www.microsoft.com/en-us/research/publication/radar-an-in-building-rf-based-user-location-and-tracking-system/
- Roos et al.: https://doi.org/10.1023/A:1016003126882
- Horus: https://doi.org/10.1145/1067170.1067193

Những gì đồ án thay đổi so với các bài trên:
1. Dùng **một σ chung** cho cả 4 node (bài gốc dùng phân bố riêng từng node), vì mỗi bàn chỉ có 30 s dữ liệu.
2. Gom gói tin bằng **median mỗi giây**, rồi mới lấy trung bình cửa sổ 10 s.
3. Bản đồ dựng theo **từng bàn thi**, không theo lưới đều.
4. Ngoài sai số mét, báo thêm **tỉ lệ đúng bàn**.

## 3. Gom dữ liệu (RSSI thô đang rời rạc)

1. **Frame → median mỗi giây.** Mỗi node nhận 5–26 frame/giây; lấy median của từng node trong từng giây.
2. **10 giây → vector r.** Trượt cửa sổ 10 giây, lấy trung bình từng node. Cửa sổ có node im lặng thì bỏ.
3. **Vân tay F_c** = trung bình các cửa sổ ở **nửa đầu lượt đo đầu tiên** của bàn c.
4. **Test:**
   - `same`: nửa sau của lượt đầu tiên.
   - `later`: các lượt đo lại sau (ví dụ `Z1_run02`).

   Dữ liệu test không bao giờ nằm trong bản đồ.

Chỉ dùng các lượt **Completed** trong `*_runs.csv`. Lượt Partial và lượt bị ghi chú lỗi (401: `Z18_run01`) bị loại trong `rooms.json`.

## 4. Vì sao σ = 1,5 dB và vì sao dùng median

- **σ:**
  - Độ lệch của cửa sổ test so với vân tay của chính bàn đó: RMS 1,33 dB.
  - Chênh lệch vân tay giữa hai bàn cạnh nhau: RMS 8,1 dB.
  - σ phải gần mức thứ nhất (để không loại nhầm bàn đúng) và nhỏ hơn nhiều mức thứ hai (để phân biệt được bàn cạnh nhau).
  - σ = 1,5 dB được chọn trên dữ liệu đầu tiên, **trước khi đo phòng 401/302**, và không chỉnh theo từng phòng.
- **Quét σ** (`--sweep`): 0,5–1,5 dB cho kết quả gần như nhau; từ 2 dB trở lên kém dần.
- **Median:** median và mean mỗi giây chỉ lệch > 1 dB trong 2–3 % trường hợp, cho kết quả như nhau. Median được giữ để chống gói nhiễu khi phòng đông.
- **Các biến thể đã thử** không tốt hơn rõ rệt: cửa sổ 5/7 s, median 10 s, lọc Hampel, RSSI tương đối.

## 5. Chạy

```powershell
& .\.venv\Scripts\python.exe -m pip install -r .\localization\requirements.txt
& .\.venv\Scripts\python.exe localization\bayes_fingerprint.py --room 401c4_02 --sweep 0.5 1 1.5 2 3 --out bayes_401.csv
& .\.venv\Scripts\python.exe localization\bayes_fingerprint.py --room 302c4_02 --out bayes_302.csv
```

- `--room` là khóa trong `rooms.json`. File này chứa đường dẫn CSV, kích thước phòng và tọa độ cột/hàng bàn (m, gốc ESP01).
- Bàn được đánh số theo cột, kiểu rắn: Z1 cạnh ESP01, đi lên cột 1, đi xuống cột 2, … Thứ tự này của buổi 28/11 được suy ra từ RSSI, cần xác nhận lại với sơ đồ lúc đo. Thứ tự không ảnh hưởng kết quả Bayes, vì bản đồ và test dùng cùng một cách đánh số.
- `--out` ghi một dòng cho mỗi cửa sổ test: vector r, (x̂, ŷ), bàn ước lượng, sai số Bayes và sai số WCL trên **cùng** cửa sổ.

Thêm phòng mới: đo bằng gateway (mỗi bàn 30 s, nhãn Z1…Z25), đo tọa độ bàn, rồi thêm một mục vào `rooms.json`.

## 6. Kết quả (dữ liệu 28/11/2026)

| Phòng | Test | Số cửa sổ | Sai số TB Bayes | Đúng bàn | WCL cùng cửa sổ |
|---|---|---|---|---|---|
| 401-C4 | same | 159 | 0,35 m | 93 % | 3,22 m |
| 401-C4 | Z1 đo lại sau 35 phút | – | 0,00 m | 100 % | – |
| 302-C4 | same | 162 | 0,05 m | 98 % | 2,83 m |
| 302-C4 | Z1 đo lại sau 24 phút | – | 1,20 m | 0 % (sang bàn kế bên) | – |

Giới hạn:
- Test `same` là trường hợp tốt nhất.
- Tín hiệu trôi theo thời gian: ở 302, Z1 sau 24 phút có ESP01 và ESP03 giảm khoảng 6 dB, gần bằng chênh lệch giữa hai bàn cạnh nhau. Nên dựng lại bản đồ ngay trước giờ thi.

## 7. Kiểm chứng bằng Excel

Toàn bộ phép tính cho 401 và 302 cũng được viết bằng công thức Excel trong `docs/bayes/`: MEDIAN → AVERAGE 10 s → AVERAGEIFS (vân tay) → SUMXMY2 (D²) → trọng số → vị trí → sai số. Kết quả trùng với Python.
- `Ket_qua_Bayes_401_302_28-11.xlsx`: kết quả từng cửa sổ.
- `Phan_bien_cong_thuc_Z1_401_302.xlsx`: tính tay từng bước cho Z1 của cả hai phòng.
