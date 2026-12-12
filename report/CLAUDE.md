# Quy tắc viết báo cáo (report/)

File này được Claude Code tự đọc khi làm việc trong `report/`. Đọc kĩ trước khi làm 

# Thông tin chung của project 
## 1. Thông tin đề tài
- **Môn / mã:** Đồ án HK261-DAGD1-471.
- **Tên đề tài:** Xây dựng hệ thống phát hiện và định vị thiết bị điện tử sử dụng trái phép trong phòng thi dựa trên mạng cảm biến RF.
- **Mô tả (giữ nguyên ý của đề):** Đề tài xây dựng một hệ thống hỗ trợ giám thị phát hiện việc sử dụng thiết bị điện tử trái phép (như điện thoại) trong phòng thi, đồng thời ước lượng khu vực có khả năng chứa thiết bị đó thông qua mạng cảm biến không dây. Hệ thống gồm một module phát hiện tín hiệu vô tuyến (RF) và một mạng cảm biến định vị, kết hợp hiển thị cảnh báo theo thời gian thực nhằm hỗ trợ việc giám sát hiệu quả hơn so với quan sát thủ công.
### 1.1 Năm yêu cầu của đề (báo cáo phải trả lời đủ cả 5)

| # | Yêu cầu | Phần báo cáo phải có |
|---|---|---|
| YC1 | Khảo sát các phương pháp phát hiện tín hiệu RF từ thiết bị điện tử đang hoạt động và các kỹ thuật định vị trong nhà bằng mạng cảm biến không dây, từ đó đề xuất phương án phần cứng và thuật toán phù hợp. | Chương cơ sở lý thuyết + tổng quan, kết thúc bằng bảng so sánh và lý do chọn phương án |
| YC2 | Thiết kế và xây dựng module thu tín hiệu RF để phát hiện sự hiện diện của thiết bị điện tử đang hoạt động trong phạm vi phòng thi. | Thiết kế phần cứng/firmware ESP32 thu gói Wi-Fi, lọc theo địa chỉ MAC |
| YC3 | Xây dựng mạng cảm biến định vị gồm nhiều node không dây, thu thập và xử lý dữ liệu cường độ tín hiệu để ước lượng vị trí thiết bị. | Bố trí 4 node, thu RSSI, bản đồ vân tay, thuật toán Bayes/MLP |
| YC4 | Xây dựng hệ thống trung tâm tổng hợp dữ liệu, hiển thị cảnh báo và vị trí nghi vấn cho người giám sát theo thời gian thực. | Gateway/MQTT, cơ sở dữ liệu, giao diện hiển thị top‑3 bàn nghi vấn |
| YC5 | Thực nghiệm trong không gian mô phỏng phòng thi quy mô nhỏ, đo đạc độ chính xác định vị và tỷ lệ phát hiện đúng/sai, đánh giá khả năng mở rộng cho phòng thi thực tế. | Chương thực nghiệm: mô phỏng + đo thật, đúng giao thức ở mục 6, phần mở rộng |

Trong phần kết luận, liệt kê lại 5 yêu cầu và nói rõ yêu cầu nào **đã đạt**, **đạt một phần**, **chưa đạt**, kèm lý do.

## 2. Tài liệu tham khảo 
- Đọc [file_tham khảo](DACNGD1_Template.pdf) phần References và ghi tài liệu tham khảo theo template đó.
- Kiểu trích dẫn theo template: số trong ngoặc vuông [1], [2]; mỗi mục trong danh mục ghi tác giả, tên, nơi đăng, năm, URL và "visited on" cho nguồn web.
- Các nguồn trên internet phải có link, và link phải truy cập được.
- Ý nào cần nguồn mà chưa có nguồn, hoặc nguồn đúng nhưng không mở được (ví dụ bài IEEE/Springer bị khóa): **không bỏ ý đó**. Đặt `\pending{reference needed: …}` ngay tại chỗ và ghi vào bảng dưới để sinh viên tìm bản mở rồi gửi lại.

### Tài liệu cần tìm (sinh viên tìm và gửi lại)

