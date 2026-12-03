# refina — SPEC MVP

**Trạng thái: Phạm vi đã chốt để triển khai; không có nghĩa tính năng đã hoàn thành.** Bản chuẩn tiếng Anh: SPEC-en.md. File này là bản tiếng Việt được cập nhật đồng bộ.

## 1. Sản phẩm và giá trị người dùng

refina giúp người trưởng thành nói tiếng Việt mới tìm hiểu đầu tư học cách ra quyết định bằng tiền ảo và xem bằng chứng công khai đằng sau thông tin đầu tư. Chủ đề chính: Trợ lý AI; năng lực hỗ trợ: Chống lừa đảo.

Nhóm đầu tiên là người mới đã có câu hỏi cụ thể hoặc ý định tìm hiểu đầu tư. App độc lập không thể mặc định người đang tin một tin độc quyền sẽ chủ động kiểm chứng. Quá tự tin và sức hấp dẫn của độc quyền là giả thuyết sản phẩm, không phải chẩn đoán hoặc số liệu về nạn nhân. Không tuyên bố app đọc chat bên ngoài, ngăn mất tiền thật hoặc chứng minh người dùng sẵn sàng đầu tư.

Trang chủ có hai hành động nổi bật ngang nhau và độc lập:

- **“Thử trước khi đầu tư”**: một lộ trình học ngắn. Khoảng mười bài hư cấu soạn sẵn cho người mới, chia ba chặng đi từ đọc thông tin tới đặt một lệnh trọn vẹn trên doanh nghiệp bịa đặt, sau đó là thư viện sự kiện có thật trong quá khứ của doanh nghiệp niêm yết, có nguồn dẫn và giá lịch sử chính thức, đã được duyệt, nơi người dùng tập đặt một lệnh như thật. Ở mỗi tình huống, người dùng quyết định bằng tiền ảo, xem hệ quả, có thể nhận phản chiếu AI về lý do, rồi đọc bài học do AI viết cho đúng lựa chọn và lý do đó từ ghi chú soạn sẵn, và trả lời một quiz ngắn do code chấm. Mức nắm bài theo từng chủ đề quyết định gợi ý tiếp theo và phần lệnh người dùng tự đặt trong sự kiện thật; code nhận ra thói quen ra quyết định gần đây từ chính các lựa chọn của người dùng; sau các bài soạn sẵn, AI viết thêm tình huống hư cấu mới cho những chủ đề người dùng còn đang học.
- **“Kiểm tra thông tin”**: dán text, xem dữ kiện có bằng chứng, điều chưa biết, dự đoán và nguồn. Không cần học hoặc mô phỏng trước.

Hai luồng phục vụ một hành trình nhưng không phụ thuộc nhau. Luồng thứ nhất dạy người mới cách thông tin và quyết định đầu tư vận hành. Luồng thứ hai là công cụ tra cứu cho người đã học cơ bản nhưng chưa đủ tự tin hoặc kinh nghiệm tìm bằng chứng cho một tin; bài học dẫn sang luồng này bằng nút “Tự kiểm tra một tin thật”, và report dẫn ngược về thực hành.

Người dùng bắt đầu ở chế độ khách, không cần thông tin cá nhân. Đăng nhập Google là tùy chọn và chỉ để giữ tiến độ học giữa các lần dùng và thiết bị. Đây là bản demo dự thi: không thu thập dữ liệu cá nhân thật ngoài định danh tài khoản Google, nói rõ dữ liệu nào được lưu, cho xuất và xoá dữ liệu, và xoá toàn bộ kho tài khoản khi demo kết thúc.

Thực hành thành công khi nhận ra một giả định/hệ quả, trả lời đúng câu hỏi quiz của chủ đề sau bài học và áp dụng ý đó ở tình huống sau. Kiểm chứng thành công khi giảm công xem nguồn và hiểu điều đã/chưa được xác lập. Lãi, tự tin, số giao dịch và mở app mỗi ngày không phải thước đo thành công.

## 2. Ranh giới phạm vi

| Bắt buộc | Không làm trong bản này |
| --- | --- |
| Trang chủ ưu tiên desktop (hai hành động, giới thiệu, hướng dẫn sử dụng, cách kiểm tra hoạt động, trợ giúp) và hai luồng độc lập; dùng ở chế độ khách không cần đăng nhập; đăng nhập Google tùy chọn để giữ tiến độ | Tài khoản email/mật khẩu hoặc link qua email, phân quyền, hồ sơ, tính năng mạng xã hội, bắt đăng nhập trước bất kỳ hoạt động nào |
| Khoảng mười bài hư cấu soạn sẵn chia ba chặng, một số là sự kiện hư cấu có chuỗi giá bịa đặt và dùng cùng màn hình đặt lệnh như sự kiện thật; từ điển thuật ngữ cho người mới và hướng dẫn thao tác không bắt buộc, mở lại được; lý do viết tùy chọn và phản chiếu AI; tình huống hư cấu do AI viết cho các chủ đề còn đang học, có code kiểm tra | Sàn mô phỏng đầy đủ (ngoài lệnh đơn giản hoá của sự kiện thật, F10), vị thế qua nhiều sự kiện, giá realtime hoặc trong phiên, theo dõi danh mục |
| Thư viện sự kiện có thật trong quá khứ đã duyệt, có nguồn dẫn, giá chính thức từng phiên của sàn và mô phỏng đặt lệnh đơn giản hoá | Tìm sự kiện mới lúc chạy, AI tự viết dữ kiện về doanh nghiệp thật, dự báo giá, lệnh thật |
| Bài học AI cho từng tình huống từ ghi chú chủ đề soạn sẵn; quiz từ ngân hàng câu hỏi soạn sẵn do code chấm; mức nắm bài theo chủ đề, mức lệnh, thói quen ra quyết định và gợi ý tiếp theo do code chọn | LLM chấm đáp án, bài kiểm tra xếp trình độ, điểm số trình bày như mức sẵn sàng, gắn nhãn con người, giáo trình dài, tình huống do AI viết về doanh nghiệp thật |
| Text; tìm web giới hạn; đọc nguồn trong allowlist dạng HTML hoặc PDF có text | Chỉ nhập URL, upload ảnh, fetch URL tùy ý, browser automation, OCR PDF scan và PDF ngoài allowlist |
| Trích nguyên văn, nguồn gốc trực tiếp và trạng thái chưa rõ/chưa hoàn tất | Hồ sơ ticker, nghiên cứu doanh nghiệp rộng và truy cập tin mật |
| Một LLM đủ điều kiện nhận text người dùng và một search provider | Đa provider/failover hoặc agent tự chọn tool tùy ý |
| Kết quả kiểm tra riêng theo phiên; tiến độ khách và tài khoản có xuất và xoá; giới hạn chi phí, phục hồi lỗi | Lưu text dán để kiểm tra, chia sẻ hoặc bán dữ liệu người dùng, alerts và theo dõi |
| Public deployment hoạt động, đánh giá tập trung và đủ bộ nộp | Dự báo lợi nhuận, khuyến nghị mua/bán, điểm sẵn sàng đầu tư hoặc kết luận một người lừa đảo |

