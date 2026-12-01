/* FinMirror prototype – mock data.
 * Every company, ticker, domain and article below is FICTIONAL and exists only to
 * demonstrate the flows. Domains end in ".example" so nothing is attributed to a real outlet.
 */
window.FM = window.FM || {};
(function (FM) {
  FM.COPY = {
    license: {
      tag: 'Kiểm tra giấy phép',
      nee: 'Không tìm thấy {org} trong nguồn chính thức về các tổ chức được cấp phép. Hãy tự tra cứu trên website Ủy ban Chứng khoán Nhà nước trước khi chuyển tiền.',
      ok: 'Tổ chức này có giấy phép, nhưng điều đó không chứng minh tin nhắn do họ gửi. Kẻ lừa đảo thường mạo danh tổ chức thật.',
      added: 'FinMirror tự thêm mục này vì tin nhắn nêu tên một tổ chức nhận tiền đầu tư.',
    },
    rumorNote: 'FinMirror chỉ hiển thị tin đồn kèm kết quả kiểm chứng.',
    verdict: {
      'Confirmed': 'Đã xác nhận',
      'Refuted': 'Bị bác bỏ',
      'Conflicting': 'Các nguồn mâu thuẫn',
      'Not enough evidence': 'Chưa đủ bằng chứng',
    },
    label: { Fact: 'Dữ kiện', Opinion: 'Ý kiến', Forecast: 'Dự đoán' },
    tier: { 1: 'Nguồn chính thức', 2: 'Báo chí', 3: 'Diễn đàn – MXH' },
    keyFacts: { Yes: 'Có', Partly: 'Một phần', No: 'Chưa', None: 'Không có dữ kiện nào để kiểm chứng' },
    keyFactsQ: 'Các thông tin chính đã có nguồn chưa?',
    keyFactsNote: 'Có nguồn nghĩa là thông tin đã được kiểm chứng, không phải là lý do để giao dịch.',
    nextChecks: 'Nên kiểm tra thêm',
    reasoningChecked: 'Lý do đã được kiểm tra nguồn',
    reasoningCheckedNote: 'Nghĩa là lý do của bạn có nguồn, không phải khuyến nghị giao dịch.',
    orderHeld: 'Lệnh đang tạm giữ để bạn xem lại',
    simulatedRumor: 'TIN ĐỒN MÔ PHỎNG',
    buy: 'Mua (mô phỏng)',
    sell: 'Bán (mô phỏng)',
    disclaimer: 'FinMirror chỉ kiểm tra nguồn của thông tin, không đưa ra khuyến nghị mua hay bán. Mọi giao dịch trong ứng dụng dùng tiền ảo.',
    noFraud: 'Không thấy dấu hiệu lừa đảo quen thuộc. Điều này không chứng minh tin nhắn là an toàn.',
    waiting: 'Việc kiểm tra thường mất 1–2 phút. Bạn có thể rời trang, kết quả sẽ được lưu trong Hành trình.',
    busy: 'Hệ thống đang bận. Vui lòng thử lại sau ít phút.',
    priceLabel: 'Giá mô phỏng',
    fraudFooter: 'Công cụ này tìm các mô típ thường gặp, không thể chứng minh một tin nhắn là an toàn.',
    sectionStatus: { Found: 'Đã có nguồn', Partial: 'Một phần', 'Not found': 'Chưa tìm thấy' },
    orderStatus: {
      checking: 'Đang kiểm tra lý do',
      held: 'Đang tạm giữ',
      executed: 'Đã khớp',
      executed_after_hold: 'Đã khớp sau khi giữ',
      revised: 'Đã sửa',
      cancelled: 'Đã huỷ',
      rejected: 'Bị từ chối',
      failed: 'Lỗi, thử lại',
    },
  };

  FM.LEVELS = [
    { id: 'beginner', vi: 'Mới bắt đầu' },
    { id: 'basic', vi: 'Cơ bản' },
    { id: 'intermediate', vi: 'Trung cấp' },
  ];

  FM.CAPITAL = 100000000;
  FM.LOT = 100;
  FM.MAX_POSITION_PCT = 0.30;
  FM.STALE_DAYS = 90;
  FM.Q_STALE = { disclosure: 90, earnings: 200, events: 120, warnings: 60 };

  FM.UNIVERSE = [
    { ticker: 'ZMT', company: 'Công ty CP Bán lẻ Mây Trắng', short: 'Bán lẻ Mây Trắng', exchange: 'HOSE', price: 65000, site: 'maytrang-retail.example', aliases: ['may trang'] },
    { ticker: 'ZHD', company: 'Công ty CP Dược phẩm Hoà Dịu', short: 'Dược Hoà Dịu', exchange: 'HOSE', price: 42300, site: 'hoadiu-pharma.example', aliases: ['hoa diu'] },
    { ticker: 'ZKN', company: 'Công ty CP Cảng biển Kim Ngạn', short: 'Cảng Kim Ngạn', exchange: 'HNX', price: 27800, site: 'kimngan-port.example', aliases: ['kim ngan'] },
    { ticker: 'ZLV', company: 'Công ty CP Năng lượng Lục Vân', short: 'Năng lượng Lục Vân', exchange: 'UPCoM', price: 18500, site: 'lucvan-energy.example', aliases: ['luc van'] },
    { ticker: 'ZQB', company: 'Công ty CP Công nghệ Quang Bình Minh', short: 'Công nghệ Quang Bình Minh', exchange: 'UPCoM', price: 12400, site: 'quangbinhminh-tech.example', aliases: ['quang binh minh'] },
  ];

  FM.SOURCES = {
    'hose.example': 1, 'hnx.example': 1, 'ssc.example': 1,
    'taichinh24.example': 2, 'kinhtengay.example': 2, 'tinthitruong.example': 2, 'ctck-phantich.example': 2,
    'diendanck.example': 3, 'nhomchat.example': 3, 'mxh-video.example': 3,
  };

  FM.QUESTIONS = [
    { id: 'disclosure', vi: 'Công bố thông tin mới nhất' },
    { id: 'earnings', vi: 'Kết quả kinh doanh gần nhất' },
    { id: 'events', vi: 'Sự kiện doanh nghiệp (cổ tức, phát hành, đại hội, M&A)' },
    { id: 'warnings', vi: 'Cảnh báo, kiểm soát, đình chỉ giao dịch' },
    { id: 'rumors', vi: 'Tin đồn đang lan truyền' },
  ];

  /* Knowledge base standing in for "search + read + cross-check".
   * kw: accent-stripped keywords that must appear in a claim for it to match.
   * flipIf: phrases that mean the user's claim says the opposite of `statement`.
   * ev.d: domain, ev.days: days before today, ev.st: S (supports statement) or R (refutes), ev.g: origin group.
   */
  FM.KB = [
    // ZMT – well covered
    { id: 'zmt-disc', ticker: 'ZMT', q: 'disclosure', kw: ['cua hang', 'mo them', 'nghi quyet', 'hdqt'],
      statement: 'ZMT công bố nghị quyết HĐQT về việc mở thêm 40 cửa hàng trong năm nay',
      ev: [
        { d: 'hose.example', days: 12, title: 'ZMT: Nghị quyết Hội đồng quản trị', ex: 'Hội đồng quản trị thông qua kế hoạch mở mới 40 cửa hàng trong năm tài chính hiện tại.', st: 'S' },
        { d: 'maytrang-retail.example', days: 12, title: 'Công bố thông tin: Nghị quyết HĐQT', ex: 'Công ty dự kiến mở mới 40 cửa hàng, tập trung tại khu vực miền Trung.', st: 'S' },
      ] },
    { id: 'zmt-earn', ticker: 'ZMT', q: 'earnings', kw: ['bao lai', 'loi nhuan', 'lnst', 'ket qua kinh doanh', 'lai quy'],
      statement: 'Lợi nhuận sau thuế quý gần nhất của ZMT tăng 18% so với cùng kỳ',
      ev: [
        { d: 'maytrang-retail.example', days: 20, title: 'Báo cáo tài chính quý', ex: 'Lợi nhuận sau thuế quý đạt 312 tỷ đồng, tăng 18% so với cùng kỳ năm trước.', st: 'S' },
        { d: 'taichinh24.example', days: 19, title: 'Bán lẻ Mây Trắng báo lãi quý tăng 18%', ex: 'Theo báo cáo tài chính vừa công bố, lợi nhuận sau thuế của ZMT tăng 18% so với cùng kỳ.', st: 'S', g: 'press-zmt-earn' },
        { d: 'kinhtengay.example', days: 18, title: 'ZMT: lãi quý tăng 18%', ex: 'Theo báo cáo tài chính vừa công bố, lợi nhuận sau thuế của ZMT tăng 18% so với cùng kỳ.', st: 'S', g: 'press-zmt-earn' },
      ] },
    { id: 'zmt-div', ticker: 'ZMT', q: 'events', kw: ['co tuc', '1.500', '1500'],
      statement: 'ZMT chốt quyền trả cổ tức tiền mặt 1.500 đồng/cổ phiếu',
      ev: [
        { d: 'taichinh24.example', days: 8, title: 'Lịch chốt quyền cổ tức tuần này', ex: 'Bán lẻ Mây Trắng (ZMT) chốt quyền trả cổ tức tiền mặt tỷ lệ 15%, tương ứng 1.500 đồng mỗi cổ phiếu.', st: 'S' },
        { d: 'tinthitruong.example', days: 7, title: 'ZMT sắp trả cổ tức tiền mặt', ex: 'Mỗi cổ phiếu ZMT sẽ nhận 1.500 đồng cổ tức bằng tiền mặt trong đợt này.', st: 'S' },
      ] },
    { id: 'zmt-issue', ticker: 'ZMT', q: 'events', kw: ['phat hanh', 'doi tac chien luoc', 'rieng le'],
      statement: 'ZMT sắp phát hành cổ phiếu riêng lẻ cho đối tác chiến lược',
      ev: [
        { d: 'kinhtengay.example', days: 5, title: 'ZMT tính chuyện tìm đối tác chiến lược', ex: 'Một lãnh đạo ZMT cho biết công ty đang tìm hiểu khả năng phát hành riêng lẻ cho đối tác chiến lược.', st: 'S' },
        { d: 'diendanck.example', days: 4, title: 'ZMT sắp phát hành cho quỹ lớn?', ex: 'Nghe nói ZMT sắp phát hành cho một quỹ lớn, giá phát hành rất cao.', st: 'S' },
      ] },
    { id: 'zmt-warn', ticker: 'ZMT', q: 'warnings', kw: ['canh bao', 'kiem soat', 'dinh chi', 'han che giao dich'],
      flipIf: ['bi canh bao', 'bi kiem soat', 'bi dinh chi', 'bi han che'],
      statement: 'ZMT không thuộc danh sách chứng khoán bị cảnh báo, kiểm soát hay hạn chế giao dịch',
      ev: [
        { d: 'hose.example', days: 3, title: 'Danh sách chứng khoán bị cảnh báo, kiểm soát', ex: 'Danh sách chứng khoán thuộc diện cảnh báo, kiểm soát được cập nhật; ZMT không có trong danh sách.', st: 'S' },
      ] },

    // ZHD – conflicting and refuted examples
    { id: 'zhd-susp', ticker: 'ZHD', q: 'warnings', kw: ['dinh chi', 'tam ngung', 'han che giao dich', 'canh bao'],
      flipIf: ['bi dinh chi', 'dinh chi giao dich', 'bi tam ngung', 'bi canh bao', 'bi han che'],
      statement: 'ZHD vẫn giao dịch bình thường, không bị đình chỉ hay hạn chế giao dịch',
      ev: [
        { d: 'hose.example', days: 2, title: 'Danh sách chứng khoán bị cảnh báo, kiểm soát, đình chỉ', ex: 'Không có quyết định đình chỉ hay hạn chế giao dịch nào đối với cổ phiếu ZHD.', st: 'S' },
        { d: 'diendanck.example', days: 1, title: 'ZHD sắp bị đình chỉ?', ex: 'Có người trong ngành nói ZHD sắp bị đình chỉ giao dịch vì sai phạm.', st: 'R' },
      ] },
    { id: 'zhd-drug', ticker: 'ZHD', q: 'events', kw: ['cap phep', 'thuoc moi', 'luu hanh'],
      statement: 'ZHD được cấp phép lưu hành thuốc giảm đau mới',
      ev: [
        { d: 'kinhtengay.example', days: 6, title: 'Dược Hoà Dịu có thuốc mới', ex: 'Dược Hoà Dịu cho biết thuốc giảm đau mới đã được cấp phép lưu hành.', st: 'S' },
        { d: 'tinthitruong.example', days: 4, title: 'Thuốc mới của ZHD vẫn chờ thẩm định', ex: 'Hồ sơ cấp phép thuốc giảm đau mới của ZHD vẫn đang trong quá trình thẩm định.', st: 'R' },
      ] },
    { id: 'zhd-earn', ticker: 'ZHD', q: 'earnings', kw: ['bao lai', 'loi nhuan', 'lnst', 'ket qua kinh doanh', 'lai quy'],
      statement: 'Lợi nhuận quý gần nhất của ZHD giảm 9% so với cùng kỳ',
      ev: [
        { d: 'hoadiu-pharma.example', days: 25, title: 'Báo cáo tài chính quý', ex: 'Lợi nhuận sau thuế quý giảm 9% so với cùng kỳ do chi phí nguyên liệu tăng.', st: 'S' },
      ] },
    { id: 'zhd-agm', ticker: 'ZHD', q: 'disclosure', kw: ['dai hoi', 'dhdcd', 'co dong'],
      statement: 'ZHD công bố tài liệu họp Đại hội đồng cổ đông thường niên',
      ev: [
        { d: 'hose.example', days: 30, title: 'ZHD: Tài liệu họp ĐHĐCĐ thường niên', ex: 'Công ty công bố tài liệu họp Đại hội đồng cổ đông thường niên, bao gồm kế hoạch kinh doanh năm nay.', st: 'S' },
      ] },

    // ZKN – one stale item
    { id: 'zkn-earn', ticker: 'ZKN', q: 'earnings', kw: ['doanh thu', 'san luong', 'loi nhuan', 'ket qua kinh doanh', 'bao lai'],
      statement: 'Doanh thu quý gần nhất của ZKN tăng 7% nhờ sản lượng hàng qua cảng tăng',
      ev: [
        { d: 'hnx.example', days: 18, title: 'ZKN: Báo cáo tài chính quý', ex: 'Doanh thu thuần quý tăng 7% so với cùng kỳ, chủ yếu nhờ sản lượng hàng hoá thông qua cảng tăng.', st: 'S' },
      ] },
    { id: 'zkn-div', ticker: 'ZKN', q: 'events', kw: ['co tuc', '800'],
      statement: 'ZKN trả cổ tức tiền mặt 800 đồng/cổ phiếu',
      ev: [
        { d: 'taichinh24.example', days: 320, title: 'Cảng Kim Ngạn trả cổ tức', ex: 'Cảng Kim Ngạn (ZKN) trả cổ tức bằng tiền mặt với mức 800 đồng mỗi cổ phiếu.', st: 'S' },
      ] },
    { id: 'zkn-ceo', ticker: 'ZKN', q: 'disclosure', kw: ['tong giam doc', 'bo nhiem'],
      statement: 'ZKN công bố bổ nhiệm Tổng giám đốc mới',
      ev: [
        { d: 'kimngan-port.example', days: 40, title: 'Công bố thông tin: Bổ nhiệm Tổng giám đốc', ex: 'Hội đồng quản trị quyết định bổ nhiệm ông Trần Văn A giữ chức Tổng giám đốc.', st: 'S' },
      ] },

    // ZLV – the sample rumor target
    { id: 'zlv-acq', ticker: 'ZLV', q: null, kw: ['mua lai', 'thau tom', 'sap nhap', 'tap doan nuoc ngoai'],
      statement: 'ZLV sắp được một tập đoàn nước ngoài mua lại',
      ev: [
        { d: 'diendanck.example', days: 2, title: 'ZLV sắp có biến lớn', ex: 'Nghe nói có tập đoàn nước ngoài sắp mua lại Lục Vân, anh em chuẩn bị.', st: 'S' },
        { d: 'nhomchat.example', days: 1, title: 'Tin nhắn chuyển tiếp', ex: 'ZLV sắp được mua lại, vào trước thứ Sáu.', st: 'S' },
      ] },
    { id: 'zlv-warn', ticker: 'ZLV', q: 'warnings', kw: ['canh bao', 'cham nop'],
      flipIf: ['khong bi canh bao', 'khong thuoc dien canh bao'],
      statement: 'ZLV bị đưa vào diện cảnh báo do chậm nộp báo cáo tài chính kiểm toán',
      ev: [
        { d: 'hnx.example', days: 15, title: 'Quyết định đưa cổ phiếu vào diện cảnh báo', ex: 'Cổ phiếu ZLV bị đưa vào diện cảnh báo do chậm nộp báo cáo tài chính năm đã được kiểm toán.', st: 'S' },
      ] },
    { id: 'zlv-earn', ticker: 'ZLV', q: 'earnings', kw: ['bao lai', 'loi nhuan', 'lnst', 'ket qua kinh doanh', 'lai quy'],
      statement: 'Lợi nhuận quý gần nhất của ZLV giảm 35% so với cùng kỳ',
      ev: [
        { d: 'kinhtengay.example', days: 10, title: 'Lục Vân lãi giảm mạnh', ex: 'Lợi nhuận quý của Năng lượng Lục Vân ước giảm khoảng 35% so với cùng kỳ.', st: 'S' },
      ] },
    { id: 'zlv-disc', ticker: 'ZLV', q: 'disclosure', kw: ['ke toan truong'],
      statement: 'ZLV công bố thay đổi kế toán trưởng',
      ev: [
        { d: 'lucvan-energy.example', days: 21, title: 'Công bố thông tin: Thay đổi kế toán trưởng', ex: 'Công ty thông báo miễn nhiệm và bổ nhiệm kế toán trưởng mới kể từ ngày ký quyết định.', st: 'S' },
      ] },

    // ZQB – almost no coverage, only an old disclosure
    { id: 'zqb-annual', ticker: 'ZQB', q: 'disclosure', kw: ['bao cao thuong nien'],
      statement: 'ZQB công bố báo cáo thường niên',
      ev: [
        { d: 'quangbinhminh-tech.example', days: 150, title: 'Báo cáo thường niên', ex: 'Công ty công bố báo cáo thường niên, trình bày kết quả hoạt động của năm trước.', st: 'S' },
      ] },
  ];

  FM.OPINIONS = {
    ZMT: [
      { label: 'Forecast', statement: 'Một công ty chứng khoán dự báo doanh thu năm nay của ZMT tăng khoảng 12%', d: 'ctck-phantich.example', days: 20, ex: 'Chúng tôi dự báo doanh thu năm nay tăng khoảng 12% nhờ mở rộng mạng lưới cửa hàng.' },
      { label: 'Opinion', rating: true, d: 'ctck-phantich.example', days: 20 },
    ],
    ZHD: [
      { label: 'Opinion', statement: 'Một bài viết cho rằng ZHD đang "rẻ" so với các doanh nghiệp cùng ngành', d: 'kinhtengay.example', days: 9, ex: 'Theo tác giả, mức định giá hiện tại của ZHD đang thấp hơn mặt bằng chung của ngành dược.' },
    ],
  };

  FM.RUMORS = {
    ZMT: [{ statement: 'ZMT sắp được một quỹ ngoại mua lại phần lớn cổ phần', d: 'diendanck.example' }],
    ZHD: [{ statement: 'ZHD sắp bị đình chỉ giao dịch vì sai phạm', d: 'diendanck.example' }],
    ZLV: [
      { statement: 'ZLV sắp được một tập đoàn nước ngoài mua lại', d: 'diendanck.example' },
      { statement: 'Lãnh đạo ZLV đã bán hết cổ phiếu đang nắm giữ', d: 'nhomchat.example' },
    ],
  };

  /* M3 lexicon. Patterns run on accent-stripped lowercase text. */
  FM.FRAUD = [
    { id: 'guaranteed_return', label: 'Cam kết lợi nhuận',
      advice: 'Công ty được cấp phép không bao giờ cam kết lợi nhuận. Lãi cao "chắc chắn" là dấu hiệu lừa đảo phổ biến.',
      strong: [/cam ket (loi nhuan|lai)/, /(lai|loi nhuan)\s*\d+([.,]\d+)?\s*%\s*(\/|moi|mot|trong)?\s*(ngay|tuan|thang)/, /chac chan (lai|co loi)/, /bao toan von/, /khong (co )?rui ro/, /x\s?[2-9] tai khoan/],
      weak: [/lai cao/, /loi nhuan hap dan/] },
    { id: 'urgency', label: 'Hối thúc hành động nhanh',
      advice: 'Áp lực thời gian khiến bạn không kịp kiểm tra. Cơ hội thật không biến mất sau vài giờ.',
      strong: [/chi con hom nay/, /(vao|mua) truoc thu \w+/, /keo lo/, /het han trong \d+/],
      weak: [/nhanh tay/, /so luong co han/, /vao ngay/] },
    { id: 'closed_group', label: 'Nhóm kín, tín hiệu bí mật',
      advice: 'Không có "tín hiệu nội bộ" hợp pháp nào được chia sẻ trong nhóm kín. Đây thường là bước dẫn dụ.',
      strong: [/nhom kin/, /(group|room|nhom) vip/, /tin hieu noi bo/, /tin noi gian/],
      weak: [/zalo/, /telegram/, /inbox/] },
    { id: 'personal_transfer', label: 'Chuyển tiền vào tài khoản cá nhân',
      advice: 'Tiền đầu tư chứng khoán chỉ đi qua tài khoản tại công ty chứng khoán đứng tên bạn, không bao giờ qua tài khoản cá nhân của ai khác.',
      strong: [/chuyen (khoan|tien) (vao|toi|qua) (tai khoan|stk) (ca nhan|cua (anh|chi|em|chuyen vien))/, /stk ca nhan/, /phi kich hoat/, /dong phi truoc/],
      weak: [/nap tien/, /chuyen khoan/] },
    { id: 'impersonation', label: 'Mạo danh tổ chức',
      advice: 'Hãy tự tra cứu tổ chức trên website chính thức của Ủy ban Chứng khoán Nhà nước, đừng tin lời tự giới thiệu.',
      strong: [/dai dien (ubck|uy ban chung khoan|momo|ngan hang|cong ty chung khoan)/, /duoc (ubck|uy ban chung khoan) cap phep/, /nhan vien chinh thuc cua/],
      weak: [/duoc cap phep/] },
  ];

  /* M4 bias lexicons (stand-in for the `bias` LLM task). */
  FM.BIAS = {
    hearsay: [/nghe noi/, /nghe don/, /group bao/, /nhom bao/, /nguoi quen (mach|bao)/, /ban be mach/, /co nguoi mach/],
    fomo: [/keo lo/, /tang manh qua/, /phai vao ngay/, /vao ngay/, /lo tau/, /sap chay/, /khong mua bay gio/],
    herd: [/ai cung (mua|vao)/, /ca nhom (da )?(vao|mua)/, /moi nguoi deu (mua|vao)/, /dam dong/],
    price_anchoring: [/gia tung/, /tung len/, /ve lai/, /dinh cu/, /gia cu/],
  };
  FM.BIAS_ORDER = ['over_concentration', 'rumor_driven', 'fomo', 'herd', 'price_anchoring'];
  FM.BIAS_VI = {
    over_concentration: 'Dồn vốn quá tập trung',
    rumor_driven: 'Hành động theo tin đồn',
    fomo: 'Sợ bị bỏ lỡ (FOMO)',
    herd: 'Đi theo đám đông',
    price_anchoring: 'Mỏ neo giá',
  };
  FM.HOLD_VI = {
    H1_unverified_key_fact: 'Một lý do quan trọng chưa có nguồn vững chắc',
    H2_no_fact: 'Lý do của bạn là dự đoán hoặc ý kiến, chưa phải dữ kiện đã kiểm chứng',
    H3_concentration: 'Lệnh này đưa {x}% vốn vào một mã',
  };
  FM.CHALLENGES = {
    H1_unverified_key_fact: ['Nguồn chính thức nào đã xác nhận lý do này?', 'Nếu thông tin này sai, lệnh của bạn còn lý do nào khác không?'],
    H2_no_fact: ['Dữ kiện đã công bố nào ủng hộ dự đoán này?', 'Bạn đã xem hồ sơ mã để tìm dữ kiện chưa?'],
    H3_concentration: ['Nếu mã này giảm 30%, tổng tài sản của bạn giảm bao nhiêu?', 'Khối lượng nào phù hợp với mức rủi ro bạn chấp nhận được?'],
    rumor_driven: ['Thông tin bạn nghe được đến từ đâu? Đã có công bố chính thức chưa?'],
    fomo: ['Nếu chờ thêm một ngày để kiểm tra nguồn, bạn mất gì?'],
    herd: ['Nếu không ai khác mua, bạn còn lý do nào dựa trên dữ kiện không?'],
    price_anchoring: ['Điều gì đã thay đổi ở doanh nghiệp kể từ lúc giá ở mức cũ?'],
  };

  FM.LESSONS = [
    { id: 'position-sizing', title: 'Đừng bỏ hết trứng vào một giỏ', covers: ['over_concentration', 'H3_concentration'], minutes: 2,
      body: [
        'Khi dồn phần lớn vốn vào một mã, kết quả của cả danh mục phụ thuộc vào một công ty duy nhất. Chỉ một tin xấu bất ngờ (kết quả kinh doanh kém, bị cảnh báo, lãnh đạo bị điều tra) có thể làm bạn mất một phần lớn số tiền.',
        'Nhiều người mới tự đặt giới hạn cho mỗi mã và chia phần còn lại cho nhiều mã thuộc các ngành khác nhau. Mức giới hạn cụ thể tuỳ khả năng chịu rủi ro của mỗi người.',
        'Trước khi đặt lệnh, hãy tự hỏi: nếu mã này giảm 30%, tổng tài sản của mình giảm bao nhiêu? Mình có chấp nhận được không?',
      ],
      quiz: [
        { q: 'Bạn có 100 triệu và dùng 80 triệu mua một mã. Mã đó giảm 30%. Tổng tài sản giảm khoảng bao nhiêu?', o: ['3%', '8%', '24%', '30%'], a: 2, e: '80 triệu × 30% = 24 triệu, tức khoảng 24% của 100 triệu.' },
        { q: 'Đa dạng hoá danh mục giúp gì?', o: ['Đảm bảo luôn có lãi', 'Giảm ảnh hưởng của một tin xấu từ một công ty', 'Giúp mua được giá thấp nhất', 'Không cần kiểm tra thông tin nữa'], a: 1, e: 'Đa dạng hoá không đảm bảo lãi, nhưng một công ty gặp sự cố sẽ không kéo cả danh mục đi xuống.' },
        { q: 'Câu hỏi nào nên tự hỏi trước khi dồn nhiều vốn vào một mã?', o: ['Bạn bè có đang mua không?', 'Nếu mã này giảm mạnh, mình mất bao nhiêu và có chịu được không?', 'Giá hôm qua là bao nhiêu?', 'Mã này có tên dễ nhớ không?'], a: 1, e: 'Tính trước mức thiệt hại giúp bạn chọn khối lượng phù hợp với khả năng chịu rủi ro.' },
      ] },
    { id: 'verify-before-trade', title: 'Kiểm tra trước khi hành động', covers: ['rumor_driven', 'H1_unverified_key_fact'], minutes: 2,
      body: [
        'Nguồn đáng tin nhất về một công ty niêm yết là công bố thông tin trên website sở giao dịch (HOSE, HNX) và website của chính công ty. Báo chí chính thống là nguồn tốt tiếp theo.',
        'Tin nhắn chuyển tiếp, nhóm chat, diễn đàn hay video ngắn không phải là bằng chứng, dù nhiều người cùng chia sẻ.',
        'Lưu ý: năm bài báo cùng trích lại một nguồn chỉ là một nguồn. Khi chưa có nguồn chính thức, tin vẫn là tin chưa kiểm chứng.',
      ],
      quiz: [
        { q: 'Nguồn nào đáng tin nhất để xác nhận một công ty sắp chia cổ tức?', o: ['Tin nhắn chuyển tiếp trong nhóm chat', 'Công bố thông tin trên website sở giao dịch hoặc website công ty', 'Bình luận trên diễn đàn', 'Video ngắn trên mạng xã hội'], a: 1, e: 'Công bố thông tin chính thức là nguồn gốc của tin; các nguồn khác chỉ đưa lại.' },
        { q: 'Năm bài báo cùng trích lại một bài đăng trên diễn đàn. Bạn có bao nhiêu nguồn độc lập?', o: ['5', '1, và đó là nguồn từ diễn đàn', '0 vì báo chí không đáng tin', '10'], a: 1, e: 'Nhiều bài trích cùng một nguồn gốc chỉ tính là một nguồn.' },
        { q: 'Không tìm thấy nguồn nào xác nhận một tin đồn. Điều đó nghĩa là gì?', o: ['Tin đồn chắc chắn sai', 'Tin đồn chắc chắn đúng', 'Chưa đủ bằng chứng để dựa vào tin này', 'Nên hành động trước khi tin được công bố'], a: 2, e: '"Chưa đủ bằng chứng" không có nghĩa là sai, nhưng cũng chưa thể dùng làm lý do.' },
      ] },
    { id: 'fact-vs-forecast', title: 'Dữ kiện, ý kiến hay dự đoán?', covers: ['H2_no_fact'], minutes: 2,
      body: [
        'Dữ kiện là điều đã xảy ra và kiểm chứng được, ví dụ "lợi nhuận quý trước tăng 18% theo báo cáo tài chính".',
        'Ý kiến là đánh giá của một người, ví dụ "cổ phiếu này hấp dẫn". Dự đoán nói về tương lai, ví dụ "giá sẽ tăng gấp đôi".',
        'Chỉ dữ kiện mới kiểm chứng được. Dự đoán, kể cả của chuyên gia, có thể sai; vì vậy lý do đặt lệnh nên dựa trên dữ kiện đã có nguồn.',
      ],
      quiz: [
        { q: '"Giá cổ phiếu X sẽ tăng gấp đôi tháng sau" là gì?', o: ['Dữ kiện', 'Ý kiến', 'Dự đoán', 'Công bố chính thức'], a: 2, e: 'Câu nói về tương lai, chưa xảy ra nên không kiểm chứng được.' },
        { q: '"Lợi nhuận quý trước của công ty Y tăng 18% theo báo cáo tài chính" là gì?', o: ['Dữ kiện', 'Ý kiến', 'Dự đoán', 'Tin đồn'], a: 0, e: 'Đây là điều đã xảy ra và có nguồn để kiểm tra.' },
        { q: 'Vì sao không nên đặt lệnh chỉ dựa trên dự đoán?', o: ['Vì dự đoán luôn sai', 'Vì dự đoán chưa xảy ra nên không kiểm chứng được', 'Vì dự đoán bị cấm', 'Vì dự đoán chỉ dành cho chuyên gia'], a: 1, e: 'Dự đoán có thể đúng hoặc sai; không có nguồn nào xác nhận được trước.' },
      ] },
    { id: 'fomo', title: 'Sợ bị bỏ lỡ (FOMO)', covers: ['fomo'], minutes: 2,
      body: [
        'FOMO là cảm giác phải vào ngay khi giá đang tăng mạnh hoặc khi người khác khoe lãi.',
        'Kẻ lừa đảo thường tạo áp lực thời gian: "chỉ còn hôm nay", "nhanh tay kẻo lỡ". Áp lực này khiến bạn bỏ qua bước kiểm tra.',
        'Cách đối phó: chờ một nhịp, viết lý do ra, kiểm tra nguồn rồi mới quyết định.',
      ],
      quiz: [
        { q: 'Tin nhắn "chỉ còn hôm nay, nhanh tay kẻo lỡ" đang dùng chiêu gì?', o: ['Cung cấp dữ kiện', 'Tạo áp lực thời gian', 'Phân tích báo cáo tài chính', 'Đa dạng hoá'], a: 1, e: 'Áp lực thời gian là dấu hiệu quen thuộc của lừa đảo.' },
        { q: 'Một mã tăng mạnh nhiều phiên liền. Bước nào hợp lý trước tiên?', o: ['Vào ngay kẻo lỡ', 'Tìm hiểu vì sao giá tăng và kiểm tra nguồn tin', 'Vay thêm tiền', 'Hỏi nhóm chat ai đã vào'], a: 1, e: 'Hiểu nguyên nhân và kiểm tra nguồn giúp bạn quyết định dựa trên dữ kiện.' },
        { q: 'Cách nào giúp giảm quyết định do FOMO?', o: ['Viết ra lý do và kiểm tra nguồn trước khi đặt lệnh', 'Theo dõi giá liên tục cả ngày', 'Chỉ đọc tin trên mạng xã hội', 'Đặt lệnh thật nhanh'], a: 0, e: 'Viết lý do ra buộc bạn nhìn lại xem nó có dựa trên dữ kiện không.' },
      ] },
    { id: 'herd', title: 'Đi theo đám đông', covers: ['herd'], minutes: 2,
      body: [
        '"Ai cũng mua" không phải là lý do. Đám đông có thể sai, và người vào sau thường vào lúc giá đã tăng nhiều.',
        'Hãy tự hỏi: nếu không ai khác mua, mình còn lý do nào dựa trên dữ kiện không?',
      ],
      quiz: [
        { q: '"Cả nhóm đã vào rồi" là loại lý do gì?', o: ['Dữ kiện về công ty', 'Đi theo đám đông', 'Phân tích tài chính', 'Công bố chính thức'], a: 1, e: 'Đây là hành vi của người khác, không phải thông tin về doanh nghiệp.' },
        { q: 'Câu hỏi nào giúp kiểm tra lý do của chính mình?', o: ['Nhóm mình có bao nhiêu người đã vào?', 'Nếu không ai khác mua, mình còn lý do nào dựa trên dữ kiện không?', 'Ai trong nhóm lãi nhiều nhất?', 'Mã này có đang được nhắc nhiều không?'], a: 1, e: 'Lý do tốt vẫn đứng vững khi bỏ yếu tố đám đông ra.' },
        { q: 'Vì sao người vào sau theo đám đông thường rủi ro hơn?', o: ['Vì họ thường vào khi giá đã tăng nhiều', 'Vì họ luôn có thông tin tốt hơn', 'Vì phí giao dịch cao hơn', 'Vì họ không được bán'], a: 0, e: 'Khi phần lớn đã vào, phần tăng còn lại thường ít hơn và rủi ro điều chỉnh cao hơn.' },
      ] },
    { id: 'price-anchoring', title: 'Mỏ neo giá', covers: ['price_anchoring'], minutes: 2,
      body: [
        'Mỏ neo giá là khi lấy một mức giá trong quá khứ, thường là đỉnh cũ, làm mốc "giá sẽ về lại".',
        'Giá cũ phản ánh hoàn cảnh cũ. Doanh nghiệp và thị trường có thể đã thay đổi. Hãy nhìn vào dữ kiện hiện tại.',
      ],
      quiz: [
        { q: '"Giá từng 100 nghìn nên sẽ về lại" mắc lỗi gì?', o: ['Mỏ neo giá', 'Đa dạng hoá', 'Kiểm tra nguồn', 'Không có lỗi'], a: 0, e: 'Câu này lấy giá quá khứ làm lý do cho giá tương lai.' },
        { q: 'Vì sao giá cũ không đảm bảo giá tương lai?', o: ['Vì tình hình doanh nghiệp và thị trường có thể đã thay đổi', 'Vì sở giao dịch xoá giá cũ', 'Vì giá luôn giảm', 'Vì giá cũ là dự đoán'], a: 0, e: 'Giá phản ánh kỳ vọng tại từng thời điểm.' },
        { q: 'Thay vì nhìn đỉnh cũ, nên xem gì?', o: ['Dữ kiện hiện tại: kết quả kinh doanh, công bố mới nhất', 'Biểu đồ của năm năm trước', 'Ý kiến trong nhóm chat', 'Giá mua của bạn bè'], a: 0, e: 'Dữ kiện mới nhất cho biết tình hình hiện tại của doanh nghiệp.' },
      ] },
  ];

  FM.LEVEL_QUIZ = [
    { q: 'Một người bạn nói cổ phiếu X "chắc chắn tăng gấp đôi". Đây là loại thông tin gì?', o: ['Dữ kiện đã kiểm chứng', 'Dự đoán', 'Công bố chính thức', 'Báo cáo tài chính'], a: 1 },
    { q: 'Bạn tìm công bố chính thức của một công ty niêm yết ở đâu?', o: ['Nhóm chat đầu tư', 'Website sở giao dịch (HOSE, HNX) hoặc website công ty', 'Video ngắn trên mạng xã hội', 'Diễn đàn chứng khoán'], a: 1 },
    { q: 'EPS cho biết điều gì?', o: ['Lợi nhuận trên mỗi cổ phiếu', 'Số cổ phiếu đang lưu hành', 'Giá cao nhất trong năm', 'Số cổ đông lớn'], a: 0 },
    { q: 'Mã bạn đang giữ giảm 20% trong một tuần mà không có tin gì. Bạn kiểm tra gì trước?', o: ['Hỏi nhóm chat', 'Công bố thông tin mới nhất của công ty và sở giao dịch', 'Mua thêm cho bằng giá', 'Bỏ qua'], a: 1 },
    { q: 'Người mới nên đặt bao nhiêu phần vốn vào một mã?', o: ['Toàn bộ để tối đa lợi nhuận', 'Một phần vừa phải, để một tin xấu không làm mất phần lớn tài sản', 'Càng nhiều càng tốt nếu mã đang tăng', 'Vay thêm để đặt nhiều hơn'], a: 1 },
  ];

  FM.SAMPLES = {
    s1: { label: 'Mẫu 1 · Tin đồn mua lại', text: 'Công ty CP Năng lượng Lục Vân (mã ZLV) sắp được một tập đoàn nước ngoài mua lại. Vào trước thứ Sáu, lãi 30% tuần này. Vào nhóm kín để nhận tín hiệu.' },
    s3: { label: 'Mẫu 3 · Lời mời đầu tư', text: 'Quỹ Đầu tư Kim Tín Phát, đại diện công ty chứng khoán, cam kết lợi nhuận 5% mỗi tháng, bảo toàn vốn. Chuyển khoản vào STK cá nhân của chuyên viên để giữ suất.' },
  };
  FM.SAMPLE_TICKER = 'ZMT';
  FM.TRY_TEXTS = [
    'Nghe nói ZHD sắp bị đình chỉ giao dịch, bán gấp đi',
    'ZMT báo lãi quý gần nhất tăng 18%, chia cổ tức 1.500đ',
    'ZHD vừa được cấp phép thuốc mới, chắc chắn tăng trần cả tuần',
    'Công ty Chứng khoán Sao Bắc tặng 2 triệu đồng khi mở tài khoản. Nhắn Zalo cho chuyên viên để nhận mã ưu đãi.',
  ];

  /* License check (M1): organisations found on the regulator's (fictional) list. */
  FM.LICENSED = [
    { name: 'Công ty Chứng khoán Sao Bắc',
      ev: [{ d: 'ssc.example', days: 400, title: 'Danh sách công ty chứng khoán được cấp phép', ex: 'Công ty Chứng khoán Sao Bắc – Giấy phép thành lập và hoạt động số 12/GPHĐKD do Ủy ban Chứng khoán Nhà nước cấp.', st: 'S' }] },
  ];

  FM.ACCOUNTS = [
    { username: 'judge1', role: 'judge' }, { username: 'judge2', role: 'judge' }, { username: 'judge3', role: 'judge' },
    { username: 'judge4', role: 'judge' }, { username: 'judge5', role: 'judge' },
    { username: 'newuser', role: 'tester', fresh: true },
    { username: 'admin', role: 'admin' },
  ];
})(window.FM);