| Tài liệu | Dùng ở đâu | Tình trạng |
|---|---|---|
| P. Bahl, V. N. Padmanabhan, "RADAR: An In-Building RF-based User Location and Tracking System," IEEE INFOCOM 2000 | Ch.2, fingerprint, công thức D_c | Link hiện tại là IEEE Xplore (bị khóa); cần bản PDF mở |
| T. Roos et al., "A Probabilistic Approach to WLAN User Location Estimation," Int. J. Wireless Inf. Networks, 2002 | Ch.2, Bayes | Chỉ có DOI Springer (bị khóa); cần bản PDF mở |
| T. Yu et al., "A Guide of Fingerprint Based Radio Emitter Localization using Multiple Sensors," IEICE Trans. Commun., 2018, arXiv:1804.02124 | Ch.2 Related work (ứng dụng chống gian lận phòng thi) | Đã thêm (`yu2018guide`), kiểm tra trên arXiv |
| A. Redondi, M. Cesana, 2017 (4 sniffer ở góc phòng) | Ch.2 Related work | Đã thêm (`redondi2018passive`): "Building up knowledge through passive WiFi probes", Computer Communications 117, 2018; là bài tổng quan về sniffer thụ động, không phải bố trí 4 node ở góc |
| Nguồn cho 5 giải pháp chống gian lận (camera AI, nhận diện khuôn mặt, máy dò, giám sát màn hình, giám sát âm thanh) | Ch.1 Motivation | Đã thêm 5 nguồn sinh viên gửi (haider2025pose, tavakolian2018face, liu2016headphone, hackerrank_tab, ege2023talent) |

---

## 3. Thứ tự nội dung báo cáo (bắt buộc, không đổi thứ tự)

Giữ đúng cấu trúc report hiện tại, không thêm/bớt/đổi thứ tự:

1. Cover page (trang bìa)
2. Instructor's Signature
3. Declaration of Authenticity
4. Acknowledgment
5. Abstract
6. Table of Glossary
7. Contents
8. List of Tables
9. List of Figures
10. Nội dung, 6 chương: Introduction, Theoretical Background, System Design and Implementation, Experiment and Evaluation, Conclusion, Plan For Phase 2
11. References

Appendix hiện đang tắt, không bật lại.

## 4. Quy định trình bày

| Mục | Quy định |
|---|---|
| Bảng mã | Unicode |
| Font | **Times New Roman**  |
| Cỡ chữ | **13** cho văn bản chính, thống nhất toàn bài |
| Giãn dòng | 1.3–1.5 |
| Thụt đầu dòng | 1 cm; căn đều hai bên |
| Lề | Trái **3.0 cm**, Phải **2.0 cm**, Trên **2.0 cm**, Dưới **2.0 cm** |

- Tiêu đề chương viết thường, chỉ hoa chữ cái đầu mỗi từ chính, như template ("Theoretical Background"); tiêu đề mục đánh số 1.1, 1.1.1, tối đa 3 cấp.
- Số thập phân dùng dấu chấm (2.5 m; 93 %), thống nhất toàn bài.
- Viết tắt: viết đầy đủ ở lần đầu rồi đặt viết tắt trong ngoặc, ví dụ received signal strength indicator (RSSI); không in nghiêng.
- Trích dẫn theo template (xem mục 2).

## 5. Dữ liệu dự án 

Thông tin dưới đây do nhóm cung cấp; các thư mục phân tích gốc không nằm trong repo. Chỉ dùng các con số ở đây, hoặc con số kiểm tra được trong `database/` và `gateway/output/` (sinh ra bởi `gateway/prepare_data.py` và `gateway/evaluate.py`). Con số nào không có thì hỏi sinh viên.

Số liệu kết quả lấy từ `gateway/output/eval/` (σ = 8 dB). Toàn bài dùng lưới 9 × 9 m (15 × 15 ô 0.6 m, gốc góc trên trái) theo `gateway/groundtruth.json`; không ghi kích thước đo bằng thước. Không dùng phòng nhỏ 4.3 × 4.2 m và file Excel trong `docs/bayes/`.

### 5.1. Phần cứng và thiết lập
- **4 ESP32** đặt ở **4 góc phòng**, cao **155 cm**. ESP01 góc dưới phải (gần bàn giáo viên/máy tính), ESP02 góc dưới trái (cửa), ESP03 góc trên phải, ESP04 góc trên trái. Bục giảng ở phía dưới.
- Thiết bị mục tiêu: điện thoại **Oppo A58** bật **hotspot Wi‑Fi 2,4 GHz**. Các ESP32 làm client của chính hotspot đó và lọc gói theo địa chỉ phát (TA) khớp MAC của điện thoại.
- Bàn cao **74 cm**. Phòng có **25 bàn**, vùng **Z1–Z25**; Z1 ở góc dưới phải, đánh số rắn theo cột.
- Dữ liệu đo: phòng **401‑C4** ngày **18/11** và **28/11**, phòng **302‑C4** ngày **28/11**. Mỗi bàn **1 lượt 30 s** mỗi buổi. Loại bỏ lượt `Z18_run01` ngày 28/11 phòng 401 (ESP32 rớt).