## 3. Màn hình và tương tác

### 3.1 Trang chủ

Hai hành động trên, mô tả ngắn và dòng “Trải nghiệm học tập bằng tiền ảo; không có giao dịch thật.” Không bắt onboarding, kiểm tra kiến thức hoặc đăng nhập; hướng dẫn cho người mới và từ điển thuật ngữ (§3.2) là trợ giúp tùy chọn. Đến hoạt động hữu ích mà không nhập thông tin cá nhân. Thanh trên cùng có “Đăng nhập bằng Google” như một lựa chọn để giữ tiến độ; không bao giờ chặn hành động nào. Bên dưới hai hành động, trang chủ giới thiệu vấn đề, giải pháp và mục tiêu, hướng dẫn từng bước cho cả hai luồng, giải thích cách kiểm tra hoạt động và kết thúc bằng phần trợ giúp hỏi–đáp; thanh trên cùng có liên kết tới phần hướng dẫn và trợ giúp. Không phần nào bắt buộc trước một hành động, và không nêu số liệu thống kê nào thiếu nguồn trích dẫn. Câu miễn trừ (§7) hiện ở trang chủ và cuối màn thực hành, màn kết quả. Giao diện thiết kế ưu tiên desktop và vẫn dùng được từ chiều rộng 360 px trên Chrome và Safari di động hiện hành.

### 3.2 Lộ trình học và thực hành

**Lộ trình.** Hành động thực hành mở lộ trình học: khoảng mười bài hư cấu soạn sẵn theo thứ tự cố định, mỗi bài một chủ đề chính, chia ba chặng (đọc thông tin; giá và lệnh; một lượt trọn vẹn). Mỗi bài là một tình huống hoặc một sự kiện hư cấu: doanh nghiệp, mã cổ phiếu và chuỗi giá bịa đặt, gắn nhãn hư cấu, thực hành trên cùng màn hình và cùng quy tắc lệnh như sự kiện thật. Mỗi bài thêm đúng một điều mà sự kiện thật dùng tới, để khi tới đó người dùng đã tập qua mọi phần màn hình và thuật ngữ. Sau đó là thư viện sự kiện có thật trong quá khứ, rồi đến tình huống luyện thêm viết cho người dùng (bên dưới). Không khoá mục nào. Code đánh dấu một mục gợi ý: bài đầu tiên chưa làm, sau đó là sự kiện thật thuộc các chủ đề người dùng còn đang học và hợp với thói quen gần đây, ưu tiên sự kiện cơ bản khi form lệnh còn ở mức đơn giản, rồi đến luyện thêm cho một chủ đề còn đang học (F9). Tiến độ hiện đã làm hay chưa, nhãn mức nắm bài theo từng chủ đề, mức lệnh hiện tại và thói quen ra quyết định gần đây nếu có, mô tả bằng chính các lựa chọn của người dùng (“Trong 5 lần gần đây, bạn mua 2 lần ngay sau phiên giá tăng mạnh.”), không bao giờ là nhãn gắn cho con người.

**Trợ giúp cho người mới.** Mọi thuật ngữ thị trường app hiển thị (như cổ phiếu, mã, phiên, giá tham chiếu, trần, sàn, giá mở cửa, giá đóng cửa, lô, bước giá, LO, ATO, ATC, T+2, phí, thuế, nguồn gốc, báo chí, biểu đồ giá, chỉ số thị trường) đều mở được một lời giải thích ngắn soạn sẵn, ở bất cứ nơi nào xuất hiện trên màn bài học, thực hành, sự kiện và kiểm tra; một từ điển liệt kê tất cả. Phần hướng dẫn trước hết chỉ qua các vùng của màn lộ trình, rồi dẫn người dùng làm một sự kiện có thật: nguồn, biểu đồ giá, quyết định, lệnh và quy trình từ quyết định tới kết quả, phí và thuế, phản hồi, bài học và quiz, giải thích từng khái niệm trên đường đi. Nó được gợi ý cho khách chưa hoàn thành bài nào, không bao giờ chặn hành động, đóng được ở bất kỳ bước nào và mở lại được bất kỳ lúc nào, đúng bước người dùng đang ở. Toàn bộ là chữ soạn sẵn giải thích cách mọi thứ hoạt động; không bao giờ nói nên mua, bán hay chọn gì (F1).

**Một tình huống hư cấu:**

1. Mở tình huống hư cấu có nhãn, không cần ticker hoặc tự dán tin.
2. Chọn ngân sách ảo; mặc định 2.000.000 VND, cấu hình được. Preset 500.000, 2.000.000, 5.000.000; tự nhập VND nguyên trong giới hạn cấu hình (mặc định 100.000 đến 100.000.000).
3. Chọn một: **chờ** (“Chờ thêm thông tin”), **không tham gia** (“Không tham gia”) hoặc **phân bổ**. Preset 25%/100% ngân sách; tự nhập VND nguyên từ 1 đến ngân sách. Chờ và không tham gia nghĩa là phân bổ 0. Không tạo lệnh thật.
4. Hiện ngay cả hệ quả thuận lợi và bất lợi. Mỗi tình huống tự định nghĩa biến động giả định; mặc định +10%/-20%, chỉ áp trên phần phân bổ. Không gắn xác suất hoặc coi là dự báo. Tiền chưa phân bổ giữ nguyên trong bài tập.
5. Hỏi tùy chọn “Điều gì khiến bạn chọn vậy?” bằng lý do có sẵn hoặc tự viết tối đa 1.000 ký tự. Chọn preset là đủ; không bắt gõ hoặc chấm tự tin. Hệ quả hữu ích xuất hiện trước bước này.
6. Lý do có sẵn được chọn trong tình huống hoặc sự kiện soạn sẵn được trả lời bằng phản chiếu soạn riêng cho lý do đó, sau một câu cố định về lựa chọn, không dùng AI. Xin đồng ý xử lý AI một lần mỗi phiên trang, ngay trước yêu cầu AI đầu tiên. Có đồng ý thì, với lý do tự viết (hoặc lý do của tình huống do AI viết), trả một phản chiếu ngắn và một câu hỏi gắn với một đoạn trong lý do đó; LLM trả đoạn đó và code chỉ nhận khi nó là chuỗi con nguyên văn của lý do. Nếu không, hoặc không đồng ý, hiện phản chiếu soạn sẵn cho tình huống và lựa chọn đó. Không bịa động cơ, gắn nhãn “bạn FOMO”, khuyên mua/bán hoặc tán thành. Không tìm web về doanh nghiệp hư cấu.
7. Mở bài học và quiz (bên dưới), đổi phân bổ, quay lại lộ trình hoặc về trang chủ.

