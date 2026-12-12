# Hướng dẫn chạy RF Localization

## 1. Kết nối hotspot và xem thông số

Bật hotspot **2.4 GHz**, dữ liệu di động và cho phép ít nhất **5 thiết bị** kết nối: laptop + 4 ESP32. Trên iPhone, bật **Tối đa hóa tương thích** (nếu có).

Kết nối laptop vào hotspot. Mở PowerShell:

```powershell
ipconfig
netsh wlan show interfaces
```

Ghi lại thông tin của Wi-Fi đang kết nối:

| Thông số | Lấy ở đâu | Dùng để điền |
|---|---|---|
| IPv4 laptop | `ipconfig` → Wireless LAN adapter Wi-Fi → IPv4 Address | MQTT host |
| SSID | `netsh wlan show interfaces` → SSID | Tên Wi-Fi |
| BSSID | `netsh wlan show interfaces` → BSSID | MAC mục tiêu của điện thoại phát hotspot |
| Channel | `netsh wlan show interfaces` → Channel | Kiểm tra kênh trên ESP32 |

Không lấy Physical address của laptop làm MAC mục tiêu. BSSID có thể đổi khi bật lại hotspot; luôn dùng giá trị vừa đọc.

**IPv4 Wi-Fi → MQTT host** (lệnh script chạy: `ipconfig`):

![Lấy IPv4 laptop tại Wireless LAN adapter Wi-Fi](assets/mqtt-host.png)

**BSSID → Target MAC** (lệnh script chạy: `netsh wlan show interfaces`):

![Lấy BSSID hotspot làm Target MAC](assets/target-mac.png)

Các hình chụp ở thời điểm khác nhau: ảnh BSSID là `EE:80:A9:13:17:4D`, còn ảnh cấu hình bên dưới dùng MAC cũ. Điền BSSID hiện tại giống nhau trên cả 4 ESP32 và gateway, không chép cố định từ ảnh.

## 2. Chuẩn bị laptop — chỉ làm lần đầu

Cài Python, Mosquitto và extension PlatformIO trong VSCode. Mở terminal tại thư mục gốc project:

```powershell
cd "C:\Users\Admin\Downloads\do an"
py -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Nếu đã có venv hoạt động và đã cài thư viện thì bỏ qua. Không cần activate khi chạy bằng đường dẫn Python như trong hướng dẫn.

Mở PowerShell **Run as administrator**, cho phép ESP32 kết nối broker; nếu đã tạo rule này thì bỏ qua:

```powershell
New-NetFirewallRule -DisplayName "RF MQTT 1883" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 1883 -RemoteAddress LocalSubnet -Profile Any
```

Nếu dịch vụ Mosquitto đang chạy, dừng nó trước khi chạy broker trong VSCode:

```powershell
Get-Service mosquitto
Stop-Service mosquitto
```

## 3. Build, nạp và cấu hình từng ESP32

1. Mở folder `firmware` trong VSCode có PlatformIO. Cắm một ESP32 qua USB.
2. Vào **PlatformIO → Project Tasks → esp32dev → General → Build**.
3. Chọn **Upload and Monitor**.
4. Khi chưa có cấu hình Wi-Fi, ESP32 phát mạng **RF-Setup-…** không mật khẩu. Kết nối laptop vào mạng đó, mở **http://192.168.4.1**.
5. Điền bảng dưới rồi bấm **Save and restart**. Kết nối laptop lại hotspot điện thoại.
6. Lặp lại cho đủ 4 con. Nếu ESP32 đã lưu Wi-Fi, mở IP hiện trong Serial ở dòng `[WIFI] STA IP=…` để chỉnh; giữ BOOT khoảng 3 giây để xóa cấu hình nếu cần làm lại.

| Trường trên web ESP32 | Giá trị |
|---|---|
| `node_id` | Mỗi con một ID: `ESP01`, `ESP02`, `ESP03`, `ESP04` |
| `wifi_ssid` | SSID hotspot điện thoại |
| `wifi_password` | Mật khẩu hotspot; để trống khi sửa sẽ giữ mật khẩu đã lưu |
| `mqtt_host` | IPv4 laptop, ví dụ `172.20.10.3` |
| `mqtt_port` | Giữ `1883` |
| `session_id` | Giống `SESSION_ID` trong `.env`, hiện `session-dev-002`, giống nhau trên cả 4 con |
| `target_mac` | BSSID hotspot, ví dụ `26:67:F7:59:85:A1` |
| `capture_mode` | Giữ `target_only` |
| `epoch_ms` | Giữ `1000` |
| `sniff_window_ms` | Giữ `700` |
| `mqtt_batch_max_samples` | Giữ `16` |
| `mqtt_batch_max_bytes` | Giữ `4096` |

Không chọn **Open Wi-Fi** nếu hotspot có mật khẩu. Không cần sửa code theo từng node; cấu hình được lưu trên ESP32. `DEVICE_TOKEN_SALT` trong firmware và gateway phải giống nhau; giữ mặc định nếu chưa thay đổi.

**Cấu hình cũ lưu trong NVS** — thay Wi-Fi, MQTT host và Target MAC theo mạng hiện tại:

<img src="assets/config-before.jpg" alt="Trang cấu hình ESP32 với thông tin đã lưu trong NVS" width="420">

**Sau khi điền và bấm Save and restart**, trang trả về `saved: true, restarting: true`:

<img src="assets/config-saved.jpg" alt="Cấu hình ESP32 và thông báo lưu thành công, khởi động lại" width="420">

**Sau khi ESP32 kết nối hotspot**, đọc IP của ESP tại dòng `[WIFI] STA IP=…` để mở lại web cấu hình. Đây là IP ESP32, không phải MQTT host:

![Serial sau khi ESP32 kết nối hotspot](assets/hotspot-connected.png)

Ảnh Serial có lỗi MQTT vì broker chưa sẵn sàng lúc chụp. Kết nối Wi-Fi thành công chưa có nghĩa MQTT đã kết nối; tiếp tục mục 4.

## 4. Cấu hình chung trong .env

Chỉ sửa `.env` ở thư mục gốc, rồi khởi động lại các chương trình liên quan.
Hai file .bat ưu tiên cấu hình .env hơn biến cũ trong terminal.

| Biến | Công dụng |
|---|---|
| COLLECTION_MODE | true = thu RSSI thô, false = định vị realtime bằng Bayes fingerprint |
| SESSION_ID | Session mặc định trên web, dùng cùng giá trị trên cả 4 ESP32 |
| MQTT_HOST / MQTT_PORT | IPv4 laptop và cổng broker MQTT |
| TARGET_DEVICE_MAC | MAC mục tiêu; BSSID khi định vị điện thoại hotspot |
| COLLECTION_CSV_PATH | File dữ liệu thô, hiện database/house_collect.csv |
| COLLECTION_DURATION_S | Thời gian một lượt đo, hiện 30 giây |
| COLLECTION_RECEIVE_WAIT_MS | Chờ gói đến trễ, hiện 3000 ms, không kéo dài thời gian đo |
| REALTIME_CSV_PATH | File kết quả định vị realtime, hiện database/localization.csv |
| ROOM_KEY | Phòng trong gateway/groundtruth.json (302, 401_1, 401_2): sơ đồ bàn và vân tay dùng khi định vị |
| BAYES_SIGMA_DB | σ của Bayes, hiện 8 dB |
| MIN_NODES | Số node tối thiểu có dữ liệu để định vị, hiện 3 |

DEVICE_TOKEN_SALT phải khớp firmware. Đổi IP/MAC/session trong .env cũng cần chỉnh
trên web từng ESP32; .env không tự đẩy cấu hình xuống node.
Đổi cổng web bằng GATEWAY_PORT.
Sơ đồ phòng cố định theo gateway/groundtruth.json; đổi phòng bằng ROOM_KEY rồi khởi động lại gateway.

## 5. Chạy hệ thống

Chạy mỗi lệnh ở một terminal tại thư mục dự án; hoặc nhấp đúp file .bat:

~~~powershell
.\scripts\run_mosquitto.bat
~~~

~~~powershell
.\scripts\run_gateway.bat
~~~

Mở http://127.0.0.1:8000, nhấn Ctrl+F5. Dừng broker/gateway cũ trước để tránh trùng cổng.
Không cần kích hoạt venv khi chạy .bat, cũng không cần nạp lại ESP32 khi chỉ sửa gateway.

scripts/launch.py đọc .env rồi gọi chương trình tương ứng.
scripts/mosquitto.conf là mẫu cấu hình broker; launcher thay ${MQTT_PORT} bằng cổng
trong .env rồi truyền config tạm cho Mosquitto. Không chạy trực tiếp file mẫu.
Android và iPhone đều chỉ cần một broker.

## 6. Luồng thu RSSI thô và lưu CSV

Đặt COLLECTION_MODE=true trong .env, rồi chạy Mosquitto và gateway.

~~~text
Điện thoại phát Wi-Fi
  -> ESP32 bắt frame: RSSI gốc + capture_unix_ms của chính ESP32
  -> Queue / task gửi đóng gói nhiều mẫu gốc thành MQTT JSON
  -> Mosquitto chuyển tiếp tới gateway
  -> Gateway xác định session, lượt đo và thời điểm bắt mẫu
  -> Ghi ngay từng mẫu vào CSV, không median, mean hoặc smoothing
~~~

Chọn bàn (Z1–Z25 theo ground truth), đặt điện thoại đúng tâm vàng, xác nhận rồi bấm Start Measurement.
Lượt đo bắt đầu ngay trong COLLECTION_DURATION_S giây.
Receiving sau đó chỉ chờ những mẫu đã bắt trong khoảng đo nhưng tới gateway muộn.
Mẫu ngoài khoảng đo hoặc ngoài lượt đo đang chạy không được gắn nhãn để lưu.
Gói MQTT gửi lặp chỉ ghi một lần; các frame riêng biệt có cùng RSSI/timestamp vẫn giữ đủ.

ESP32 vẫn dùng firmware cũ: mỗi chu kỳ 1000 ms bắt frame trong 700 ms rồi gửi batch.
Gateway không chọn lại mẫu theo cửa sổ 1 giây, không ghép mẫu các node và không sửa RSSI.
Chỉ lưu mẫu của target đã chọn; NTP cần đồng bộ để timestamp có nghĩa.

CSV chính đúng 8 cột:

~~~csv
session,timestamp,Zone,ESP01 - RSSI,ESP02 - RSSI,ESP03 - RSSI,ESP04 - RSSI,Vector RSSI
session-dev-002,2026-11-18T09:30:00.123Z,Z1_run01,-51,NULL,NULL,NULL,"[-51,null,null,null]"
session-dev-002,2026-11-18T09:30:00.127Z,Z1_run01,NULL,-62,NULL,NULL,"[null,-62,null,null]"
session-dev-002,2026-11-18T09:30:00.128Z,Z1_run01,-53,NULL,NULL,NULL,"[-53,null,null,null]"
~~~

Mỗi dòng là MỘT frame của MỘT ESP32. Timestamp là thời điểm ESP bắt frame,
chuyển nguyên vẹn từ Unix ms sang UTC có đúng 3 chữ số mili giây.
Z nghĩa là UTC, không phải giờ Việt Nam. Thứ tự dòng là thứ tự nhận qua MQTT;
có thể lệch thứ tự timestamp giữa các ESP. Không thay timestamp bằng giờ laptop
hoặc làm tròn về đầu giây. NULL ở 3 node còn lại là vì dòng đó thuộc một node,
không phải bị mất ba mẫu. Không tạo dòng NULL giả khi không có frame.

Đo lại cùng Session + Zone tăng nhãn Z1_run01, Z1_run02... Kể cả chạy lại gateway
vẫn tiếp tục số run đã lưu; session khác bắt đầu lại run01.
Không ghép các run lại thành Z1 trong file.

File lưu trực tiếp tại COLLECTION_CSV_PATH, không cần bấm download mới được lưu.
Nút Download Raw CSV tải các dòng của session đang chọn.
Bảng web hiển thị tối đa 50 mẫu mới nhất, file CSV giữ toàn bộ mẫu.

Cạnh CSV chính có file *_runs.csv: chỉ lưu metadata lượt đo, phòng, số mẫu và trạng thái.
Không đưa file này vào train và không xóa nếu muốn giữ lịch sử trên web.
Completed nghĩa là kết thúc lượt, đã có mẫu từ cả 4 node và không ghi nhận gián đoạn;
Partial vẫn giữ mọi mẫu đã ghi, không thêm hoặc suy đoán giá trị thiếu.
Nút Exclude trong lịch sử lượt đo đánh dấu lượt có ESP32 bị rớt là Excluded; mẫu vẫn còn trong CSV
nhưng gateway/prepare_data.py bỏ qua lượt đó.

Mỗi batch được ghi/flush xuống đĩa ngay. Nếu dừng gateway giữa lượt, lượt đó thành Partial.
Nếu mất điện hoặc tiến trình bị kill, dữ liệu đã ghi vẫn còn; lượt chưa hoàn tất
được đánh dấu Partial khi mở lại. Có thể mất batch đang ghi lúc xảy ra lỗi.
Không mở file đang thu bằng chương trình khóa quyền ghi; tải một bản CSV để xem bằng Excel.

## 7. Timestamp và dữ liệu cũ

Excel hiện 1.79E+12 có thể chỉ là cách hiển thị số. Kiểm tra CSV bằng VSCode để biết
file còn nguyên 13 chữ số hay đã bị lưu lại dạng làm tròn.
CSV mới dùng UTC dạng 2026-11-18T09:30:00.123Z nên không hiện số khoa học.

Nếu CSV cũ đã bị Excel ghi đè/làm tròn, không thể tự khôi phục các chữ số bị mất.
Cần bản xuất gốc hoặc dữ liệu gốc tương ứng.
Các file .db cũ được giữ nguyên để không mất dữ liệu; gateway mới không đọc/ghi
SQLite và không tự chuyển dữ liệu cũ sang CSV. CSV mới bắt đầu từ dữ liệu đo mới.
Code SQLite và các luồng tổng hợp/di trú DB cũ đã bỏ.

## 8. Xử lý dữ liệu và đánh giá

Sau khi thu xong, thêm phòng/buổi đo vào `gateway/groundtruth.json` (đường dẫn CSV, cột/hàng ô của bàn), rồi chạy:

~~~powershell
& .\.venv\Scripts\python.exe gateway\prepare_data.py
& .\.venv\Scripts\python.exe gateway\evaluate.py
~~~

`prepare_data.py` loại lượt không Completed và lượt trong `exclude` (in lý do), rồi ghi vào `gateway/output/`:

| File | Nội dung |
|---|---|
| frames.json | Mỗi frame một bản ghi: dataset, run, zone, t (giây từ đầu lượt), ESP01..ESP04, x_m, y_m |
| windows.json | Cửa sổ 10 s không chồng lấn: median từng node mỗi giây, rồi trung bình 10 giây |
| fingerprint_&lt;phòng&gt;.json | Tọa độ 25 bàn và vân tay (trung bình mọi cửa sổ của bàn); gateway đọc file này |

`evaluate.py` ghi `gateway/output/eval/`: results.json, results.tex, sigma_sweep.json, ma trận nhầm lẫn và CDF sai số (PNG). Seed 42.

**Ground truth.** Lưới 15 × 15 ô, ô 0,6 m (9 × 9 m), gốc góc trên trái, X sang phải, Y xuống, bục giảng ở dưới.
ESP01 dưới phải (9, 9), ESP02 dưới trái (0, 9), ESP03 trên phải (9, 0), ESP04 trên trái (0, 0).
Z1 ở góc dưới phải, đánh số rắn theo cột: Z1→Z5 đi lên, Z6→Z10 đi xuống, …, Z25 góc trên trái.
Tọa độ bàn là tâm các ô bàn chiếm (tâm ô k = (k − 0,5) · 0,6).

**Công thức** (`gateway/bayes.py`), với r là vector RSSI 4 node và F_c là vân tay bàn c:

~~~text
D²_c = Σ_i (r_i − F_c,i)²                      chỉ tính các node có dữ liệu
P(c | r) = exp(−D²_c / 2σ²) / Σ_k exp(−D²_k / 2σ²)
~~~

Hệ thống trả về 3 bàn có P cao nhất kèm %. Nguồn: RADAR (Bahl & Padmanabhan, IEEE INFOCOM 2000),
Roos et al. (Int. J. Wireless Information Networks 9(3), 2002), Horus (Youssef & Agrawala, MobiSys 2005).
Bản tính tay bằng Excel trong `docs/bayes/` dùng hệ tọa độ cũ.

**σ.** Khi có đủ 4 node, thứ tự các bàn chỉ phụ thuộc D², nên top-1/top-3 không đổi theo σ.
σ chỉ quyết định % có đáng tin không. Quét σ = 0,5…10 dB trên test khác ngày, log-loss thấp nhất ở 8 dB
(6 dB: 3,02; 8 dB: 2,72; 10 dB: 2,73), nên dùng σ = 8 dB.

**Kết quả** (Bayes σ = 8 dB, dữ liệu 18/11 và 28/11/2026; đoán ngẫu nhiên: top-1 4 %, top-3 12 %, sai số khoảng 4 m):

| Cách chia train → test | Số cửa sổ test | Top-1 | Top-3 | Sai số TB / trung vị / P90 (m) |
|---|---|---|---|---|
| Cùng lượt, 302: 20 s đầu → 10 s cuối (cận trên, rò rỉ) | 25 | 100 % | 100 % | 1,75 / 1,73 / 2,83 |
| Cùng lượt, 401_1 | 25 | 100 % | 100 % | 1,87 / 1,77 / 2,98 |
| Cùng lượt, 401_2 | 25 | 92 % | 100 % | 2,06 / 2,08 / 2,97 |
| **Khác ngày: 401_1 → 401_2** | 81 | **28,4 %** | **48,1 %** | 2,34 / 1,96 / 3,95 |
| **Khác ngày: 401_2 → 401_1** | 81 | **27,2 %** | **46,9 %** | 2,55 / 2,67 / 3,97 |
| 401_1 + 401_2 → 302 | 81 | 19,8 % | 40,7 % | 2,35 / 2,43 / 3,70 |
| 302 + 401_2 → 401_1 | 81 | 33,3 % | 44,4 % | 2,39 / 2,47 / 3,62 |
| 302 + 401_1 → 401_2 | 81 | 18,5 % | 46,9 % | 2,44 / 2,15 / 4,31 |

- Sai số tính từ vị trí kỳ vọng Σ P·xy tới tâm bàn thật. σ = 8 dB làm % trải rộng, nên vị trí kỳ vọng bị kéo về giữa phòng.
  Vì vậy kể cả khi đúng bàn 100 %, sai số vẫn khoảng 1,8 m.
- Test cùng lượt là cận trên vì vân tay và test lấy từ cùng 30 s. Con số thực tế là test khác ngày, top-1 khoảng 28 %, top-3 khoảng 47 %.
- Gộp phòng khác vào train không giúp được.
- MLP, kNN và ensemble Bayes + MLP không tốt hơn Bayes rõ rệt; bảng đầy đủ trong results.json.
- Làm mượt xác suất theo thời gian (p = a·p_mới + (1 − a)·p_cũ) thay đổi top-1/top-3 dưới ±1,5 điểm, nên gateway không dùng.

## 9. Định vị realtime

Đặt COLLECTION_MODE=false, chạy `gateway/prepare_data.py` để có `fingerprint_<ROOM_KEY>.json`, rồi chạy Mosquitto và gateway.
Mỗi epoch 1 s, gateway lấy median RSSI từng node rồi tính Bayes.
Một node rớt hoặc mất chunk thì bị bỏ qua; dưới MIN_NODES node thì không định vị.
Dashboard vẽ 25 bàn theo ground truth, tô màu 3 bàn có % cao nhất và ghi % trên bàn.
ESP32 im lặng quá NODE_OFFLINE_TIMEOUT_MS hiện đỏ.
Kết quả được ghi CSV tại REALTIME_CSV_PATH.
