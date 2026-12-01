> Historical broader proposal. Superseded by [SPEC-en.md](SPEC-en.md) and [SPEC-vi.md](SPEC-vi.md). Not the implementation scope.

# FinMirror — Học đầu tư và tập ra quyết định cho người mới

Trạng thái: Đề xuất v2. Đây là bản đề xuất thay thế để rà soát, chưa phải hợp đồng sản phẩm đã triển khai. SPEC-en.md và các feature hiện tại vẫn là tham chiếu triển khai cho tới khi v2 được tiếp nhận. Bản chuẩn của đề xuất: SPEC-v2-en.md.

## 1. Mục tiêu

FinMirror giúp người chưa từng đầu tư hiểu khái niệm cơ bản, xem xét thông tin và tập giải thích quyết định bằng tiền ảo. Trợ lý chọn bước học tiếp theo, kiểm tra bằng chứng công khai khi phù hợp và giúp người dùng nhận ra điều chưa chắc trước khi hành động.

Thành công là hiểu biết được thể hiện qua hành vi và quyết định có suy xét, bao gồm chờ hoặc không tham gia. Số lệnh, sự tự tin và lợi nhuận mô phỏng không phải kết quả học tập.

Chủ đề chính của bài nộp là Trợ lý AI. Chống lừa đảo là năng lực hỗ trợ xuyên suốt. Đây là lựa chọn định vị sản phẩm, không phải yêu cầu bắt buộc của cuộc thi.

## 2. Vấn đề và giả thuyết

| Vấn đề | Cách sản phẩm đáp ứng | Cần kiểm chứng |
| --- | --- | --- |
| Người hoàn toàn mới chưa biết mã cổ phiếu hoặc nên hỏi gì | Bắt đầu bằng mục tiêu học và tình huống có hướng dẫn | Quan sát khả năng hoàn thành mà không cần người hướng dẫn |
| Một số người tin bản thân hoặc người cung cấp tin nên không tìm ứng dụng kiểm chứng | Đặt bước phản chiếu trong hành trình học và quyết định mô phỏng; không phụ thuộc vào việc tự tìm đến kiểm chứng | Thử mức sẵn lòng dừng và xem bằng chứng trong tình huống thực tế |
| Tin rò rỉ hấp dẫn vì được cho là chỉ ít người tiếp cận | Giải thích lời khẳng định độc quyền và xem xét lập luận khi chưa chắc chắn | Kiểm tra khả năng phân biệt lời hứa tiếp cận đặc biệt với bằng chứng |
| Tin sớm có thật và tin bịa đều có thể chưa có bằng chứng công khai | Tách tình trạng đúng/sai, phạm vi tìm kiếm, dấu hiệu thuyết phục và phản chiếu quyết định | Thử ca chưa rõ, được xác nhận sau và bị bác bỏ sau |
| Qua quiz hoặc tìm được một dữ kiện đúng có thể tạo tự tin sai | Kiểm tra áp dụng sang tình huống khác và chỉ rõ điều còn thiếu | So sánh kết quả trên tình huống tương đương chưa gặp |

Đây là giả thuyết, chưa phải số liệu về mức độ phổ biến. Không coi mọi người gặp lừa đảo đều quá tự tin hoặc đổ lỗi cho nạn nhân. Mức tự tin là tự đánh giá tùy chọn về một quyết định, không phải chẩn đoán tính cách.

## 3. Người dùng và cách tiếp cận

Người dùng chính là người trưởng thành nói tiếng Việt mới tìm hiểu đầu tư, gồm người chưa biết ticker và người bị thu hút bởi lời mách từ bạn bè hoặc nhóm tin tưởng.

Trang chủ có ba lối vào:

1. “Tôi chưa biết bắt đầu từ đâu.”
2. “Tôi muốn tập ra quyết định.”
3. “Tôi có thông tin muốn xem lại.”

Hai lối đầu không cần dán tin. Kiểm chứng vẫn truy cập trực tiếp được. Sản phẩm là web độc lập, không quan sát chat ngoài ứng dụng, lệnh tại công ty chứng khoán hay chuyển tiền thật. Tích hợp đó nằm ngoài MVP. Phân phối qua kênh giáo dục hoặc tài chính đáng tin là giả thuyết cần thử nghiệm, chưa phải tích hợp đã có.