**Sự kiện hư cấu** theo đúng các bước của sự kiện thật bên dưới trên dữ liệu bịa đặt: bối cảnh dẫn nguồn bịa đặt, đánh dấu nguồn gốc hoặc báo chí, không có liên kết; chuỗi giá được soạn sẵn và tuân cùng quy tắc phiên; mọi màn hình mang nhãn hư cấu (§7) thay cho nhãn sự kiện thật. Mỗi sự kiện hư cấu mở với form lệnh mà bài đó dạy (chỉ quan sát, đơn giản, giới hạn hoặc đầy đủ), người dùng nâng lên được (F10).

**Một sự kiện thật** đi theo cùng các bước, khác ở chỗ (F10): màn hình nêu tên doanh nghiệp thật, mã và sàn, chỉ hiện những gì đã công khai vào hoặc trước ngày quyết định, mỗi câu kèm nguồn dẫn và trích nguyên văn, cùng giá đóng cửa hằng ngày tới ngày đó. Quyết định là một lệnh như thật bằng tiền ảo cho phiên kế tiếp: mua (số cổ phiếu theo lô chẵn, giá giới hạn nằm trong biên độ của phiên và đúng bước giá, hoặc lệnh mua giá mở cửa), chờ thêm hoặc không tham gia. Lệnh khớp hay không theo giá mở cửa, cao nhất và thấp nhất thật của phiên đó; sau khi khớp, người dùng chọn lúc bán, không sớm hơn ngày cổ phiếu về tài khoản, bằng lệnh giá đóng cửa hoặc lệnh giới hạn. Kết quả hiện giá khớp, phí môi giới minh hoạ và thuế bán, tiền cuối cùng và lãi hoặc lỗ, biểu đồ giá đầy đủ, chỉ số thị trường cùng các phiên khi có, và diễn biến sau đó có nguồn, ghi rõ là quá khứ, không phải dự báo, và là mô phỏng đơn giản hoá. Nội dung và giá của sự kiện được chuẩn bị và duyệt trước khi phát hành; lúc chạy không sinh hoặc tìm thêm gì về doanh nghiệp thật.

**Lệnh lớn dần theo người học** (F10). Người mới chỉ cần nhập số tiền: app mua số lô chẵn mà số tiền đó đủ trả ở giá mở cửa, bán ở giá đóng cửa phiên cuối, và nói rõ điều đó. Khi quiz cho thấy người dùng đã nắm lô, bước giá và biên độ giá, form thêm số cổ phiếu và giá giới hạn; khi đã nắm phí, thuế và ngày cổ phiếu về tài khoản, form thêm phiên bán và lệnh bán. Người dùng có thể mở form đầy đủ bất cứ lúc nào. Lần đầu một khái niệm xuất hiện, một thẻ ngắn giải thích nó kèm một câu hỏi tự kiểm tra không tính vào mức nắm bài; mỗi thuật ngữ về lệnh có giải thích ngắn khi rê chuột hoặc chạm.

**Bài học và quiz.** Sau phần hệ quả, người dùng có thể mở bài học. Có đồng ý xử lý AI thì AI viết một bài học ngắn từ các ý chính soạn sẵn của chủ đề, tình huống, lựa chọn và lý do (nếu có) của người dùng; mỗi phần phải dẫn các ý chính đã dùng và code loại mọi nội dung khác, ghi “Nội dung do AI viết từ ghi chú bài học có sẵn.” Không đồng ý hoặc có lỗi thì hiện bài học soạn sẵn. Bên dưới là ba câu hỏi từ ngân hàng câu hỏi soạn sẵn; code chấm, hiện giải thích soạn sẵn và cập nhật mức nắm bài của chủ đề (chưa học, đang học, đã nắm). Không có tổng điểm, xếp loại hay mức sẵn sàng. Bài học có nút “Tự kiểm tra một tin thật” mở luồng kiểm tra text.

**Tình huống luyện thêm viết cho người dùng** (F11). Sau các bài soạn sẵn, người dùng có thể yêu cầu một tình huống hư cấu mới, và lộ trình gợi ý luyện thêm cho một chủ đề của các tình huống soạn sẵn còn đang học (chủ đề được dạy bằng sự kiện thì luyện trên sự kiện). Code chọn chủ đề, thói quen gần đây của người dùng nếu có, và mọi cái tên từ một danh sách tên đặt ra; AI viết tình huống, lý do và phản chiếu từ các ý chính soạn sẵn của chủ đề và ghi chú soạn sẵn của thói quen, không bao giờ từ lý do người dùng đã viết. Code loại output có tên ngoài danh sách đã cho, chuỗi giống mã cổ phiếu, link hoặc thông tin liên hệ, doanh nghiệp thật hoặc lời khuyến nghị; mức biến động do code đặt. Tình huống mang nhãn tình huống do AI viết (§7), cần đồng ý xử lý AI, được thực hành, có bài học và quiz như bài soạn sẵn, và được lưu như tiến độ. Nếu không tạo được hoặc bị loại, app đề nghị phần ôn lại soạn sẵn của chủ đề đó.

Code tính: giá trị phần phân bổ = phân bổ × (1 + biến động); tổng sau biến động = ngân sách + phân bổ × biến động. Với sự kiện thật, dùng mô phỏng lệnh của F10: giá khớp từ giá các phiên, phí và thuế theo từng lệnh, mỗi khoản làm tròn nửa lên. Mọi số tiền là VND nguyên; tính bằng số thập phân chính xác và chỉ làm tròn nửa lên về VND nguyên khi hiển thị và trả response. Trình duyệt tính để hiện ngay; `POST /api/practice` tính lại và kết quả server là chuẩn. Ngân sách dương; phân bổ từ 0 đến ngân sách; lệnh của sự kiện phải theo lô chẵn, giá hợp lệ và không vượt quá tiền mặt. Chờ/không tham gia dùng phân bổ 0 và nói rõ không có khoản tiếp xúc mô phỏng.

