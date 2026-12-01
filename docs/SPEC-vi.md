# FinMirror – Phạm vi công việc (SPEC)

**Trạng thái:** Draft · **Bản gốc:** [SPEC-en.md](SPEC-en.md)

Tài liệu này xác định FinMirror phải làm gì, không được làm gì, và tiêu chí để kiểm thử từng feature. Đây là tài liệu tham chiếu cấp cao nhất cho mọi người tham gia xây dựng sản phẩm.

| Tài liệu | Phụ trách |
| --- | --- |
| [`SPEC-en.md`](SPEC-en.md) | Bản spec chính thức (canonical) bằng tiếng Anh |
| `SPEC-vi.md` (file này) | Bản dịch tiếng Việt của `SPEC-en.md`, được cập nhật đồng bộ |
| [`features/`](features/) | Mỗi feature một file: flow, màn hình, dữ liệu, edge case, test chi tiết |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Các component, data model, cấu trúc bên trong của agent, hạ tầng |
| [`CHECKLIST.md`](CHECKLIST.md) | Checklist các bước xây dựng theo thứ tự, từ chuẩn bị đến nộp bài |

Khi spec và một file feature mâu thuẫn, spec được ưu tiên cho tới khi được cập nhật. Khi file này và `SPEC-en.md` mâu thuẫn, `SPEC-en.md` được ưu tiên. Video demo, slide và nội dung pitch sẽ được chuẩn bị riêng khi app đã chạy; tài liệu này không bao gồm các phần đó.

## 1. Mục tiêu

FinMirror là một AI assistant nghiên cứu và kiểm chứng thông tin thay cho nhà đầu tư trẻ mới bắt đầu: tin đồn, lời mời đầu tư, thông tin về một mã cổ phiếu Việt Nam, và lý do đằng sau lệnh họ sắp đặt. Người dùng chỉ đặt lệnh khi thông tin đã được kiểm chứng.

Sản phẩm nhắm tới hai chủ đề của MoMo Tech Contest, cả hai đều là chủ đề chính:

- **AI Assistant:** agent hành động thay người dùng. Nó lên danh sách cần kiểm tra, tìm kiếm, đọc, đối chiếu và đưa ra verdict.
- **Anti-Fraud:** kiểm tra tin đồn và lời mời đầu tư, và gắn cờ các dấu hiệu lừa đảo.

**Bài nộp được coi là hoàn thành khi:**

- Mọi feature Must (M1–M9) đạt acceptance criteria ở mục 7.
- Sản phẩm chạy trên một link public và ổn định trong suốt quá trình chấm.
- Giám khảo đăng nhập bằng `judge1`–`judge5` và chạy được các sample input trong user guide.
- Điểm accuracy benchmark (x/N) đã được đo và công bố.

## 2. Người dùng và vòng lặp chính

**Người dùng mục tiêu:** sinh viên và người mới đi làm 18–30 tuổi, chưa đầu tư hoặc vừa mới bắt đầu.

**Vòng lặp chính (core loop):**

1. Người dùng nhập một mã cổ phiếu (ticker), hoặc dán một tin đồn hay lời mời đầu tư.
2. Agent kiểm chứng và trả về report kèm evidence.
3. Người dùng đặt một lệnh mô phỏng, chọn các dữ kiện đã kiểm chứng làm lý do và viết thêm lý do của mình.
4. Decision Mirror kiểm chứng các lý do đó. Nếu một claim quan trọng thiếu evidence hoặc vị thế quá lớn, lệnh bị hold.
5. Người dùng học một catch-up lesson nhắm đúng lỗ hổng mà Mirror vừa phát hiện.
6. Người dùng quyết định lại. Mọi lần kiểm tra và quyết định được lưu vào Journey.

```mermaid
flowchart LR
    IN["Ticker hoặc tin đồn"] --> AG["Verification agent<br/>M1 · M2 · M3"]
    AG --> OR["Lệnh mô phỏng<br/>kèm lý do"]
    OR --> MI{"Decision Mirror<br/>M4"}
    MI -- "Reasoning checked" --> JO[("Journey<br/>M7")]
    MI -- "Hold" --> LE["Catch-up lesson<br/>M5"]
    LE --> AGAIN["Quyết định lại"]
    AGAIN --> OR
    AGAIN -- "Vẫn đặt / huỷ" --> JO
    LV["Level (M6)"] -.-> AG
```