## 4. Hành trình chính

1. Hỏi mục tiêu học và mức quen thuộc bằng onboarding ngắn, có thể bỏ qua. “Chưa biết” là câu trả lời hợp lệ.
2. Đưa tình huống nhập môn đã biên soạn hoặc cho nhập thông tin riêng.
3. Hỏi người dùng muốn làm gì và vì sao. Có thể bỏ qua câu tự đánh giá mức tự tin.
4. Chọn một can thiệp hữu ích: hỏi rõ, giải thích khái niệm, kiểm tra nguồn, mở bài học hoặc tình huống khác.
5. Hiển thị điều đã biết, chưa biết và ngoài phạm vi. Với tin rò rỉ, giải thích giới hạn của nghiên cứu công khai.
6. Cho sửa, xem nguồn, chờ, không tham gia hoặc xác nhận hành động mô phỏng.
7. Giao bài học ngắn khi phù hợp, rồi kiểm tra áp dụng bằng tình huống khác.
8. Lưu quyết định, lý do và bằng chứng học tập vào Hành trình.

Người dùng hoàn thành một phiên hữu ích mà không cần ticker hoặc giao dịch. Không bắt buộc học xong mới được khám phá tiếp.

## 5. Phạm vi MVP

| ID | Feature | Hành vi bắt buộc |
| --- | --- | --- |
| M1 | Xem xét thông tin và điều chưa chắc | Phân tích claim, tìm bằng chứng công khai và xử lý riêng tin được gọi là rò rỉ sớm |
| M2 | Khám phá cổ phiếu có hướng dẫn | Giải thích danh sách hỗ trợ bằng lời đơn giản; mở dần bằng chứng |
| M3 | Xem xét dấu hiệu thuyết phục và lừa đảo | Chỉ ra dấu hiệu có căn cứ trong văn bản, tách khỏi verdict |
| M4 | Decision Mirror và mô phỏng | Phản chiếu thông tin, lập luận và bất lợi trước khi người dùng xác nhận hành động tiền ảo |
| M5 | Học theo tình huống | Bài nền tảng và bài bổ sung đã biên soạn; thực hành ngay và thử áp dụng sang tình huống mới |
| M6 | Onboarding và hồ sơ học tập | Chọn điểm bắt đầu dễ tiếp cận; theo dõi riêng từng năng lực đã thể hiện |
| M7 | Hành trình | Lưu kiểm tra, quyết định, điều chưa biết và bằng chứng năng lực, kể cả chờ hoặc không tham gia |
| M8 | Trải nghiệm cho giám khảo | Truy cập online, tài khoản riêng có reset, mẫu minh bạch và đầu vào mới chạy được |
| M9 | Đánh giá | Đo kiểm chứng, xử lý chưa chắc chắn, áp dụng kiến thức và khả năng sử dụng |

Năng lực nền tảng: dữ kiện và dự đoán; bằng chứng công khai và giới hạn; khả năng thua lỗ; tập trung vốn; sức thuyết phục của độc quyền và hối thúc. Hoàn thành một hành trình trước khi mở rộng nội dung.

Hoãn: theo dõi tin nền, tích hợp chia sẻ từ ứng dụng ngoài, Q&A mở có nguồn, đăng ký công khai và giáo trình dài. MVP chỉ kiểm tra lại khi người dùng yêu cầu; không hứa tự động cảnh báo trong tương lai.

Ngoài phạm vi: giao dịch thật; truy cập nhóm riêng hoặc thông tin doanh nghiệp chưa công khai; tìm nguồn tin nội bộ; dự báo lợi nhuận; khuyến nghị mua/bán; giá mục tiêu; chẩn đoán tính cách. Không có bảng xếp hạng lợi nhuận mô phỏng.

## 6. Contract xem xét thông tin

### 6.1 Tách claim

Tách phát biểu đơn lẻ, lưu đoạn gốc, thực thể, thời điểm sự kiện, điều kiện và loại claim. Giữ nguyên sắc thái “được cho là”, “dự kiến”; phân biệt kế hoạch, phê duyệt và sự kiện đã hoàn tất.