Tình huống A: nhóm hư cấu nói về sự kiện doanh nghiệp chưa công bố, quyền biết trước và lợi nhuận chắc chắn. Tình huống B: bối cảnh hư cấu khác có sự kiện được dẫn nguồn nhưng dự đoán giá thiếu căn cứ; không lặp nguyên đáp án. Các bài hư cấu sau, là tình huống hoặc sự kiện hư cấu, mỗi bài thêm một chủ đề mới. Evidence biên soạn có nhãn hư cấu, không trình bày là tin tìm được trên web. Có nguồn không chứng minh lợi nhuận.

Mất AI vẫn tính được, có phản hồi và bài học soạn sẵn, ghi “Phản hồi từ tình huống có sẵn; AI tạm thời không khả dụng.” Không đồng ý xử lý AI thì phản hồi soạn sẵn ghi “Phản hồi từ tình huống có sẵn.” Không gọi trường hợp nào là yêu cầu AI live.

### 3.3 Kiểm tra text

1. Nhận 20–3.000 ký tự sau trim; từ chối quá dài, không cắt ngầm. Chỉ có URL thì báo “Hãy dán nội dung tin cần kiểm tra; bản này chưa đọc link trực tiếp.” Hỗ trợ đầu vào tiếng Việt; ngôn ngữ khác nhận thông báo ngoài phạm vi. Nêu phạm vi trước khi gửi.
2. Xin đồng ý xử lý AI ngắn gọn trước lần gọi ngoài đầu tiên, không chặn thực hành cục bộ. Chưa đồng ý thì không gửi text ra ngoài.
3. Tiến trình trung thực: phân tích, tìm nguồn công khai, đọc bằng chứng, tạo kết quả. Gửi đi sẽ bắt đầu một lượt chạy có giới hạn trên server và trả về ngay; trang hỏi lại trạng thái và chỉ hiện bước mà server báo. Cấm timer giả. Lượt chạy vẫn tiếp tục khi người dùng đóng trang, khoá màn hình hoặc mất mạng; quay lại thì tiếp tục theo dõi. Chặn gửi lặp; mỗi phiên chỉ một lượt kiểm tra đang chạy.
4. Tóm tắt dễ hiểu, kết quả từng claim, ý kiến/dự đoán, đoạn thuyết phục, thời điểm và phạm vi. Mở evidence dưới từng claim. Không có Fact kiểm tra được thì report nói rõ và vẫn hiện ý kiến, dự đoán, dấu hiệu. Không bắt trả lời phản chiếu để xem kết quả.
5. Cho mở nguồn, kiểm tra lại (lượt mới; cũng là cách thử lại khi chưa hoàn tất), tùy chọn thực hành hoặc kết thúc. Không tự theo dõi tương lai.

## 4. Contract bằng chứng và điều chưa chắc

### 4.1 Tách claim và giới hạn

LLM tách phát biểu đơn lẻ có đoạn gốc chính xác, loại Fact/Opinion/Forecast, thực thể, thời điểm và điều kiện. Giữ phân biệt kế hoạch, phê duyệt, hoàn thành và thông tin được cho là. Phê duyệt hiện hữu là Fact dù hoàn tất tương lai. Dự đoán giá vẫn là Forecast khi sự kiện được xác nhận.

Tách tối đa 8 claim (config); dài hơn thì cắt và ghi chú rõ. Kiểm tra tối đa hai Fact mỗi lượt, do code chọn: ưu tiên Fact được đánh dấu là trung tâm của điều tin nhắn yêu cầu người đọc làm, sau đó theo thứ tự xuất hiện. Claim dư hiện “Chưa kiểm tra: đã đạt giới hạn”, không được gộp vào kết luận toàn tin. Mặc định một truy vấn nhắm nguồn cho mỗi Fact, năm kết quả mỗi truy vấn, tổng ba tài liệu fetch (trang HTML hoặc PDF có text) và 90 giây đầu cuối. Giới hạn/domain ở config. Không suy từ phần hẹp đã kiểm tra ra kết luận rộng.

Search chỉ nhận từ khóa thực thể/sự kiện cần thiết, không nhận nguyên lời nhắn riêng, thông tin tài khoản hoặc lý do. Text và claim dẫn xuất chỉ tới provider cấu hình `trains_on_input: false`. Không có provider hoạt động thì báo AI không khả dụng; không ngầm chuyển sang pool cho phép huấn luyện.

### 4.2 Điều kiện bằng chứng

MVP chỉ dùng hồ sơ gốc trực tiếp trên danh sách nguồn được hỗ trợ làm bằng chứng quyết định. Mỗi mục allowlist khai báo domain và phạm vi thẩm quyền (cơ quan quản lý, sở giao dịch, tổ chức lưu ký chứng khoán hoặc một doanh nghiệp cụ thể); nguồn chỉ tính cho thực thể trong phạm vi đó, và website doanh nghiệp chỉ tính khi config có ánh xạ thực thể–domain. Báo chí là ngữ cảnh, không tự tạo Confirmed/Refuted. Hiển thị giới hạn ở đầu vào và kết quả.

Nguồn phải có thẩm quyền với đúng thực thể, sự kiện, thời gian và phát biểu. Công bố doanh nghiệp không xác nhận lợi nhuận tương lai, người chuyển tin hoặc quyền biết trước. Sự kiện cũ tương tự, thiếu công bố hoặc search thất bại không phải bằng chứng bác bỏ. Không xác định được thời điểm cho claim nhạy theo thời gian thì không tính quyết định.

Fetch nội dung và đánh số câu. LLM chọn ID và Supports/Refutes/Unrelated. Code kiểm tra ID, lấy trích đoạn nguyên văn và tính verdict. Snippet search, văn bản sinh và trang chưa đọc không phải bằng chứng đã fetch. Với domain trong allowlist mà trang không đọc được nếu không chạy JavaScript, toàn văn trang do search provider trả cho đúng URL kết quả có thể thay cho fetch trực tiếp, khi được cấu hình cho domain đó; nội dung này được đọc và kiểm tra như trang đã fetch. Domain không đọc được bằng cả hai cách thì không được hỗ trợ và được ghi rõ. Nhiều bài cùng gốc không tạo nguồn độc lập. Hồ sơ bị thay thế vẫn là ngữ cảnh có giải thích; không âm thầm chọn phiên bản thuận tiện.

Chỉ lưu trích đoạn ngắn, URL công khai, nguồn, ngày công bố/sự kiện nếu có và thời gian đọc. Toàn văn chỉ tồn tại lúc xử lý. Thiếu ngày phải có nhãn. Nêu ngữ cảnh mâu thuẫn quan trọng, kể cả báo chí liên quan trái công bố phủ nhận, nhưng không coi bài chưa xác minh là chứng minh sự thật.

