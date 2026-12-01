> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M3 – Fraud signal check

**Priority:** Must · **Depends on:** runs inside every M1 text verification

## Purpose

Flag the patterns of investment scams in any pasted text, even when no source about it exists and even when no LLM is available. Each signal points to the sentence where it was found.

## Signal catalog

Stored in `content/fraud_signals.yaml`. Patterns are regular expressions matched on lowercase text, both with and without Vietnamese accents. **Strong** patterns count on their own. **Weak** patterns count only when the text also has a strong hit, or when the LLM pass confirms them.

| id | Signal | Strong patterns | Weak patterns |
| --- | --- | --- | --- |
| `guaranteed_return` | Guaranteed or unrealistic returns | `cam kết (lợi nhuận\|lãi)`, `(lãi\|lợi nhuận)\s*\d+([.,]\d+)?\s*%\s*(\/\|mỗi\|một\|trong)?\s*(ngày\|tuần\|tháng)`, `chắc chắn (lãi\|có lời)`, `bảo toàn vốn`, `không (có )?rủi ro`, `x\s?[2-9] tài khoản` | `lãi cao`, `lợi nhuận hấp dẫn` |
| `urgency` | Pressure to act fast | `chỉ còn hôm nay`, `(vào\|mua) trước thứ \w+`, `kẻo lỡ`, `hết hạn trong \d+` | `nhanh tay`, `số lượng có hạn`, `vào ngay` |
| `closed_group` | Closed groups or secret tips | `nhóm kín`, `(group\|room\|nhóm) vip`, `tín hiệu nội bộ`, `tin nội gián` | `zalo`, `telegram`, `inbox` |
| `personal_transfer` | Transfers to personal accounts | `chuyển (khoản\|tiền) (vào\|tới\|qua) (tài khoản\|stk) (cá nhân\|của (anh\|chị\|em\|chuyên viên))`, `stk cá nhân`, `phí kích hoạt`, `đóng phí trước` | `nạp tiền`, `chuyển khoản` |
| `impersonation` | Claims to represent an organisation | `đại diện (ubck\|ủy ban chứng khoán\|momo\|ngân hàng\|công ty chứng khoán)`, `được (ubck\|ủy ban chứng khoán) cấp phép`, `nhân viên chính thức của` | `được cấp phép` |

Each signal also has a Vietnamese label and static advice (for example "Công ty được cấp phép không bao giờ cam kết lợi nhuận.").

## Logic

1. **Split sentences** (code): the shared splitter from M1 (never splits between digits), plus line breaks and emoji bullets. Number from 0; keep each sentence's original text.
2. **Lexicon pass** (code): each pattern hit gives `{signal, sentence_index, matched_text, strength, source: "lexicon"}`.
3. **LLM pass** (task `fraud`, user text): input is the numbered sentences and the catalog (ids and descriptions). Output:

```json
{ "signals": [ { "signal": "urgency", "sentence_index": 2, "quote": "exact words from that sentence" } ] }
```

4. **Validate** (code): drop LLM items whose `signal` is not in the catalog, whose `sentence_index` does not exist, or whose `quote` is not a substring of that sentence.
5. **Merge** (code):
   - Keep all strong lexicon hits and all valid LLM items.
   - Keep weak lexicon hits only if there is at least one strong hit in the text, or the LLM reported the same signal in the same sentence.
   - De-duplicate by `(signal, sentence_index)`.
6. **Result level** (code), by number of distinct signals:

| Distinct signals | Level | Text shown |
| --- | --- | --- |
| 0 | `none_found` | "Không thấy dấu hiệu lừa đảo quen thuộc. Điều này không chứng minh tin nhắn là an toàn." |
| 1 | `caution` | "Có 1 dấu hiệu cần cảnh giác." |
| ≥ 2 | `high_risk` | "Tin nhắn này giống mô típ lừa đảo đầu tư thường gặp." |

**Early result:** the lexicon pass takes milliseconds, so its result (merge rules applied to lexicon hits only) is sent at once as the `fraud` event with `stage: "quick"`. The UI shows it on the progress screen, labelled "Kết quả sơ bộ". The merged result follows as `stage: "final"` and replaces it. The final result can add signals from the LLM pass and keep weak hits the LLM confirmed; it never drops a strong lexicon hit.

**No LLM available:** the lexicon result alone is shown, with `quick_check_only = true` and the note "Kiểm tra nhanh bằng từ khoá". M3 never waits for or fails with the rest of the run: if the run ends `busy` or `failed`, the fraud result is still stored and shown.

## Output (part of the M1 report)

```json
{
  "fraud": {
    "level": "high_risk",
    "signals": [
      { "signal": "guaranteed_return", "label": "Cam kết lợi nhuận", "sentence_index": 0,
        "sentence": "...", "matched_text": "lãi 30% tuần", "source": "lexicon" }
    ],
    "advice": ["static text per signal found"],
    "quick_check_only": false
  }
}
```

## Data

`fraud_signal` rows per verification. Used in the Journey timeline (M7).

## UI

- Card above the claims in the M1 report, coloured by level. During the run the same card sits on top of the progress screen (early result).
- Each signal: label, the sentence with the matched words highlighted, static advice.
- Footer: "Công cụ này tìm các mô típ thường gặp, không thể chứng minh một tin nhắn là an toàn."

## Edge cases

| Case | Behaviour |
| --- | --- |
| Text has no sentence punctuation | Whole text is one sentence |
| Same phrase triggers two signals | Both shown, same sentence highlighted |
| News text mentions "Zalo" or "chuyển khoản" | Weak only, no strong hit, LLM silent → not flagged |
| Legitimate message using "cam kết" in another sense | May be flagged; the wording ("dấu hiệu cần cảnh giác", never "lừa đảo") keeps this acceptable |

## Acceptance tests

- [ ] Every pasted text gets a fraud result, including when no source is found and when no LLM pool is available.
- [ ] Each signal shows the sentence it was found in (validator unit tests: bad index, bad quote, unknown signal are dropped).
- [ ] Lexicon unit tests: "lãi 30% tuần này", "lãi 5%/tháng", "lợi nhuận 2,5% mỗi ngày" all hit `guaranteed_return`; "Zalo" alone in a news paragraph does not flag.
- [ ] Sample 1 triggers `guaranteed_return`, `urgency` and `closed_group`; sample 3 triggers `guaranteed_return`, `personal_transfer` and `impersonation` (lexicon only, no LLM).
- [ ] The `quick` result is emitted before the first claim verdict, and every strong signal in it is still in the `final` result.
- [ ] A neutral news paragraph returns `none_found` with the "không chứng minh … an toàn" text.