Sự kiện tương lai không tự động là dự đoán: “hội đồng quản trị đã phê duyệt thương vụ” là claim hiện tại có thể kiểm tra; “giá sẽ tăng gấp đôi” là dự đoán. Thương vụ được đồn hoặc công bố thật đều không xác nhận dự đoán giá.

### 6.2 Các chiều kết quả độc lập

| Chiều | Giá trị / nội dung |
| --- | --- |
| Tình trạng claim | Đã xác nhận, Bị bác bỏ, Các nguồn mâu thuẫn, Chưa đủ bằng chứng; Ý kiến/Dự đoán không có verdict đúng/sai |
| Phạm vi bằng chứng công khai | Đủ cho verdict này, Hạn chế, Chưa tìm thấy bằng chứng công khai liên quan, Kiểm tra chưa hoàn tất |
| Lý do chưa giải quyết | Chưa có nguồn công khai xác nhận, bằng chứng mâu thuẫn, thiếu ngày, nguồn không truy cập được, hết thời gian, ngoài phạm vi; cho phép nhiều lý do |
| Dấu hiệu thuyết phục | Lời hứa tiếp cận độc quyền, giữ bí mật, hối thúc, cam kết lợi nhuận, yêu cầu thanh toán, tự nhận thẩm quyền; mỗi dấu hiệu có đoạn gốc |
| Phản chiếu quyết định | Lý do, điều chưa biết, bất lợi người dùng nêu và mức tự tin tùy chọn |

Không dùng một chiều thay cho chiều khác. Dấu hiệu thao túng không chứng minh tin sai hoặc lừa đảo. Không thấy dấu hiệu không chứng minh an toàn. Mức tự tin không tác động verdict.

### 6.3 Quy tắc bằng chứng công khai

- Code tính verdict từ bằng chứng hợp lệ. LLM tách claim, chọn ID câu nguồn, phân loại quan hệ và giải thích.
- Bằng chứng phải khớp thực thể, sự kiện, thời gian và phạm vi. Bối cảnh chung, thương vụ cũ tương tự, thiếu công bố hoặc tìm kiếm thất bại không bác bỏ tin rò rỉ cụ thể.
- Đã xác nhận: hồ sơ gốc có thẩm quyền liên quan ủng hộ, không có mâu thuẫn chưa giải quyết từ nguồn gốc tương đương; hoặc hai nguồn báo chí độc lập đủ điều kiện ủng hộ và không có mâu thuẫn liên quan. Hiển thị cơ sở verdict; báo chí đồng thuận không đồng nghĩa doanh nghiệp xác nhận.
- Bị bác bỏ: bằng chứng gốc tương đương trực tiếp phủ định; hoặc hai nguồn báo chí độc lập đủ điều kiện có bằng chứng trực tiếp phủ định khi không có bằng chứng gốc. Không tìm thấy kết quả không đáp ứng điều kiện này.
- Các nguồn mâu thuẫn: bằng chứng đủ điều kiện trực tiếp ủng hộ và phủ định cùng một phát biểu; giải thích ngày, thẩm quyền và hồ sơ đã được thay thế. Công bố phủ nhận và báo chí có bằng chứng trái chiều phải được nêu rõ là tranh chấp, không âm thầm loại bỏ.
- Còn lại: Chưa đủ bằng chứng. Kiểm tra thiếu hoặc lỗi vẫn giữ cờ chưa hoàn tất, kể cả khi một số claim đã đủ cơ sở verdict.
- Điều kiện nguồn phụ thuộc thẩm quyền với claim, cùng danh sách domain đã duyệt. Website doanh nghiệp chứng minh công bố của họ; không chứng minh lợi nhuận tương lai được đảm bảo hoặc người gửi tin là thật.
- Bài đăng lại và bài cùng trích một nguồn ẩn danh tính là một nguồn gốc. Ba báo cùng dẫn “người nội bộ” không độc lập xác minh sự kiện.
- Lưu thời gian công bố, truy xuất, nguồn gốc và trích đoạn. Bằng chứng không ngày không xác lập được trình tự một sự kiện nhạy theo thời gian nếu không có ngày sự kiện đáng tin khác. Độ mới phụ thuộc sự kiện, không dùng hạn hết giá trị chung làm mất bằng chứng lịch sử.
- Code tạo trích dẫn từ văn bản đã fetch. Chỉ lưu trích đoạn ngắn, link và ngày. MXH/diễn đàn có thể giải thích xuất xứ tin đồn nhưng không xác lập tính đúng.

