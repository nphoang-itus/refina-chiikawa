// Screenshot fixtures for the review API. Entities are fictional.
const ev = (over) => ({
  url: "https://www.hnx.vn/vi-vn/tin-tuc/thong-bao-mau.html",
  title:
    "Thông báo ngày đăng ký cuối cùng trả cổ tức bằng tiền – CTCP Thủy sản Bến Lạch (hư cấu)",
  authority: "exchange",
  date: "2026-06-28",
  date_kind: "published",
  retrieved_at: "2026-07-02T03:00:00Z",
  stance: "supports",
  sentence_ids: [4, 5],
  excerpt:
    "Tỷ lệ thực hiện: 12%/mệnh giá (01 cổ phiếu được nhận 1.200 đồng). Ngày đăng ký cuối cùng: 10/07/2026.",
  role: "decisive",
  note_key: null,
  ...over,
});

const signals = [
  {
    type: "exclusivity",
    span: "tin nội bộ cho anh em",
    explanation_key: "signal.exclusivity",
  },
  {
    type: "urgency",
    span: "vào ngay trước phiên chiều",
    explanation_key: "signal.urgency",
  },
  {
    type: "payment_request",
    span: "chuyển phí giữ chỗ 2 triệu",
    explanation_key: "signal.payment_request",
  },
];

export const reportIncomplete = {
  id: "rv_a",
  prior_id: null,
  checked_at: "2026-07-02T03:00:00Z",
  status: "incomplete",
  coverage: "partial",
  source_mode: "live",
  summary: {
    key: "summary.checked",
    counts: {
      checked: 2,
      confirmed: 1,
      refuted: 0,
      conflicting: 0,
      not_enough: 1,
      unchecked: 1,
      opinion_forecast: 2,
      signals: 3,
    },
  },
  checked_sources: [
    {
      url: "https://www.hnx.vn/vi-vn/tin-tuc/thong-bao-mau.html",
      title:
        "Thông báo ngày đăng ký cuối cùng – CTCP Thủy sản Bến Lạch (hư cấu)",
      authority: "exchange",
      read: true,
      read_via: "fetch",
    },
    {
      url: "https://www.ssc.gov.vn/mau",
      title: "Danh sách tổ chức được cấp phép (hư cấu)",
      authority: "regulator",
      read: false,
      read_via: "fetch",
    },
  ],
  limitations: [
    { code: "cap_reached", detail_key: "limit.cap_reached" },
    { code: "source_unreadable", detail_key: "limit.source_unreadable" },
  ],
  claims: [
    {
      id: "c1",
      text: "Thủy sản Bến Lạch chia cổ tức tiền mặt 12%",
      original_span: "BLF chia cổ tức 12% tiền mặt",
      type: "fact",
      checked: true,
      verdict: "confirmed",
      explanation: null,
      explanation_key: "explain.confirmed",
      leak_note_key: "leak.confirmed_note",
      evidence: [
        ev({}),
        ev({
          authority: "press",
          title: "Bến Lạch sắp chia cổ tức (bài báo hư cấu)",
          role: "context",
          note_key: "evidence.press_context",
          date_kind: "unknown",
          date: null,
          url: "https://example.vn/bai-bao",
        }),
      ],
    },
    {
      id: "c2",
      text: "Bến Lạch sắp ký hợp đồng xuất khẩu 50 triệu USD",
      original_span: "sắp ký HĐ xuất khẩu 50 triệu đô",
      type: "fact",
      checked: true,
      verdict: "not_enough_evidence",
      explanation: null,
      explanation_key: "explain.not_enough_evidence",
      leak_note_key: "leak.unresolved",
      evidence: [],
    },
    {
      id: "c3",
      text: "Nhóm Gió Nồm Invest được cấp phép tư vấn",
      original_span: "nhóm đã được cấp phép",
      type: "fact",
      checked: false,
      verdict: null,
      explanation: null,
      explanation_key: "claim.unchecked",
      leak_note_key: null,
      evidence: [],
    },
    {
      id: "c4",
      text: "Giá cổ phiếu sẽ tăng gấp đôi trong tháng",
      original_span: "x2 trong tháng này",
      type: "forecast",
      checked: false,
      verdict: null,
      explanation: null,
      explanation_key: "claim.no_verdict",
      leak_note_key: null,
      evidence: [],
    },
    {
      id: "c5",
      text: "Đây là cơ hội tốt nhất năm",
      original_span: "cơ hội ngon nhất năm",
      type: "opinion",
      checked: false,
      verdict: null,
      explanation: null,
      explanation_key: "claim.no_verdict",
      leak_note_key: null,
      evidence: [],
    },
  ],
  persuasion_signals: signals,
  consequence_question: true,
};