## 3. Phạm vi

### 3.1 Must (trong phạm vi)

Mọi feature Must đều bắt buộc cho bài nộp.

| ID | Feature | Mục đích | Chi tiết |
| --- | --- | --- | --- |
| M1 | Kiểm chứng tin đồn và lời mời đầu tư | Kiểm chứng bất kỳ đoạn text nào theo từng claim, trả về verdict kèm evidence | [features/M1-rumor-verification.md](features/M1-rumor-verification.md) |
| M2 | Ticker verification profile | Nghiên cứu bất kỳ mã cổ phiếu 3 ký tự nào theo bộ câu hỏi chuẩn | [features/M2-ticker-profile.md](features/M2-ticker-profile.md) |
| M3 | Fraud signal check | Gắn cờ dấu hiệu lừa đảo trong mọi đoạn text được dán vào, kể cả khi không tìm thấy nguồn | [features/M3-fraud-signals.md](features/M3-fraud-signals.md) |
| M4 | Giao dịch mô phỏng và Decision Mirror | Lệnh bằng tiền ảo; kiểm chứng lý do đặt lệnh, hold lệnh thiếu evidence hoặc quá tập trung, gắn tag bias | [features/M4-decision-mirror.md](features/M4-decision-mirror.md) |
| M5 | Catch-up lessons | Bài học ngắn và quiz 3 câu cho bias hoặc lỗ hổng vừa phát hiện; phát hiện khi lỗ hổng đã học bị lặp lại ở lệnh sau | [features/M5-catch-up-lessons.md](features/M5-catch-up-lessons.md) |
| M6 | Level check | Quiz ngắn và nút đổi level để chỉnh cách giải thích report | [features/M6-level-check.md](features/M6-level-check.md) |
| M7 | Journey và tiến bộ | Lịch sử kiểm tra và quyết định; tỉ lệ claim có evidence trên mỗi lệnh; kiến thức cần bổ sung; so sánh hai quyết định | [features/M7-journey.md](features/M7-journey.md) |
| M8 | Judge-ready setup | Tài khoản tạo sẵn, dữ liệu nạp sẵn, nút reset, giới hạn, hosting luôn chạy | [features/M8-judge-setup.md](features/M8-judge-setup.md) |
| M9 | Accuracy benchmark | Bộ claim có nhãn và điểm accuracy đo được | [features/M9-accuracy-benchmark.md](features/M9-accuracy-benchmark.md) |

### 3.2 Hoãn (chỉ làm sau khi mọi Must đã đạt)