### 6.4 Luồng tin được gọi là rò rỉ sớm

1. Tách sự kiện, lời khẳng định có quyền tiếp cận và hành động được yêu cầu.
2. Hỏi tối đa một câu tùy chọn nếu cần: “Thông tin này nói sự kiện sẽ xảy ra khi nào?” Không yêu cầu tài liệu mật hoặc danh tính nguồn tin.
3. Tìm hồ sơ công khai và báo chí độc lập trong ngân sách giới hạn.
4. Khi chưa giải quyết được, hiển thị: “Chưa có đủ bằng chứng công khai để xác nhận hoặc bác bỏ thông tin này tại thời điểm kiểm tra.”
5. Giải thích quyền tiếp cận hạn chế là lời người gửi khẳng định, không phải bằng chứng. Không hứa chờ thì chắc chắn biết được sự thật.
6. Hỏi phản chiếu: “Nếu thông tin này sai, quyết định của bạn sẽ bị ảnh hưởng thế nào?” và “Bạn cần thêm bằng chứng gì để thay đổi quyết định?”
7. Cho chờ, xem nguồn, thử tình huống bất lợi hoặc tiếp tục mô phỏng có nhãn rõ. Không hướng dẫn khai thác thông tin được cho là nội bộ.

Kiểm tra lại do người dùng yêu cầu tạo snapshot mới liên kết bản cũ. Giữ nguyên kết quả chưa rõ trước đó. Sự kiện được công bố sau không chứng minh người gửi đã biết trước, tin nhắn xác thực hoặc lợi nhuận họ hứa có căn cứ.

### 6.5 Ví dụ report

Đầu vào: nhóm VIP hư cấu nói một doanh nghiệp đã bí mật phê duyệt thương vụ, cổ phiếu sẽ tăng gấp đôi và cần hành động trước công bố.

Đầu ra: claim phê duyệt chưa đủ bằng chứng nếu chưa có hồ sơ công khai liên quan; tăng gấp đôi là Dự đoán; chỉ ra đoạn độc quyền và hối thúc. Report nêu giới hạn tìm kiếm và mời thử tình huống bất lợi. Không kết luận thương vụ sai chỉ vì chưa công bố.

## 7. Decision Mirror

Ba phần riêng: thông tin đã kiểm tra; lập luận cần xem lại; bất lợi và điều chưa biết. Dữ kiện có nguồn không tự hợp thức hóa giao dịch.

- Hỏi lý do bằng ngôn ngữ không đòi hỏi kiến thức chuyên môn.
- Chỉ ra tiền đề thiếu bằng chứng, coi dự đoán là chắc chắn, tập trung vốn và coi độc quyền là bằng chứng; dẫn đoạn gốc hoặc phép tính danh mục mô phỏng.
- Nhận xét theo tình huống, không chẩn đoán. Chỉ so mức tự tin tùy chọn với căn cứ đã nêu để phản chiếu.
- Ngưỡng tập trung cấu hình được, ban đầu 30%, là quy tắc bài tập, không phải tỉ trọng phù hợp cho mọi người.
- Hold là tạm dừng xem lại trong mô phỏng. Cho sửa, tiếp tục, chờ hoặc không tham gia; mọi lựa chọn cần thao tác xác nhận. Không tự khớp sau kiểm tra.
- Vốn ảo mặc định 100.000.000 VND. Hiển thị cả phần trăm và VND, giải thích đơn vị lệnh. Giá tham khảo có ngày và quyền sử dụng được khai báo, hoặc giá mô phỏng có nhãn.
- Kiểm tra khả năng thực hiện lệnh tách khỏi gợi ý học. Lệnh ảo không khả thi không được khớp; thông tin chưa rõ vẫn có thể khám phá khi người dùng xác nhận đã thấy điều chưa chắc.
- Không có nhãn phê duyệt, điểm sẵn sàng đầu tư thật hoặc thưởng học tập theo lợi nhuận.

