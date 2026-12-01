# Hướng dẫn chạy RF Localization

## 1. Kết nối hotspot và xem thông số

Bật hotspot **2.4 GHz**, dữ liệu di động và cho phép ít nhất **5 thiết bị** kết nối: laptop + 4 ESP32. Trên iPhone, bật **Tối đa hóa tương thích** nếu có.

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
Ba file .bat ưu tiên cấu hình .env hơn biến cũ trong terminal.

| Biến | Công dụng |
|---|---|
| COLLECTION_MODE | true: thu RSSI thô; false: định vị WCL/EMA và AI |
| SESSION_ID | Session mặc định trên web và AI; phải giống 4 ESP32 |
| MQTT_HOST / MQTT_PORT | IPv4 laptop và cổng broker MQTT |
| TARGET_DEVICE_MAC | MAC mục tiêu; BSSID khi định vị điện thoại hotspot |
| COLLECTION_CSV_PATH | File dữ liệu thô, hiện database/house_collect.csv |
| COLLECTION_DURATION_S | Thời gian một lượt đo, hiện 30 giây |
| COLLECTION_RECEIVE_WAIT_MS | Chờ gói đến trễ, hiện 3000 ms, không kéo dài thời gian đo |
| REALTIME_CSV_PATH | File kết quả định vị WCL/EMA, hiện database/localization.csv |
| ROOM_WIDTH_M / ROOM_LENGTH_M | Phòng 4.3 × 4.2 m |
| GRID_CELL_WIDTH_M / GRID_CELL_LENGTH_M | Ô 0.3 × 0.3 m |
| AI_MODEL_PATH / AI_ROOM_ID | Model chạy real-time và phòng vật lý hiện tại |

DEVICE_TOKEN_SALT phải khớp firmware. Đổi IP/MAC/session trong .env cũng cần chỉnh
trên web từng ESP32; .env không tự đẩy cấu hình xuống node.
Đổi cổng web thì chỉnh cả GATEWAY_PORT và GATEWAY_URL.
Thay đổi phòng trên dashboard chỉ áp dụng trong lần chạy hiện tại; sửa .env để giữ sau restart.

## 5. Chạy hệ thống

Chạy mỗi lệnh ở một terminal tại thư mục dự án; hoặc nhấp đúp file .bat:

~~~powershell
.\scripts\run_mosquitto.bat
~~~

~~~powershell
.\scripts\run_gateway.bat
~~~

Chỉ chạy AI khi COLLECTION_MODE=false:

~~~powershell
.\scripts\run_ai.bat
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
  -> Ghi ngay từng mẫu vào CSV, không median, mean, smoothing hoặc WCL
~~~

Chọn ô, đặt điện thoại đúng tâm vàng, xác nhận rồi bấm Start Measurement.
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

## 8. Ground Truth Excel, preprocessing va train MLP

Cau hinh dataset trong `model/datasets_config.json`: moi dataset co dataset_id,
room_id, raw, runs, ground_truth, enabled va orientation. Duong dan tu thu muc goc.
Them Data4 bang mot entry moi; khong can sua Python.

Excel dung C:Q, hang 2:16. Doc Zone tren o/merged region va tinh tam hinh hoc,
khong suy toa do tu so Zone. Merge 2x2 chi la vung danh dau; ban van 1.2 x 0.6 m.
Bang ngang la mac dinh, vung cao hon rong duoc nhan la ban doc; sua
zone_orientations (vi du {"Z22":"horizontal"}) neu can. Kiem tra mapping truoc train.
Point label la tam ban, khong phai vi tri dien thoai chinh xac; vung ban chi de danh gia.

Chay tu thu muc goc:

~~~powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe model/prepare_dataset.py
& .\.venv\Scripts\python.exe model/train_regression.py
~~~

Raw CSV/Excel/runs khong bi sua. Dau ra `model/prepared/`:
- ground_truth_mapping.csv: vi tri Excel, tam va vung ban.
- dataset_vectors.csv: median theo Unix 1 giay, rieng dataset/session/run, thieu giu NULL.
- features_4.csv, features_8.csv, features_12.csv: cua so 10 vector lien tiep, khong chong lan.
- excluded_runs.csv, quality_report.csv, preparation_report.json: cac luot loai va thong ke.
- training_report.json: so mau va danh sach run train/test.

`exclude_partial=true` bo Partial. `excluded_runs` chi loai `401_02 / Z18_run01`
vi ESP32 rot; khong loai Z18 cua dataset khac. Bat false de giu Partial khi thu nghiem.
File raw van chi thu tho; median chi xuat hien trong buoc preprocessing rieng nay.

Split trong datasets_config.json: group_by_run, group_by_zone hoac leave_one_room_out.
Chinh train_ratio/test_ratio (tong bang 1), random_seed, test_room cho leave_one_room_out.
`model/split_manifest.json` khoa test doc lap; du lieu them duoc gan vao train,
ngoai tru cac group test da khoa thi tiep tuc la test. Neu test goc bi doi/mat thi dung.
Muon doi ty le/che do, dung ten manifest moi cho mot thi nghiem moi; khong so diem
cac thi nghiem khac test set nhu the cung benchmark.

Moi lan train tao model_vN.joblib, ba model_vN_features4/8/12.joblib,
model_vN_metrics.json, model_vN_comparison.csv, model_vN_split.csv va CSV du doan test.
MLP 64-32, imputer/scaler chi fit train, khong partial_fit va khong refit tren test.
Chon so features theo bang so sanh, khong mac dinh 12 tot nhat. Do lua chon cung
nhin diem test, can mot session doc lap nua de xac nhan truoc khi cong bo accuracy.
Chi so khoang cach la den tam ban; inside_table_pct khong phai sai so dien thoai.

Vi tri ESP sua trong .env: ESP01_X_M/ESP01_Y_M ... ESP04_X_M/ESP04_Y_M, don vi met.
Vi du hien tai: ESP04=(0,0), ESP03=(9,0), ESP02=(0,9), ESP01=(9,9).
Day la vi tri ly tuong; thay bang vi tri lap that (co the cach tuong 0.1/0.2 m).
Gateway, dashboard va WCL cung goc tren trai, X sang phai, Y xuong duoi.
Moi run thu moi luu snapshot vi tri. Du lieu cu van giu snapshot cu; khong lay
.env hien tai de viet lai lich su. `esp_positions` va `positions_confirmed` trong
config dataset phai duoc kiem tra voi so do lap that; pipeline bao provisional neu chua xac nhan.

De chay AI: COLLECTION_MODE=false, chon AI_MODEL_PATH=model/output/model_v3.joblib,
AI_ROOM_ID=401 (hoac 302 theo phong dang do), khoi dong lai gateway va AI.
Su dung chung feature_extraction.py, dung 4/8/12 features theo model, imputer/scaler da luu.
Chi du doan sau 10 vector cach nhau dung 1 giay. Mat giay thi warm-up lai.
Nham Zone AI la ban gan nhat trong mapping Excel cua AI_ROOM_ID, khong phai so o grid.
Thu dataset van hoat dong rieng voi COLLECTION_MODE=true, khong can nap firmware.

## 9. File code

- gateway/collection.py, csv_store.py: thu tho va luu CSV, khong preprocessing.
- gateway/config.py, localization.py: doc vi tri ESP va tinh WCL theo met.
- model/prepare_dataset.py: Excel Ground Truth, loai run, vector va features.
- model/feature_extraction.py: cung cong thuc features cho train/inference.
- model/train_regression.py: full retraining, split khoa, metrics va model co phien ban.
- model/live_predictor.py, run_realtime.py: nap model va du doan real-time, khong tu hoc.