| ID | Feature | Mục đích | Chi tiết |
| --- | --- | --- | --- |
| S1 | Proactive alerts | Kiểm tra lại lý do của các vị thế đang mở và cảnh báo khi có thông tin mới. Làm sau feature flag, mặc định tắt | [features/S1-proactive-alerts.md](features/S1-proactive-alerts.md) |
| S2 | Q&A có trích dẫn | Trả lời câu hỏi về một mã chỉ dựa trên các nguồn agent đã kiểm chứng | [features/S2-cited-qa.md](features/S2-cited-qa.md) |
| D1 | Đăng ký public | Tự đăng ký bằng email và mật khẩu, kèm quyền admin xoá tài khoản phá hoại. Khi chưa làm, chỉ có tài khoản tạo sẵn (M8) | [features/M8-judge-setup.md](features/M8-judge-setup.md#accounts) |

### 3.3 Won't (ngoài phạm vi)

| ID | Hạng mục | Ghi chú |
| --- | --- | --- |
| W1 | Giao dịch tiền thật qua công ty chứng khoán | Chỉ nằm trong roadmap |
| W2 | Lộ trình học đầy đủ kiểu Duolingo | Được thay bằng M5 và M6 |
| W3 | Upload ảnh chụp màn hình | Tránh dữ liệu cá nhân của bên thứ ba |
| W4 | Crypto, app mobile native, phân khúc nhà đầu tư có kinh nghiệm | Không thuộc vòng này |

Những thứ sau cũng nằm ngoài phạm vi ở mọi nơi trong sản phẩm:

- Khuyến nghị mua/bán và giá mục tiêu
- Tiền thật dưới mọi hình thức
- Giá cổ phiếu realtime
- Rumor and investment-fraud radar cho các team fintech (không xây)
- Kho tin tức nạp sẵn (agent nghiên cứu web theo yêu cầu)

## 4. Component dùng chung: verification agent

M1, M2 và M4 (cùng S1, S2 nếu làm) dùng chung một verification agent. Mục này là contract mà các feature đó dựa vào. Cấu trúc bên trong nằm ở [ARCHITECTURE.md](ARCHITECTURE.md) và [M1](features/M1-rumor-verification.md).

### 4.1 Input và output

| | Contract |
| --- | --- |
| Input | Text tự do (tin đồn, lời mời, lý do đặt lệnh) hoặc một ticker. Ticker được mở rộng thành bộ câu hỏi chuẩn của M2 |
| Output | Một report gồm một dòng tóm tắt dễ hiểu, danh sách claim (mỗi claim có label, verdict và evidence), mục "Các thông tin chính đã có nguồn chưa?" và "Nên kiểm tra thêm". Report của ticker nhóm claim thành từng section theo câu hỏi chuẩn |
| Claim label | `Fact` · `Opinion` · `Forecast`. Chỉ Fact được kiểm chứng; Opinion và Forecast chỉ được gắn nhãn, không kiểm chứng như sự thật |
| Verdict | `Confirmed` · `Refuted` · `Conflicting` · `Not enough evidence` |
| Evidence item | Link, ngày đăng (hoặc "không rõ ngày"), loại nguồn (theo tier), stance (`Supports` / `Refutes`), excerpt khớp nguyên văn từng chữ với trang đã fetch |
| Progress | Stream từng bước (tách claim, tìm kiếm, đọc, đối chiếu, kết luận) lên UI ngay khi diễn ra |

### 4.2 Pipeline

1. **Decompose:** tách input thành các claim kiểm chứng được, gắn nhãn Fact, Opinion hoặc Forecast, và viết 2–3 query tiếng Việt cho mỗi Fact. Khi text nêu tên một tổ chức huy động hoặc quản lý tiền, thêm một Fact ngầm rằng tổ chức đó được Ủy ban Chứng khoán Nhà nước cấp phép (license check, M1).
2. **Plan:** ưu tiên các domain tier 1–2 trước (gồm cả website của chính công ty khi claim nhắc tới một mã có trong danh sách), sau đó mới đến open web.
3. **Search and read:** gọi search API, fetch từng trang (HTML hoặc PDF dạng text), trích nội dung và ngày đăng. Trang cần JavaScript đi qua headless browser.
4. **Cross-check:** với mỗi trang, LLM chọn các câu liên quan theo số thứ tự và đánh dấu Supports, Refutes hoặc Unrelated. Code ghép excerpt từ văn bản gốc của trang, nên excerpt luôn nguyên văn. Nhiều bài trích cùng một nguồn gốc chỉ tính là một nguồn. Evidence cũ hơn khoảng thời gian cho phép (tính từ hôm nay) không được tính và chỉ hiển thị làm bối cảnh.
5. **Verdict:** áp dụng các rule ở mục 4.3 bằng code.
6. **Report:** trả về verdict cho từng claim kèm evidence, cùng hai mục "Các thông tin chính đã có nguồn chưa?" và "Nên kiểm tra thêm" nêu các nguồn còn thiếu.

```mermaid
flowchart TD
    IN["Input: text hoặc ticker"] --> S1["1 · Decompose<br/>claim gắn nhãn Fact / Opinion / Forecast"]
    S1 -- "Opinion / Forecast" --> S6
    S1 -- "Fact" --> S2["2 · Plan<br/>tier 1–2 và website công ty trước"]
    S2 --> S3["3 · Search and read<br/>HTML hoặc PDF, ngày đăng"]
    S3 --> S4["4 · Cross-check<br/>số thứ tự câu + stance; code ghép excerpt<br/>gộp cùng nguồn gốc · loại tin cũ"]
    S4 --> S5["5 · Verdict<br/>rule bằng code (4.3)"]
    S5 --> S6["6 · Report<br/>tóm tắt · evidence · nên kiểm tra thêm"]
    FR["M3 fraud signal check"] -. "chạy song song với text được dán" .-> S6
```

### 4.3 Verdict rules (bằng code, không bao giờ để LLM quyết định)

Đây là ngưỡng khởi điểm. Tinh chỉnh dựa trên M9 benchmark.

| Verdict | Điều kiện |
| --- | --- |
| Confirmed | Ít nhất 1 nguồn tier 1 ủng hộ và không có nguồn tier 1 nào bác bỏ; hoặc, khi không có evidence tier 1, ít nhất 2 nguồn tier 2 độc lập ủng hộ và không nguồn nào bác bỏ |
| Refuted | Một nguồn tier 1 bác bỏ và không có nguồn tier 1 nào ủng hộ; hoặc, khi không có evidence tier 1, ít nhất 2 nguồn tier 2 độc lập bác bỏ và không nguồn nào ủng hộ |
| Conflicting | Các nguồn tier 1 vừa ủng hộ vừa bác bỏ; hoặc, khi không có evidence tier 1, các nguồn tier 2 vừa ủng hộ vừa bác bỏ |
| Not enough evidence | Chỉ có nguồn tier 3, hoặc không tìm thấy nguồn liên quan, hoặc chỉ có một nguồn tier 2 |

Tier 1 quyết định khi có mặt: công bố chính thức được ưu tiên hơn báo chí. Thứ tự đánh giá chi tiết nằm trong [M1](features/M1-rumor-verification.md#step-5--verdict-code-rulesverdictpy).

### 4.4 Source tiers (danh sách domain do team tự chọn, không bao giờ để LLM chấm)

| Tier | Hiển thị cho người dùng | Loại nguồn | Cách dùng |
| --- | --- | --- | --- |
| 1 | Nguồn chính thức | Ủy ban Chứng khoán Nhà nước, HOSE, HNX, website của chính doanh nghiệp (lấy từ danh sách mã) | Một mình đủ để xác nhận hoặc bác bỏ |
| 2 | Báo chí | Báo chí chính thống, báo cáo phân tích của công ty chứng khoán | Là evidence cho fact; ý kiến chỉ hiển thị dưới dạng Opinion |
| 3 | Diễn đàn – MXH | Diễn đàn, mạng xã hội, tin nhắn chuyển tiếp, trang không rõ nguồn gốc | Không bao giờ được tính là evidence |

Danh sách domain nằm trong config. Người dùng không bao giờ thấy chữ "tier 1/2/3".

## 5. Yêu cầu xuyên suốt

Mọi feature phải đáp ứng các yêu cầu sau.

### 5.1 Rào chắn pháp lý

Tư vấn đầu tư chứng khoán là hoạt động cần giấy phép tại Việt Nam.

- Không có khuyến nghị mua/bán và không có giá mục tiêu ở bất kỳ đâu trong output của AI hay nội dung UI. Cho phép các cách dùng trung tính: chiều lệnh "Mua (mô phỏng)" / "Bán (mô phỏng)" và các cụm từ chỉ sự kiện như "mua lại cổ phiếu quỹ", "mua ròng".
- Hai lớp chặn: system prompt cấm khuyến nghị, và output filter nhắm vào các cụm mang tính tư vấn ("nên mua", "khuyến nghị", "giá mục tiêu", "điểm mua", "chốt lời"…). Excerpt có xếp hạng của chuyên gia phân tích hoặc giá mục tiêu không được hiển thị; report chỉ hiện link và câu "Một báo cáo phân tích có đưa ra ý kiến".
- Màn hình đặt lệnh và kiểm chứng có disclaimer (mục 5.7).
- Sau khi Mirror cho lệnh qua, nhãn là "Reasoning checked" (mục 5.7), không bao giờ dùng từ mang nghĩa được duyệt, tốt hay an toàn. UI ghi rõ một dữ kiện có nguồn không phải là lý do để giao dịch.
- Chỉ dùng tiền ảo.

### 5.2 Tính toàn vẹn của evidence

- Mọi excerpt được hiển thị đều do code lấy từ văn bản của trang đã fetch; LLM chỉ chỉ ra số thứ tự câu.
- Nguồn tier 3 không bao giờ được tính là evidence.
- Các bài trích cùng một nguồn gốc chỉ tính là một nguồn.
- Chỉ lưu và hiển thị excerpt ngắn, link và ngày đăng, không bao giờ lưu toàn bộ bài viết.

### 5.3 Tính lặp lại được

- Dùng chế độ ép JSON schema của nhà cung cấp nếu có hỗ trợ. Nếu không, bắt buộc gọi tool với schema và dùng Pydantic kiểm tra các đối số trả về. Nếu kết quả từ tool không đúng schema, thử lại một lần với cùng ứng viên, vẫn áp dụng các giới hạn về dữ liệu và credit. Nếu vẫn sai, chuyển sang ứng viên đủ điều kiện tiếp theo. Chỉ dùng hoặc lưu vào bộ nhớ đệm kết quả đã qua kiểm tra. Không truyền tham số lấy mẫu như `temperature`.
- Verdict, hold và rule về bias được quyết định bằng code.
- Kết quả claim và response của LLM được cache, nên cùng một input trả lại cùng các claim và verdict khi cache còn hạn. Rule hold được tính lại cho từng lệnh dựa trên verdict và danh mục của người dùng.
- Lệnh đã đặt giữ kết quả Mirror của nó vĩnh viễn.

### 5.4 Dữ liệu và quyền riêng tư

- Màn hình consent nói rõ những gì được gửi tới các LLM provider và search API, và một số provider xử lý dữ liệu bên ngoài Việt Nam. Từ chối consent thì bị đăng xuất.
- Text người dùng nhập (tin đồn dán vào, lý do đặt lệnh, câu hỏi), và các claim tách ra từ đó, không bao giờ được gửi tới provider có điều khoản cho phép dùng nội dung để train. Các provider đó chỉ được nhận dữ liệu từ ticker profile và benchmark.
- Dữ liệu người dùng được lưu: email, level, lịch sử kiểm chứng, lịch sử lệnh mô phỏng.
- Hồ sơ mã chỉ hiển thị tin đồn về công ty thật kèm verdict, không bao giờ hiện text trơn (M2).
- Tin đồn và lời mời mẫu dùng công ty và mã hư cấu, không trùng với bất kỳ công ty niêm yết hay thương hiệu thật nào, và có nhãn "TIN ĐỒN MÔ PHỎNG" (mục 5.7). Không bao giờ bịa tin đồn về công ty thật. Ngoại lệ duy nhất là benchmark M9: các claim kiểm thử chỉ dùng nội bộ, không bao giờ xuất hiện trong sản phẩm, slide hay video.
- Giá cổ phiếu là giá tham khảo đóng cửa (EOD) lấy từ vnstock hoặc API dữ liệu của công ty chứng khoán. Team đã gửi yêu cầu xác nhận bằng văn bản tới nguồn dữ liệu. Nếu nguồn lỗi hoặc bị chặn, simulator chuyển sang giá mô phỏng. Mọi giá đều ghi rõ nguồn và ngày, hoặc ghi là giá mô phỏng. Nguồn và điều khoản sử dụng được khai báo trong README.

### 5.5 Vận hành

- Giới hạn số lần kiểm chứng và số lệnh theo từng tài khoản; giới hạn theo IP chỉ áp dụng cho các endpoint chưa đăng nhập.
- Chi phí LLM và search chỉ được trả bằng credit. Mỗi nguồn credit có hạn mức cứng đặt thấp hơn số dư thật. Khi mọi nguồn đều hết, sản phẩm trả kết quả từ cache hoặc thông báo "hệ thống đang bận"; không bao giờ phát sinh chi phí thật.
- Kết quả claim, report của ticker và kết quả search được cache và dùng chung giữa các người dùng. Health check không bao giờ tiêu credit search hay LLM.
- Hosting luôn chạy, có cảnh báo khi chi phí hoặc lỗi tăng đột biến.
- Chỉ module AI của backend được gọi LLM và search API.
- Source code, các file config và danh sách domain không thay đổi sau khi nộp bài. Các công tắc vận hành (kill switch, giới hạn, bật/tắt provider) nằm trong biến môi trường hoặc database và được khai báo trong README là chỉ dành cho vận hành.

### 5.6 UX

- UI tiếng Việt. Responsive từ độ rộng 360 px; dùng được trên điện thoại và máy tính.
- Tiến trình của agent hiển thị trực tiếp: mỗi claim một dòng, cho biết bước đang chạy. Với text được dán, kết quả fraud check hiện ngay trên màn hình tiến trình khi bước từ khoá xong (vài giây), trước mọi verdict.
- Trong lúc kiểm tra, trang cho biết thường mất bao lâu và kết quả sẽ được lưu trong Journey nếu người dùng rời trang.
- Mỗi report mở đầu bằng một dòng tóm tắt dễ hiểu và kết thúc bằng bước tiếp theo rõ ràng (ví dụ "Xem hồ sơ mã" hoặc "Mô phỏng lệnh với các dữ kiện này").
- Phần giải thích thay đổi theo level của người dùng (M6); nút đổi level trên mọi report đổi ngay lập tức.

### 5.7 Nội dung tiếng Việt cố định

Mọi chuỗi UI nằm trong một file nội dung tiếng Việt. Các chuỗi sau là cố định:

| Khái niệm | Text tiếng Việt |
| --- | --- |
| Confirmed / Refuted / Conflicting / Not enough evidence | Đã xác nhận / Bị bác bỏ / Các nguồn mâu thuẫn / Chưa đủ bằng chứng |
| Fact / Opinion / Forecast | Dữ kiện / Ý kiến / Dự đoán |
| Tier 1 / 2 / 3 | Nguồn chính thức / Báo chí / Diễn đàn – MXH |
| Are the key facts sourced? (Yes / Partly / No) | Các thông tin chính đã có nguồn chưa? (Có / Một phần / Chưa) |
| What to check next | Nên kiểm tra thêm |
| Reasoning checked | Lý do đã được kiểm tra nguồn |
| Order held | Lệnh đang tạm giữ để bạn xem lại |
| SIMULATED RUMOR | TIN ĐỒN MÔ PHỎNG |
| Buy / Sell (chiều lệnh) | Mua (mô phỏng) / Bán (mô phỏng) |
| Disclaimer | FinMirror chỉ kiểm tra nguồn của thông tin, không đưa ra khuyến nghị mua hay bán. Mọi giao dịch trong ứng dụng dùng tiền ảo. |
| Không có dấu hiệu lừa đảo | Không thấy dấu hiệu lừa đảo quen thuộc. Điều này không chứng minh tin nhắn là an toàn. |
| Đang chờ | Việc kiểm tra thường mất 1–2 phút. Bạn có thể rời trang, kết quả sẽ được lưu trong Hành trình. |
| Bận | Hệ thống đang bận. Vui lòng thử lại sau ít phút. |
| Vượt giới hạn | Bạn đã dùng hết lượt kiểm tra trong giờ này. Vui lòng thử lại sau. |
| Nhãn giá | Giá tham khảo đóng cửa ngày {date} ({source}), chỉ dùng cho mô phỏng / Giá mô phỏng |

Không bao giờ dùng làm nhãn hoặc verdict: "được duyệt", "chấp thuận", "tốt", "an toàn", "nên mua", "nên bán", "khuyến nghị", "giá mục tiêu".

## 6. Decision Mirror rules (tóm tắt)

Spec đầy đủ ở [M4](features/M4-decision-mirror.md).

- **Lý do:** các dữ kiện người dùng chọn từ report trước giữ nguyên verdict; lý do viết tự do được tách thành claim và kiểm chứng. Mọi Fact trong lý do đều là claim quan trọng.
- **Hold lệnh khi có bất kỳ điều kiện nào sau:**
  - **H1:** một Fact quan trọng là Not enough evidence, Refuted hoặc Conflicting;
  - **H2 (chỉ lệnh mua):** không có Fact quan trọng nào được Confirmed, tức lý do chỉ gồm ý kiến hoặc dự đoán;
  - **H3 (chỉ lệnh mua):** vị thế sau lệnh vượt 30% giá trị danh mục.
- **Bias catalog (cố định, theo thứ tự này):** over-concentration, rumor-driven, FOMO, herd behavior, price anchoring. Bias hiển thị trên mọi lệnh, dù có bị hold hay không.
- **Sau khi hold:** giao một catch-up lesson (M5). Người dùng có thể sửa lệnh, vẫn đặt lệnh, hoặc huỷ; quyết định được ghi vào Journey.
- **Lặp lại:** mỗi lý do hold và bias là một gap ứng với một bài học. Nếu người dùng đã đạt bài đó, Mirror đánh dấu gap là lặp lại ("Bạn đã học bài này nhưng lần này vẫn mắc lại"), và Journey hiển thị trong mục kiến thức cần bổ sung (M7).
- **Mặc định của simulator:** vốn ảo 100.000.000 VND, lô 100 cổ phiếu, danh sách mã giao dịch được nằm trong config.

```mermaid
flowchart TD
    O["Lệnh + dữ kiện đã chọn + lý do"] --> D["Tách lý do viết tự do thành claim"]
    D --> V["Kiểm chứng claim mới<br/>qua agent, ưu tiên cache"]
    V --> B["Gắn tag bias<br/>từ catalog cố định"]
    B --> K{"H1, H2 hoặc H3?"}
    K -- "Có" --> H["Hold + câu hỏi chất vấn"]
    K -- "Không" --> R["Khớp lệnh · Reasoning checked"]
    H --> L["Catch-up lesson (M5)"]
    L --> U{"Người dùng chọn"}
    U -- "Sửa lệnh" --> O
    U -- "Vẫn đặt lệnh" --> J[("Journey (M7)")]
    U -- "Huỷ" --> J
    R --> J
```

## 7. Acceptance criteria

Đây là ngưỡng tối thiểu có thể kiểm thử. Mỗi file feature sẽ mở rộng thành các test case chi tiết.

| ID | Acceptance criteria |
| --- | --- |
| M1 | Chạy với bất kỳ text nào, không có danh sách ticker cố định. Mọi evidence được hiển thị có link, ngày đăng hoặc "không rõ ngày", và excerpt lấy nguyên văn từ trang đã fetch. Hiển thị progress trực tiếp cho từng claim. Text nêu tên tổ chức huy động tiền có license check |
| M2 | Chạy với bất kỳ mã cổ phiếu 3 ký tự nào. Bộ câu hỏi chuẩn gồm: công bố thông tin mới nhất, kết quả kinh doanh mới nhất, sự kiện doanh nghiệp, cảnh báo từ sở giao dịch và tin đồn đang lan truyền. Verdict của mỗi finding lấy từ rule ở mục 4.3. Mọi tin đồn được hiển thị đều có verdict. Report có "Các thông tin chính đã có nguồn chưa?" và "Nên kiểm tra thêm". Không có khuyến nghị mua/bán ở bất kỳ đâu |
| M3 | Mọi đoạn text được dán đều có kết quả fraud check, kể cả khi không tìm thấy nguồn và khi không có LLM nào dùng được. Các dấu hiệu: cam kết lợi nhuận, hối thúc hành động nhanh, nhóm kín, chuyển tiền vào tài khoản cá nhân, mạo danh tổ chức. Mỗi dấu hiệu chỉ tới câu chứa nó. Kết quả từ khoá hiện trên màn hình tiến trình trước mọi verdict |
| M4 | Cùng lý do, cùng mã, cùng chiều lệnh và cùng danh mục cho cùng kết quả khi cache claim còn hạn. Việc hold tuân theo mục 6. Nhãn sau khi kiểm tra là "Reasoning checked" và không xuất hiện từ cấm nào (mục 5.7) |
| M5 | Mỗi bias và lý do hold trong catalog đều ứng với một bài học kèm quiz 3 câu. Bài học mở từ một lệnh cho biết vì sao được giao. Gap lặp lại sau khi đã đạt bài học được gắn cờ |
| M6 | Thay đổi level làm thay đổi phần giải thích trong report, còn verdict và evidence giữ nguyên |
| M7 | Mọi lần kiểm tra và quyết định đều được lưu, kèm tỉ lệ claim có evidence trên mỗi lệnh. So sánh được ít nhất 2 quyết định trên cùng một màn hình. Mục kiến thức cần bổ sung cho biết mỗi bài học liên quan đang ở trạng thái chưa học, đã học hay mắc lại sau khi học |
| M8 | Có tài khoản `judge1`–`judge5` với dữ liệu nạp sẵn và nút reset. User guide 1 trang liệt kê các sample input, và chúng trả kết quả đã ghim ngay lập tức. Hosting luôn chạy, có giới hạn chi phí và số request |
| M9 | 30–50 claim có nhãn ground truth do team viết và commit trước lần chạy đầu tiên, phần lớn về công ty thật. Điểm accuracy x/N được báo cáo trong slide và README kèm recall theo từng loại, confusion matrix và các trường hợp sai |
| S1 (hoãn) | Khi bật, kích hoạt được ít nhất 1 cảnh báo thật theo yêu cầu |
| S2 (hoãn) | Mọi câu trả lời có link tới nguồn mà agent đã kiểm chứng |

## 8. Sản phẩm bàn giao

- [ ] User guide: tối đa 1 trang A4, PDF, gồm link sản phẩm, 5 tài khoản giám khảo và các sample input
- [ ] File `.zip` source code kèm README gồm:
  - cách chạy, công nghệ sử dụng, tài sản có sẵn từ trước và thư viện open-source
  - các công cụ AI đã dùng, search API và danh sách domain
  - nguồn dữ liệu và cơ sở pháp lý để sử dụng chúng
  - các công tắc chỉ dành cho vận hành (mục 5.5)
- [ ] Slide: tối đa 10 trang, PDF (không sửa được sau khi nộp)
- [ ] Video: tối đa 3 phút, MP4, quay sản phẩm thật đang chạy
- [ ] Sản phẩm chạy ổn định trong suốt quá trình chấm

## 9. Các quyết định còn mở

Các lựa chọn công nghệ (stack, LLM, search, nguồn giá, hosting) đã được chốt và ghi trong [ARCHITECTURE.md](ARCHITECTURE.md). Các hạng mục hạ tầng còn cần xác nhận cũng được liệt kê ở đó.

| Quyết định | Lựa chọn | Người phụ trách |
| --- | --- | --- |
| Phân vai trong team | Một người phụ trách làm toàn bộ với nhiều coding agent (Claude Code, Codex, Kiro), chạy song song khi cần. Việc được chia cho các agent theo từng mục checklist khi người phụ trách yêu cầu | Người phụ trách |
| Danh sách domain tier 1–2 | – | |

## 10. Thuật ngữ

| Thuật ngữ | Ý nghĩa |
| --- | --- |
| Claim | Một phát biểu đơn lẻ, kiểm chứng được, tách ra từ input |
| Fact / Opinion / Forecast | Nhãn của claim. Chỉ Fact được kiểm chứng |
| Verdict | Confirmed, Refuted, Conflicting hoặc Not enough evidence, quyết định bởi rule ở mục 4.3 |
| Source tier | Mức độ tin cậy (1–3) theo danh sách domain do team chọn, hiển thị cho người dùng dưới dạng loại nguồn |
| Independent sources | Các nguồn không trích dẫn cùng một nguồn gốc |
| Decision Mirror | Bước kiểm chứng lý do của lệnh mô phỏng trước khi lệnh được khớp |
| Hold | Mirror tạm dừng lệnh và yêu cầu người dùng xem lại; người dùng vẫn có thể tiếp tục |
| Catch-up lesson | Bài học ngắn kèm quiz 3 câu nhắm đúng lỗ hổng Mirror vừa phát hiện |
| Gap | Một lý do hold hoặc bias trên lệnh, ứng với một bài học. Gọi là lặp lại khi xuất hiện sau khi người dùng đã đạt bài đó |
| License check | Fact ngầm được thêm vào text được dán: tổ chức được nêu tên có giấy phép của Ủy ban Chứng khoán Nhà nước |
| Reasoning checked | Nhãn hiển thị khi Mirror thấy các lý do đã có nguồn. Không phải là khuyến nghị |
| Journey | Lịch sử các lần kiểm tra và quyết định đã lưu của người dùng |
| Credit pool | Một provider LLM hoặc search cộng một credential, có hạn mức chi tiêu cứng |