## 8. Học tập và hành vi agent

Hồ sơ theo dõi từng năng lực, tách khỏi sở thích diễn đạt và tự tin về quyết định. Điểm quiz không phải khả năng chịu rủi ro tài chính.

Bài học được biên soạn trước và nêu lý do được chọn. Tách đã xem, đã thực hành và đã thể hiện trên tình huống mới. Lỗ hổng lặp lại nhận phản hồi cụ thể, không phán xét.

Agent chọn một hành động theo schema: ask, explain, verify, open_lesson, practise, reflect. Lý do phải liên kết câu trả lời quan sát được và năng lực còn thiếu. Code kiểm tra khả dụng, quyền, chi phí và tham chiếu bằng chứng. Agent lỗi thì đưa bước nhập môn đã biên soạn tiếp theo.

Verdict và evidence không đổi theo level hoặc mức tự tin. Chỉ điều chỉnh giải thích và hoạt động học tiếp theo.

## 9. Quy tắc chung và UX

- UI tiếng Việt từ 360 px; tóm tắt đơn giản trước, mở evidence khi cần, giải thích thuật ngữ tại chỗ.
- Không khuyến nghị mua/bán hoặc giá mục tiêu trong đầu ra sinh tự động. Có prompt hạn chế và kiểm tra đầu ra. Tách kiểm tra nguồn khỏi tán thành quyết định.
- Text người dùng và claim dẫn xuất chỉ tới provider cấu hình không dùng đầu vào huấn luyện. Consent giải thích provider và xử lý bên ngoài; từ chối AI vẫn dùng tình huống cục bộ đã biên soạn mà không gửi text ra dịch vụ ngoài.
- Không thu số dư thật, thông tin đăng nhập tài chính hoặc quyền truy cập nhóm riêng. Câu hỏi học và tự tin có thể bỏ qua. Cho xoá lịch sử học đã lưu.
- Kiểm tra giấy phép phải xác định hoạt động và cơ quan liên quan trước khi chọn danh bạ. Thiếu hồ sơ là chưa xác minh được; giấy phép thật không xác thực tin nhắn hoặc người gửi.
- Kiểm tra nhanh mô típ lừa đảo chạy được khi không có LLM. Bài báo nói về lừa đảo hoặc trích dẫn để phản bác lời hứa không tự bị coi là người gửi đang hứa điều đó.
- Tin đồn do team dựng dùng tổ chức hư cấu và nhãn “TIN ĐỒN MÔ PHỎNG”. Không dựng tin về doanh nghiệp thật.
- Chỉ backend gọi provider; giới hạn search/credit; structured output được validate; prompt có phiên bản và lỗi hiển thị rõ. Không thêm provider tính phí hoặc chi tiền thật khi chưa được phép.
- Chỉ chia sẻ cache bằng chứng công khai dùng lại được. Text riêng, liên kết report, lý do quyết định và hồ sơ học thuộc từng người; không tìm kiếm ngữ nghĩa chéo trên đầu vào riêng.
- Report có checked_at, phạm vi, giới hạn và nhãn mẫu ghim. Cache hoặc mẫu ghim không được mô tả là tìm kiếm mới.

Copy bắt buộc khi chưa rõ: “Chưa đủ bằng chứng không có nghĩa là tin sai, và cũng không có nghĩa là tin đáng tin.”

Copy mô phỏng: “FinMirror hỗ trợ học và kiểm tra thông tin, không đưa ra khuyến nghị mua hay bán. Mọi giao dịch ở đây dùng tiền ảo.”

## 10. Acceptance criteria