### 4.3 Thứ tự verdict từng Fact

Áp dụng cho bằng chứng gốc đủ điều kiện cùng phạm vi, sau khi xử lý hồ sơ rõ ràng đã bị thay thế:

| Thứ tự | Điều kiện | Verdict / nhãn |
| --- | --- | --- |
| 1 | Có cả ủng hộ và phủ định trực tiếp | Conflicting / Các nguồn mâu thuẫn |
| 2 | Chỉ có phủ định trực tiếp | Refuted / Bị bác bỏ |
| 3 | Chỉ có ủng hộ trực tiếp | Confirmed / Đã xác nhận |
| 4 | Còn lại | Not enough evidence / Chưa đủ bằng chứng |

Opinion/Forecast không có verdict đúng/sai. Trang lỗi/timeout không có stance. Verdict chỉ cho phát biểu cụ thể, không cho toàn tin hoặc mức an toàn của hành động.

### 4.4 Phạm vi tách khỏi verdict

Report có `coverage`: complete, partial hoặc unavailable; cùng giới hạn cụ thể: nguồn không đọc được, timeout, đạt cap, không có kết quả liên quan, ngoài phạm vi. Complete chỉ nghĩa quy trình giới hạn đã hoàn tất, không phải đã tìm khắp web.

Status là `done` khi coverage complete, ngược lại là `incomplete`. Tool lỗi thì tổng trạng thái incomplete dù một claim đã có căn cứ. Không nói bằng chứng không tồn tại khi tìm chưa xong. Gửi lại cùng text đã chuẩn hóa trong cùng phiên thì trả snapshot cũ với nhãn cache và thời điểm kiểm tra gốc; chỉ kiểm tra lại chủ động mới chạy lượt mới. Recheck tạo snapshot mới, giữ bản theo thời điểm cũ cho tới reset/hết hạn.

### 4.5 Tin rò rỉ và dấu hiệu thuyết phục

Tách sự kiện được đồn, lời hứa biết trước, lợi nhuận tương lai và yêu cầu hành động. Không có công bố không bác bỏ sự kiện. Hiện “Chưa có đủ bằng chứng công khai để xác nhận hoặc bác bỏ thông tin này tại thời điểm kiểm tra.”

Loại dấu hiệu cố định: độc quyền, bí mật, hối thúc, cam kết, tự nhận thẩm quyền và yêu cầu thanh toán. Chỉ hiện khi có đoạn gốc và đúng ngữ cảnh; LLM đề xuất đoạn và loại, code chỉ giữ khi đoạn là chuỗi con nguyên văn của đầu vào và loại nằm trong danh sách. Báo chí trung lập hoặc trích để phản bác lời hứa không bị coi là tán thành. Dấu hiệu không quyết định verdict và không chứng minh người gửi lừa đảo. Không cần điểm rủi ro tổng hợp.

Cho câu hỏi tùy chọn về hệ quả nếu tin sai. Không xin tài liệu mật, danh tính hoặc quyền vào nhóm riêng. Sự kiện được xác nhận sau không xác thực người gửi, quyền biết trước hoặc lợi nhuận đã hứa.

## 5. API và dữ liệu tối thiểu

| Endpoint | Contract |
| --- | --- |
| GET /healthz | Chỉ sức khỏe dịch vụ/lưu trữ; không gọi ngoài hoặc tiêu credit |
| GET /api/scenarios | Các bài hư cấu, lựa chọn, giả định, preset và cấu hình cho client; không secrets |
| GET /api/events, GET /api/events/{id} | Danh sách gồm các sự kiện thật đã duyệt; đọc từng mục cũng phục vụ sự kiện hư cấu của lộ trình. Bối cảnh, nguồn, giá các phiên, quy tắc giao dịch, phí, kết cục |
| GET /api/path | Tham số ai_consent tuỳ chọn cho mục gợi ý; các mục lộ trình với tiến độ, mức nắm bài theo chủ đề, mức lệnh, thói quen đang có và mục gợi ý cho phiên khách hoặc tài khoản này |
| POST /api/generated-scenarios, GET /api/generated-scenarios/{id} | topic_id tuỳ chọn và ai_consent, có Idempotency-Key; một tình huống hư cấu đã qua kiểm tra, thuộc phiên khách hoặc tài khoản này, hoặc phản hồi rõ là không tạo được |
| POST /api/practice | scenario_id (hư cấu, do AI viết hoặc sự kiện), choice, virtual_budget_vnd, allocation_vnd (hư cấu) hoặc order (sự kiện: số cổ phiếu, lệnh mua, lệnh bán tuỳ chọn), reason, ai_consent; có Idempotency-Key; server tính và trả hệ quả, phản chiếu, `reflection_mode: ai/curated/none` (`none` khi không có lý do) |
| POST /api/lessons | Các trường của practice cùng ai_consent; có Idempotency-Key; trả bài học, `lesson_mode: ai/authored` và câu hỏi quiz không kèm đáp án; ghi nhận tình huống đã làm |
| GET /api/lessons, GET /api/lessons/{id} | Chỉ bài học đã lưu của phiên khách hoặc tài khoản này |
| POST /api/quiz-answers | lesson_id và câu trả lời; có Idempotency-Key; trả đúng/sai, giải thích soạn sẵn và mức nắm bài mới |
| GET /api/auth/google/start, GET /api/auth/google/callback, POST /api/auth/sign-out | Đăng nhập Google tùy chọn (OpenID Connect, PKCE, chỉ scope `openid`) và đăng xuất |
| GET /api/me, PUT /api/me/settings, GET /api/me/export, DELETE /api/me | Trạng thái đăng nhập, đồng ý lưu lý do, xuất toàn bộ dữ liệu tài khoản, xoá tài khoản |
| POST /api/reviews | text, ai_consent; có Idempotency-Key; bắt đầu lượt chạy có giới hạn và trả report ID ngay (202), hoặc lỗi rõ validation/quota/busy |
| GET /api/reviews/{id} | Chỉ thuộc phiên hiện tại: bước đang chạy khi chưa xong, sau đó là snapshot đã lưu hoặc lỗi có cấu trúc |
| POST /api/reviews/{id}/recheck | Text gốc, ai_consent và Idempotency-Key; bắt đầu lượt mới theo cùng budget; ID mới liên kết bản trước |
| DELETE /api/session | Xoá snapshot riêng và tiến độ khách của phiên, reset trạng thái thực hành cục bộ |

