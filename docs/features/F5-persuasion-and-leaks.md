# F5 – Persuasion signals and purported leaks

**SPEC:** §4.5, §7 · **Depends on:** F4 (`extract` output) · **Used by:** F3

## Purpose

Point out, with the exact words from the input, the techniques a message uses to push the reader to act, and handle “inside information” claims honestly: a missing public announcement neither proves nor disproves them. This is the anti-fraud support of the release. It never labels a person as a fraudster and produces no combined risk score.

## Signal types

Fixed list; anything else is dropped.

| Type | Meaning | Example spans | Fixed explanation key |
| --- | --- | --- | --- |
| `exclusivity` | Information claimed to be available only to a few | “tin nội bộ”, “chỉ nhóm mình biết” | `signal.exclusivity` |
| `secrecy` | Asks the reader to keep it secret | “đừng chia sẻ ra ngoài” | `signal.secrecy` |
| `urgency` | Pressure to act fast | “chỉ còn hôm nay”, “vào ngay kẻo lỡ” | `signal.urgency` |
| `guarantee` | A promised or certain return | “cam kết lãi 30%/tháng”, “chắc chắn x2” | `signal.guarantee` |
| `claimed_authority` | Claims to represent or be approved by an organisation | “đại diện công ty chứng khoán”, “được UBCK cấp phép” | `signal.claimed_authority` |
| `payment_request` | Asks for money, a fee or a transfer | “chuyển khoản phí kích hoạt”, “nạp tiền vào tài khoản này” | `signal.payment_request` |

Each explanation is a fixed, neutral sentence about the technique, for example `signal.guarantee`: “Lợi nhuận được hứa chắc chắn. Các khoản đầu tư thật đều có rủi ro, và lời hứa không phải bằng chứng.” Explanations never say the sender is a fraudster.

## Detection and validation

Signals come from the same `extract` call (F4):

```json
{ "type": "urgency", "span": "chỉ còn hôm nay", "endorsed": true }
```

Code keeps a signal only if:

1. `type` is in the list above.
2. `span` is found in the input by the shared span matching rule (features README); the input's own substring is stored and highlighted.
3. `endorsed = true`: the message itself uses the technique. Neutral reporting (“công an cảnh báo các nhóm hứa lãi 30%”) or a quotation that rejects a promise must be `endorsed = false` and is dropped.
4. It is not a duplicate of a kept signal with the same type and span.

At most 6 signals *(config)* are shown, in input order. Signals never change any verdict, coverage or status.

## Display

- Section title `signal.section`: “Cách nội dung này thúc giục bạn”.
- Each signal: the label, the input span highlighted in quotation style, the fixed explanation.
- If no signal is kept: `signal.none`: “Không thấy kỹ thuật thúc giục quen thuộc trong nội dung này. Điều này không chứng minh nội dung đáng tin.”
- Footer: `signal.footer`: “Các dấu hiệu này mô tả cách viết, không kết luận ai là người lừa đảo.”

## Purported leaks

A purported leak is a Fact with `status = alleged`, or any checked Fact in a text that also has a kept `exclusivity` or `secrecy` signal.

Rules (SPEC §4.5):

- Separate the parts in the report: the alleged event (a Fact, checked if selected), the claimed exclusive access (a signal, never checked), the future return (a Forecast, no verdict) and the request to act (a signal such as `urgency` or `payment_request`).
- The claim's `leak_note_key` carries the note below (null otherwise).
- If such a Fact ends `not_enough_evidence`, show `leak.unresolved`: “Chưa có đủ bằng chứng công khai để xác nhận hoặc bác bỏ thông tin này tại thời điểm kiểm tra.” instead of the generic uncertainty line.
- A missing announcement is never counter-evidence (F4 rule).
- If the event is `confirmed`, show `leak.confirmed_note`: “Sự kiện đã được xác nhận không chứng minh người gửi biết trước, cũng không đảm bảo lợi nhuận đã hứa.”
- Never ask the user for confidential documents, the source's identity or access to private groups.

## Consequence question

When at least one Fact is `not_enough_evidence` or a `guarantee`/`payment_request` signal is kept, the report sets `consequence_question: true` and the page offers one optional, fixed question under the claims: `leak.consequence_question`: “Nếu thông tin này sai, bạn có thể mất gì?” It is a prompt for the reader's own thinking: no input box is required, nothing is sent to the server.

## Acceptance tests

- [ ] Each signal type is kept for its example span in a fixture (mocked `extract`).
- [ ] A span not present in the input is dropped.
- [ ] A news-style warning quoting “cam kết lãi 30%” with `endorsed = false` produces no `guarantee` signal.
- [ ] An unknown type (“fraud_score”) is dropped.
- [ ] Signals do not change any verdict (same report with and without signals has identical verdicts).
- [ ] An alleged event with no announcement shows `leak.unresolved`, not “Bị bác bỏ”.
- [ ] A confirmed event with an exclusivity signal shows `leak.confirmed_note`.
- [ ] No UI text calls the sender a fraudster or shows a risk score.