| ID | Ngưỡng tối thiểu |
| --- | --- |
| M1 | Tin rò rỉ chưa có hồ sơ công khai giữ trạng thái chưa rõ; bối cảnh không liên quan không bác bỏ claim; timeout có cờ chưa hoàn tất; trích nguyên văn; snapshot mới giữ bản cũ |
| M2 | Người mới khám phá không cần nhập ticker; phạm vi hỗ trợ công khai; trả lời trung thực với mã ngoài phạm vi |
| M3 | Độc quyền/hối thúc có đoạn gốc; không tự quyết định đúng/sai hoặc gắn nhãn người gửi lừa đảo; có test báo chí trích dẫn trung lập |
| M4 | Dữ kiện Confirmed không tự khớp; claim chưa rõ dẫn tới phản chiếu thay vì nhãn tin giả; lưu chờ/không tham gia; chặn lệnh không khả thi |
| M5 | Học nền tảng trước lệnh; tình huống khác kiểm tra áp dụng; qua quiz chưa đủ đánh dấu năng lực đã thể hiện |
| M6 | Bỏ onboarding vẫn có phiên nhập môn hữu ích; đổi diễn đạt không đổi verdict; mức tự tin tùy chọn |
| M7 | Hiển thị lý do, điều chưa biết, quyết định và bằng chứng năng lực; không tính tiến bộ theo lãi/lỗ; lịch sử riêng và xoá được |
| M8 | Tài khoản giám khảo có reset chạy online; hoàn thành hành trình nhập môn và đầu vào mới; mẫu ghim có nhãn; fallback dùng được |
| M9 | Bộ đánh giá có phiên bản gồm tin sớm thật, tin bịa, tin tranh chấp và kiểm tra lỗi; báo cáo khả năng áp dụng, usability, cỡ mẫu và giới hạn |

## 11. Đánh giá và bài nộp

Tách ca phát triển khỏi tập đánh giá giữ riêng. Ground truth có thời điểm và bằng chứng: sự kiện được tiết lộ sau vẫn có thể đúng khi được gắn chưa rõ lúc kiểm tra ban đầu. Ca theo thời gian chỉ dùng bằng chứng có sẵn ở snapshot đó; công bố giới hạn truy xuất hồi cứu.

Đo xác nhận sai, bác bỏ sai, kết quả từng lớp, phạm vi kiểm tra, tính đúng trích dẫn, nhóm nguồn và độ trễ đầu cuối. Đánh giá xử lý điều chưa biết riêng với sự thật được biết về sau. Đo hoàn thành không trợ giúp, áp dụng tình huống mới, mở evidence và quyết định có lý do. Không suy ra số tiền tránh mất do lừa đảo từ pilot mô phỏng.

Nếu khả thi, so hành trình có hướng dẫn với flow chỉ dán tin để kiểm tra. Mức tự tin tùy chọn giúp nghiên cứu sự tương xứng với bằng chứng; không tự chứng minh năng lực hoặc thành công. Báo rõ số người thử, phương pháp và thất bại.

Bài nộp: sản phẩm public hoạt động; hướng dẫn PDF một trang; ZIP source và README có setup, thư viện, công cụ AI, tài sản có sẵn và quyền dữ liệu; tối đa mười slide PDF; tối đa ba phút video sản phẩm thật. Tuân thủ quy tắc nộp và đóng băng chính thức. Demo cả tin chưa rõ và bằng chứng đủ cơ sở, rồi cho thấy người mới áp dụng khái niệm sang tình huống khác.

## 12. Tiếp nhận và cập nhật

Khi tiếp nhận đề xuất, thay SPEC-en.md và đồng bộ SPEC-vi.md, rồi cập nhật M1–M9, ARCHITECTURE, CHECKLIST, copy và prototype cùng nhau. Không mặc nhiên mô tả triển khai hiện tại là đã đáp ứng v2.

Ưu tiên: onboarding và một hành trình hoàn chỉnh; xử lý chưa chắc và verdict; Mirror và áp dụng bài học; đánh giá và trải nghiệm giám khảo. Chưa mở rộng tích hợp hoặc cảnh báo trước khi hành trình này chạy được.

Nguồn chính thức: https://techday.momo.vn/topic.html và https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf. Giả thuyết sản phẩm và phương pháp đánh giá đề xuất là lựa chọn của team, không phải trọng số chấm chính thức.