Phiên ngẫu nhiên do server cấp, cookie HttpOnly/Secure/SameSite. Phiên khách không có danh tính. Đăng nhập gắn một phiên mới với tài khoản chỉ được nhận diện bằng hash có khoá của định danh Google (subject); không lưu email, tên, ảnh hoặc token Google.

Tiến độ (tình huống đã làm, lựa chọn, bài học, câu trả lời quiz, mức nắm bài) được giữ cho phiên khách trong thời hạn phiên, và cho tài khoản tới khi xoá hoặc sau một khoảng cấu hình không đăng nhập; toàn bộ kho tài khoản bị xoá khi demo kết thúc. Lý do chỉ được lưu cho người đã đăng nhập và đã bật đồng ý lưu lý do riêng, và bị xoá khi tắt. Trước khi đăng nhập, người dùng thấy dữ liệu nào được lưu, để làm gì, trong bao lâu và cách xoá. Text dán để kiểm tra không bao giờ được lưu. Endpoint thay đổi dữ liệu kiểm tra origin. POST response private/no-store. Biết ID cũng không đọc được report phiên khác. Reset đồng thời xoá trạng thái trình duyệt liên quan.

Mọi POST có thể gọi AI hoặc thay đổi tiến độ đều cần key theo phiên và endpoint. Cùng key/payload không gọi provider lần hai; khác payload dùng lại key trả 409. Gửi trùng lúc pending trả trạng thái pending/409 có cấu trúc, không chạy thêm. Phát lại yêu cầu lỗi không ngầm chi thêm; người dùng chủ động thử lại dùng key mới trong budget.

Text dán chỉ giữ trong bộ nhớ trình duyệt khi trang còn mở. Snapshot riêng lưu SHA-256 của text đã chuẩn hóa, không lưu toàn bộ lời nhắn gốc. Recheck gửi lại text gốc và xác nhận consent; server đối chiếu digest với snapshot thuộc phiên. Mất text sau tải lại thì yêu cầu dán lại; text thay đổi tạo review mới, không tự dựng lại từ claim. Reset xoá text trong bộ nhớ. Report có thể giữ các đoạn đầu vào ngắn cần để giải thích claim/signal theo cùng chính sách lưu giữ.

Report gồm id, prior_id nullable, checked_at, status done/incomplete, coverage, source_mode live/cache/sample/curated, summary, checked_sources, limitations, claims, persuasion_signals, cờ consequence_question. Claim gồm id, text, original_span, type, checked, verdict nullable, explanation nullable, key copy của giải thích cố định dùng khi không có giải thích được sinh, key ghi chú tin “nội bộ” (nullable), evidence. Evidence gồm URL, title, thẩm quyền, ngày công bố/sự kiện hoặc unknown, retrieved_at, stance, ID câu và nguyên văn. Signal có type, đoạn gốc và key copy của giải thích cố định. Văn bản cố định được gửi dưới dạng key copy, server không tự viết văn bản. Summary do code ghép từ copy cố định và số đếm; không bao giờ kết luận cho cả tin nhắn. Giải thích claim được sinh sau verdict, nhận verdict làm đầu vào, và phải qua bộ lọc khuyến nghị; không qua thì dùng giải thích cố định cho verdict đó. `source_mode`: `live` lượt mới, `cache` dùng lại snapshot cùng phiên, `sample` snapshot mẫu ghim, `curated` fallback kho tuyển chọn. Provider outage có thể trả busy có cấu trúc không kèm report; UI phân biệt với kết quả đã kiểm tra nhưng chưa rõ.

Fallback kho tài liệu tuyển chọn phải nêu số tài liệu, ngày chụp và phạm vi ở đầu vào/kết quả. Ngoài kho là ngoài phạm vi, không phải sai. Mẫu ghim ghi rõ hư cấu hoặc snapshot thật và thời điểm; không giả làm lượt mới.

## 6. Kiến trúc và vận hành

Python 3.12, FastAPI, một uvicorn worker phục vụ API cùng bản build frontend tĩnh trên một HTTPS origin. SQLite trên ổ bền đã xác minh giữ snapshot riêng, chống gửi lặp, budget chung, tiến độ khách và tài khoản. Không cần Postgres, scheduler, hàng đợi tác vụ hoặc host frontend riêng. Chỉ chọn host sau khi kiểm tra quyền, chi phí, HTTPS, secrets và ổ bền. Lượt kiểm tra thuộc về server, không thuộc HTTP request, nên timeout proxy hoặc client ngắt kết nối không cắt ngang lượt chạy và không bỏ qua đối soát budget hoặc chống gửi lặp; lượt bị gián đoạn do khởi động lại kết thúc bằng lỗi có cấu trúc. Thử một lượt chạy sát deadline, không chỉ health.

Một LLM đủ điều kiện và một search provider qua adapter backend nhỏ; prompt có phiên bản, structured output được validate. Kiểm tra ID model/provider bằng lệnh gọi thật trước khi dựa vào. Không cần sampling parameters. Copy UI tập trung trong một file copy tiếng Việt. Không dùng thương hiệu MoMo.

Keys chỉ trên server. Trước gọi ngoài, giữ chỗ mức dùng tối đa có cấu hình bằng thao tác SQLite nguyên tử; đối soát sau và giữ phần dự phòng thận trọng nếu chưa rõ kết quả. Cap toàn hệ thống/theo phiên, giới hạn đồng thời và IP chống lạm dụng ẩn danh. Mặc định (config): mỗi phiên 10 lượt kiểm tra và 20 phản chiếu AI trong 24 giờ; mỗi IP 60 lượt kiểm tra trong 24 giờ (nhiều người cùng mạng văn phòng hoặc sự kiện dùng chung IP); tối đa 4 lượt kiểm tra chạy cùng lúc, lượt mới chờ tối đa 10 giây để có chỗ; 150 lượt search mỗi ngày; cap chi tiêu theo ngày cho mỗi provider. Có công tắc tắt khẩn cấp phía server, tắt AI và search không cần deploy lại: thực hành chuyển sang phản chiếu soạn sẵn, kiểm tra text trả busy. Bài học AI có quota riêng theo phiên hoặc tài khoản (mặc định 20 trong 24 giờ) và chuyển sang bài soạn sẵn khi hết. Tình huống do AI viết có quota riêng theo phiên hoặc tài khoản (mặc định 10 trong 24 giờ); khi hết, app đề nghị phần ôn lại soạn sẵn. Không thêm dịch vụ tính phí, thẻ hoặc chi ngoài credit khi chưa được chủ dự án cho phép. Trial ẩn danh không loại bỏ kiểm soát chi phí.