### 5.2. Giới hạn bắt buộc phải ghi
- Hệ thống hiện định vị **một thiết bị đã biết MAC đang phát hotspot**. Điện thoại thật của thí sinh thường không phát hotspot mà phát probe request hoặc data frame với **MAC ngẫu nhiên**; chế độ máy bay hoặc tắt Wi‑Fi/BLE thì không phát gì.
- Chỉ có 2 ngày đo ở 401 và 1 ngày ở 302, mỗi bàn 1 lượt, đo tuần tự Z1→Z25 nên trôi theo thời gian lẫn với vị trí.
- Bàn ở 3 bộ dữ liệu không trùng vị trí hoàn toàn; hai pipeline từng dùng hệ tọa độ khác nhau.
- 4 node ở góc chỉ khoanh được cụm khoảng 2–3 bàn, chưa đến mức một bàn.
- Chưa đo trong kịch bản phòng có thí sinh ngồi.

## 6. Quy tắc trung thực (không được vi phạm)

1. **Không bịa số liệu.** Mọi con số kết quả phải được đo hoặc do sinh viên cung cấp. Chỗ cần số mà chưa có: viết \pending{…}.
2. **Không bịa tài liệu tham khảo.** Chỉ trích dẫn tài liệu hoặc tài liệu AI đã mở được và kiểm tra tiêu đề, tác giả, năm, nơi đăng. Không bịa DOI, số trang, tập/số. Nếu không kiểm tra được thì để \pending{…}.
3. **Không gán cho tài liệu một kết quả mà nó không nói.** Ví dụ: không viết bài Waddar 2025 "đạt sai số dưới 1 m" vì tóm tắt của họ chỉ ghi phần trăm.
4. **Không trình bày kết quả cùng lượt đo (92–100 %) như độ chính xác thật của hệ thống.** Con số đại diện là kết quả khác ngày ở 401: top‑1 27–28 %, top‑3 47–48 % (ngẫu nhiên 4 % / 12 %). Không dùng chỉ số "đúng hoặc kề".
5. **Không bịa phần đã làm.** Nếu giao diện hiển thị, cảnh báo thời gian thực, hay một buổi đo nào đó chưa có trong tài liệu, hỏi sinh viên hoặc để `\pending{…}`; không mô tả như đã làm xong.
6. **Không chép nguyên văn** đoạn dài từ bài báo. Diễn giải bằng lời mình và trích nguồn.
7. Phân biệt rõ **đã kiểm chứng** (đo hoặc chạy được) với **suy luận / đề xuất**. Dùng câu như "kết quả cho thấy" cho cái đã đo, "có thể", "đề xuất" cho cái chưa kiểm chứng.
8. Hình ảnh: chỉ dùng hình có trong thư mục dự án hoặc do sinh viên đưa.

---

## 7. Quy trình làm việc cho AI
1. Đọc kĩ file này và viết từng chương một. Chỗ nào không rõ, không biết thì ghi `\pending{…}`.
2. Sửa xong mỗi chương: build lại, rồi liệt kê các `\pending` còn lại của chương đó **trong câu trả lời** (không ghi vào report).
3. Trước khi giao, tự kiểm tra: đủ các phần theo thứ tự ở mục 3; đủ 5 yêu cầu; mọi con số có nguồn; mọi trích dẫn có trong danh mục tài liệu tham khảo và ngược lại.


# Quy tắc viết 
## 1. Ngôn ngữ và giọng văn

Báo cáo viết bằng **tiếng Anh học thuật** (academic/technical English), theo văn phong luận văn kỹ thuật, không phải văn nói hay văn blog.