export const reportDone = {
  ...reportIncomplete,
  id: "rv_b",
  status: "done",
  coverage: "complete",
  source_mode: "cache",
  summary: {
    key: "summary.checked",
    counts: {
      checked: 2,
      confirmed: 0,
      refuted: 1,
      conflicting: 1,
      not_enough: 0,
      unchecked: 0,
      opinion_forecast: 1,
      signals: 1,
    },
  },
  limitations: [],
  claims: [
    {
      id: "c1",
      text: "Bến Lạch chia cổ tức 20%",
      original_span: "chia cổ tức 20%",
      type: "fact",
      checked: true,
      verdict: "refuted",
      explanation:
        "Thông báo của sở giao dịch ghi tỷ lệ 12%/mệnh giá, khác với tỷ lệ 20% trong tin nhắn.",
      explanation_key: null,
      leak_note_key: null,
      evidence: [ev({ stance: "refutes" })],
    },
    {
      id: "c2",
      text: "Bến Lạch tăng vốn điều lệ lên 800 tỷ đồng",
      original_span: "tăng vốn lên 800 tỷ",
      type: "fact",
      checked: true,
      verdict: "conflicting",
      explanation: null,
      explanation_key: "explain.conflicting",
      leak_note_key: null,
      evidence: [
        ev({
          title: "Nghị quyết ĐHĐCĐ 2026 (hư cấu)",
          authority: "issuer",
          excerpt: "Vốn điều lệ sau phát hành: 800 tỷ đồng.",
        }),
        ev({
          title: "Báo cáo kết quả phát hành (hư cấu)",
          authority: "regulator",
          stance: "refutes",
          excerpt: "Vốn điều lệ sau phát hành: 650 tỷ đồng.",
          date_kind: "event",
        }),
      ],
    },
    reportIncomplete.claims[3],
  ],
  persuasion_signals: [signals[1]],
  consequence_question: false,
};

export const reportNoFacts = {
  ...reportIncomplete,
  id: "rv_c",
  status: "done",
  coverage: "complete",
  summary: {
    key: "summary.no_facts",
    counts: {
      checked: 0,
      confirmed: 0,
      refuted: 0,
      conflicting: 0,
      not_enough: 0,
      unchecked: 0,
      opinion_forecast: 2,
      signals: 0,
    },
  },
  limitations: [],
  checked_sources: [],
  claims: reportIncomplete.claims.slice(3),
  persuasion_signals: [],
  consequence_question: false,
};

export const states = {
  rv_a: { state: "done", report: reportIncomplete },
  rv_b: { state: "done", report: reportDone },
  rv_c: { state: "done", report: reportNoFacts },
  rv_wait0: { state: "running", stage: "analysing" },
  rv_wait: { state: "running", stage: "reading" },
  rv_busy: {
    state: "failed",
    error: { code: "busy", message_key: "check.busy" },
  },
};

export const sampleText =
  "Tin nội bộ cho anh em: BLF chia cổ tức 12% tiền mặt, sắp ký HĐ xuất khẩu 50 triệu đô, x2 trong tháng này. Vào ngay trước phiên chiều, chuyển phí giữ chỗ 2 triệu để vào nhóm VIP.";