Đăng nhập Google chạy hoàn toàn ở server: authorization code với PKCE, `state` và `nonce`; kiểm chữ ký, issuer, audience và hạn của ID token; client secret chỉ nằm trong môi trường server. Số lần đăng nhập bị giới hạn theo IP. Giá lịch sử của sự kiện thật được lấy một lần bằng công cụ phát triển và lưu cùng nội dung sự kiện; app lúc chạy không gọi nhà cung cấp giá nào.

Chỉ fetch nguồn HTTPS trong allowlist từ search. Kiểm tra IP công khai và từng redirect, chặn credentials/cổng lạ, kiểm tra DNS/địa chỉ, giới hạn kích thước/thời gian; chặn private/link-local/loopback. PDF có text từ nguồn allowlist được đọc trong giới hạn trang và dung lượng (mặc định 20 trang, 10 MB); PDF không có lớp text được ghi là không đọc được, không phải bằng chứng. Không fetch URL tùy ý được dán. Nội dung nguồn là dữ liệu không tin cậy, không phải chỉ thị tool; escape nội dung hiển thị. Không hiển thị HTML LLM chưa validate.

Không có monitor nền. Mất AI/search vẫn dùng thực hành cục bộ. Log chỉ thời gian, ID và usage, không raw text/keys. Dữ liệu riêng và cookie phiên khách hết hạn theo cấu hình, mặc định 24 giờ, và có reset; phiên đã đăng nhập mặc định 30 ngày và dữ liệu tài khoản theo §5; thực thi lúc đọc/ghi, không cần scheduler. Không chia sẻ claim dẫn xuất hoặc raw input qua cache chung. Metadata nguồn công khai có thể tái dùng riêng. Thời gian hiển thị theo giờ Việt Nam (GMT+7).

## 7. Copy tiếng Việt bắt buộc

- Phạm vi: “Bản này kiểm tra tối đa 2 dữ kiện, ưu tiên các nguồn công khai được hỗ trợ. Báo chí chỉ được dùng làm ngữ cảnh.”
- Chưa rõ: “Chưa đủ bằng chứng không có nghĩa là tin sai, và cũng không có nghĩa là tin đáng tin.”
- Chưa hoàn tất: “Việc kiểm tra chưa hoàn tất. Một số nguồn chưa được truy cập; đây không phải kết luận rằng thông tin không tồn tại.”
- Mô phỏng: “Đây là kịch bản giả định, không phải dự báo hoặc xác suất thị trường.”
- Disclaimer: “refina hỗ trợ học và kiểm tra thông tin, không đưa ra khuyến nghị mua hay bán. Mọi số tiền trong bài thực hành là tiền ảo.”
- Consent: nêu processor cấu hình thực tế và nơi xử lý ngoài nếu biết; giải thích text/lý do tới AI đủ điều kiện, từ khóa chọn lọc tới search. Không hứa điều khoản chưa xác minh.
- Kết cục lịch sử: “Đây là diễn biến giá đã xảy ra của sự kiện này, không phải dự báo cho tương lai.”
- Lệnh mô phỏng: “Khớp lệnh mô phỏng đơn giản theo giá thật của phiên, chưa tính khối lượng và thứ tự lệnh. Phí môi giới là mức minh hoạ.”
- Lệnh mô phỏng, sự kiện hư cấu: “Khớp lệnh mô phỏng đơn giản theo giá hư cấu của phiên, chưa tính khối lượng và thứ tự lệnh. Phí môi giới là mức minh hoạ.”
- Sự kiện thật: “Sự kiện có thật, tóm tắt từ các nguồn được dẫn. Đây không phải đánh giá hay khuyến nghị về doanh nghiệp.”
- Sự kiện hư cấu: “Sự kiện hư cấu để luyện tập. Công ty, mã cổ phiếu, nguồn và giá đều không có thật.”
- Bài học AI: “Nội dung do AI viết từ ghi chú bài học có sẵn.”
- Tình huống do AI viết: “Tình huống hư cấu do AI viết cho chủ đề bạn đang học. Mọi tên người và doanh nghiệp đều được đặt ra.”
- Thói quen: “Đây là mô tả các lựa chọn gần đây của bạn, không phải nhận xét về bạn.”
- Mức nắm bài: “Mức nắm bài chỉ phản ánh câu trả lời của bạn trong refina, không cho biết bạn đã sẵn sàng đầu tư.”
- Thông báo đăng nhập: dữ liệu nào được lưu, để làm gì, trong bao lâu, lý do chỉ được lưu nếu bật, cách xuất và xoá, và dữ liệu tài khoản của demo bị xoá khi demo kết thúc.

Không dùng nhãn phê duyệt/an toàn, khuyến nghị mua/bán hoặc giá mục tiêu. Nhãn cố định lấy từ copy, không từ LLM. Lọc khuyến nghị trên toàn bộ giải thích sinh; vi phạm thì thay bằng copy trung lập, không hiện nguyên bản. Màu xác nhận không làm toàn tin trông an toàn.

## 8. Nghiệm thu