- Nhưng đừng dùng từ ngữ mạnh quá, viết nó trung tính nha:
ví dụ hãy dùng
+ "Three problems have to be solved together:" thay vì "The system must address three interrelated problems:"
+ "Unauthorized electronic devices" thay vì "The use of unauthorized electronic devices"
- Trang trọng vừa phải, câu đơn giản, dễ đọc. Tránh từ "nặng" như interrelated, substantially, genuinely, ultimately, thereby, constitute.
- Tham khảo văn phong từ [file_tham khảo](DACNGD1_Template.pdf)
- Mỗi bảng và hình phải được nhắc tới và giải thích trong văn bản.
- Giọng khách quan, trung tính. Ưu tiên câu bị động hoặc chủ ngữ là hệ thống/phương pháp ("The system is designed to…", "This approach assumes…"). Chỉ dùng "we" cho việc nhóm đã làm ("we collected…"), và dùng tiết kiệm. Không dùng "you", "I", "our team" lặp lại.
- Không dùng từ thân mật hoặc mơ hồ:
- Không được dùng \emph{} bừa bãi trong phần nội dung. Hiện chỉ được dùng cho tên hai giai đoạn (*Computer Engineering Project*, *Capstone Project*), như template. Chỗ khác bắt buộc xài thì phải nói để sinh viên duyệt.

  | Tránh | Dùng |
  |---|---|
  | make it easy to, easy to hide/miss | facilitate, are difficult to detect visually |
  | a lot of, lots of, tons of | a large number of, numerous |
  | find, figure out | determine, identify, estimate |
  | look at, check | examine, inspect, verify |
  | get, got | obtain, acquire, achieve |
  | big, huge | significant, substantial |
  | show (lặp lại) | demonstrate, indicate, illustrate |
  | not useful, bad, good | of limited practical value, inadequate, adequate |
  | can't, don't, it's | cannot, do not, it is (không viết tắt) |
  | thing, stuff | component, element, factor |
  | try to | attempt to, aim to |
  | So, But, And (đầu câu) | Therefore, However, In addition |

- Không cường điệu, không sáo rỗng: tránh "very", "really", "extremely", "revolutionary", "in today's era…", "it is obvious that".
- Khẳng định phải có căn cứ: số liệu đã đo, trích dẫn `\cite{}`, hoặc lập luận. Nhận định chưa kiểm chứng dùng từ rào đón ("may", "is likely to", "suggests"). Nhận định về sản phẩm hoặc giải pháp bên ngoài mà chưa có nguồn thì để `\pending{citation: …}`.
- Dùng thuật ngữ chính xác, nhất quán trong toàn báo cáo: received signal strength indicator (RSSI), sensor node, gateway, fingerprint map, reference location, invigilator, candidate, examination room. Viết tắt định nghĩa ở lần dùng đầu và có trong Table of Glossary.

## 2. Cấu trúc đoạn

- Mỗi đoạn một ý chính. Câu đầu nêu ý, các câu sau giải thích, dẫn chứng, và câu cuối nối sang ý kế tiếp khi cần.
- Không giới hạn số câu, nhưng mọi câu phải thêm thông tin: lý do, cơ chế, hạn chế cụ thể, hoặc liên hệ với đề tài. Không lặp ý, không diễn đạt lại câu trước.
- Danh sách (`itemize`/`enumerate`): mỗi mục bắt đầu bằng **tên in đậm:** rồi viết câu hoàn chỉnh. Các mục cùng cấu trúc ngữ pháp.
- Cấu trúc các chương đang ổn không tự ý thêm chương mới, nếu cần thiết hỏi hỏi ý kiến tui trước khi thêm.

## 3. Ngữ Pháp

- Lý thuyết, sự thật chung: hiện tại đơn ("RSSI decreases with distance").
- Công việc đã làm, thí nghiệm: quá khứ đơn ("The data were collected…").
- Kết quả trong bảng/hình: hiện tại đơn ("Table 4.2 shows…").
- Kế hoạch giai đoạn 2: tương lai ("will be…").

## 4. Kỹ thuật LaTeX

- Build bằng MiKTeX pdfLaTeX (không dùng XeLaTeX): pdfLaTeX → BibTeX → pdfLaTeX ×2.
- Không đổi font, lề, layout trong `hcmut-thesis.cls` nếu không được yêu cầu. Ngoại lệ đã được duyệt: cỡ chữ 13, giãn dòng 1.3–1.5, thụt đầu dòng 1 cm.
- Chỗ thiếu số liệu, hình hoặc nguồn: `\pending{…}` (hiện chữ đỏ `[TODO: …]`), mô tả rõ cần gì.
- Đơn vị: `9 \times 9\,m`, `2.4\,GHz`; số thập phân dùng dấu chấm.
- RSSI (mức công suất thu) dùng **dBm**, ví dụ `-70\,dBm`. Độ suy hao, độ lệch chuẩn σ và độ chênh lệch giữa hai giá trị RSSI dùng **dB**, ví dụ `\sigma = 1.5\,dB`.
- Tên hai giai đoạn: *Computer Engineering Project* (giai đoạn 1) và *Capstone Project* (giai đoạn 2).