| Hạng mục | Điều kiện đạt |
| --- | --- |
| Lần đầu | Khách ẩn danh trên điện thoại vào hai luồng không onboarding/login/ticker |
| Lộ trình | Mục gợi ý theo đúng tiến độ, mức nắm bài và thói quen; mức lệnh theo mức nắm bài và người dùng có thể tự nâng; không khoá mục nào; khách học hết bài mà không cần đăng nhập |
| Luyện thêm do AI viết | Tình huống do AI viết qua mọi kiểm tra của code, nếu không thì không hiện; chỉ dùng tên đặt ra, mức biến động do code đặt và có nhãn tình huống do AI viết; không bao giờ nhận lý do hoặc text kiểm tra |
| Thực hành | Có hệ quả trước câu hỏi lý do; preset đủ dùng; từ chối số không hợp lệ; tính đúng thuận/bất lợi/không tham gia; đổi lý do có phản chiếu đúng hoặc fallback có nhãn |
| Bài học và quiz | Bài học là bài AI đã qua kiểm tra hoặc bài soạn sẵn có nhãn; chỉ dẫn ý chính soạn sẵn và không nêu doanh nghiệp khác; chấm quiz và mức nắm bài theo đáp án soạn sẵn; không có điểm số hay câu chữ về mức sẵn sàng |
| Sự kiện thật | Trước khi chọn chỉ hiện thông tin và giá trước ngày quyết định; mọi câu có nguồn kèm trích nguyên văn; lệnh theo đúng quy tắc lô, biên độ, bước giá, ngày thanh toán và tiền mặt; giá khớp, phí, thuế và kết quả theo giá chính thức từng phiên đã lưu; có nhãn lịch sử và nhãn mô phỏng |
| Lộ trình cơ bản | Mười bài hư cấu chia ba chặng; sự kiện hư cấu có nhãn trên mọi màn hình và chỉ dùng doanh nghiệp, mã và nguồn bịa đặt; mọi thuật ngữ trong danh sách giải thích được ngay nơi nó xuất hiện; hướng dẫn thao tác không bao giờ chặn hành động và mở lại được |
| Tài khoản | Đăng nhập Google gộp tiến độ khách; không lưu email, tên hoặc token; chỉ lưu lý do khi đã đồng ý; xuất và xoá hoạt động |
| Kiểm tra thật | Ít nhất một câu diễn đạt mới ngoài mẫu hoàn tất trên deployment public bằng AI, search và nội dung fetch thật |
| Evidence | Trích khớp câu nguồn; loại ID sai; sai sự kiện/ngày và cùng nguồn đăng lại không tạo ủng hộ sai |
| Chưa rõ | Thiếu công bố/độc quyền không tự xác nhận/bác bỏ; dự đoán không nhận verdict từ sự kiện |
| Lỗi | Timeout/search lỗi hiện incomplete/unavailable, không bịa tìm xong; không fallback pool huấn luyện cho text người dùng |
| Ranh giới | Cap hai Fact và nguồn hiện rõ; chỉ có báo chí vẫn thiếu bằng chứng trong MVP; xem xong không bắt thực hành |
| Bảo mật/chi phí | Qua kiểm tra phiên/reset/hết hạn, gửi lặp, giữ budget đồng thời, công tắc tắt khẩn cấp, đích fetch nguy hiểm và lộ secrets |
| Bàn giao | HTTPS public chạy từ phiên sạch ngoài máy dev; thử README và các tệp nộp |

Test dùng provider mock và tài liệu cố định. Live smoke riêng, opt-in, dùng credit đã cho phép. Chuẩn bị tập giữ riêng trước tinh chỉnh: các ca nội dung (hai xác nhận, hai bác bỏ, hai chưa rõ gồm leak, và một mâu thuẫn nếu tìm được xung đột thật giữa các nguồn gốc; nếu không tìm được thì ghi rõ trong báo cáo đánh giá và kiểm quy tắc mâu thuẫn bằng test tài liệu cố định, không bịa ca), một ca lỗi truy xuất báo riêng. Nhãn có thời điểm và nguồn căn cứ. Thêm test tách dự đoán và nguồn đăng lại. Báo số đếm, kết luận chắc sai, trích khớp và độ trễ; không ngoại suy accuracy thị trường.

Có người thử thì báo hoàn thành không trợ giúp, câu trả lời quiz sau bài học, cỡ mẫu thật và vướng mắc. Chưa thử thì ghi rõ chưa xác thực người dùng. Không bịa tác động.

## 9. Kiểm tra khả thi

Agent triển khai phải đọc repo và kiểm tra môi trường trước khi hỏi chủ dự án câu kỹ thuật. Credential reference trong config không chứng minh đã có quyền. Ghi kết quả không chứa secrets vào ARCHITECTURE.md.

1. LLM nào đủ điều kiện chạy tiếng Việt từ môi trường đã deploy, có điều khoản, credit, model ID hiện tại và hard budget đã xác nhận? Thử đầu vào công khai nhân tạo. Không yêu cầu hoặc in keys trong chat.
2. Search cấu hình có chạy trong quota được phép không; deployment có tìm và đọc được một nguồn gốc thật trong allowlist (HTML hoặc PDF có text) và tạo trích nguyên văn không? Snippet không đủ đạt. Nếu các nguồn gốc chính chỉ đăng PDF scan hoặc trang dựng bằng script thì báo rõ: điều này quyết định tiêu chí kiểm tra thật có đạt được trong phạm vi §2 hay không.
3. Có host đã được cho phép với HTTPS, secret storage, ổ bền và vận hành không chi ngoài quyền không? Tìm tài nguyên dự án hiện có trước. Nếu chưa có, báo blocker triển khai thật; không mặc định chủ sản phẩm biết trả lời hạ tầng.

4. OAuth client Google do chủ dự án tạo có nhận redirect URI của origin đã deploy với chỉ scope `openid`, cho mọi tài khoản Google mà không cần qua xét duyệt không? Nếu không, ẩn đăng nhập và mọi luồng vẫn chạy ở chế độ khách.
5. Công cụ sự kiện có đọc được giá chính thức từng phiên của các sự kiện đã chọn từ trang thống kê của chính sàn không, và quyền dữ liệu của giá đó cho bản demo này là gì? Ghi lại câu trả lời; nếu chưa xác nhận được quyền hiển thị giá, chủ dự án quyết định sự kiện hiện giá hay chỉ hiện kết cục bằng chữ có nguồn dẫn.

Không đạt thì vẫn làm thực hành/UI và tích hợp mock độc lập trong lúc xử lý quyền. Kho tuyển chọn là cứu bài có phạm vi giảm và nhãn rõ, không thay tiêu chí live. Không gọi sản phẩm AI online sẵn sàng cho tới đạt hoặc chủ dự án chấp nhận rõ phạm vi tuyên bố hẹp hơn. Lịch và phân việc không thuộc SPEC này.

## 10. Bài nộp và thứ tự tài liệu

Sản phẩm public chạy được; PDF hướng dẫn một trang A4 có URL/cách truy cập; ZIP source với README chạy được, dependencies, công cụ AI phát triển/runtime, tài sản có sẵn và quyền dữ liệu (gồm nguồn giá lịch sử và nguồn dẫn của sự kiện); tối đa mười slide PDF; MP4 dưới ba phút quay hành vi thật. Phân biệt mẫu hư cấu/cache/lượt mới. Tuân thủ nộp/đóng băng chính thức, không tự đặt quyền sửa app sau hạn.

Nguồn: [đề bài](https://techday.momo.vn/topic.html), [thể lệ](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf). Tiêu chí chính thức: sáng tạo, chất lượng/hoàn thiện, tiềm năng tác động; không đặt trọng số chính thức.

Thứ tự: SPEC-en.md > docs/features/* về chi tiết tính năng > ARCHITECTURE.md về cấu trúc > CHECKLIST.md về thứ tự việc. README và AGENTS.md phải dẫn về phạm vi này. Có màn mock không đồng nghĩa hoàn thành tính năng.
