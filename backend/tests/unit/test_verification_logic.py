from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.config import SourceConfig
from app.text.sentences import split_sentences
from app.verification.evidence import Judgement
from app.verification.extract import (
    ExtractedClaim,
    ExtractedSignal,
    ExtractOutput,
    OutOfScopeLanguage,
    check_extraction,
)
from app.verification.report import (
    Progress,
    RunResult,
    SourceAttempt,
    build_report,
    coverage,
    limitation_codes,
    status,
    summary,
)
from app.verification.select_facts import select_facts
from app.verification.signals import (
    check_signals,
    leak_note_key,
    show_consequence_question,
)
from app.verification.validate import Document, covers_entity, validate
from app.verification.verdict import verdict

NOW = datetime(2026, 12, 2, 3, 0, tzinfo=UTC)
TEXT = (
    "Tin nội bộ: Công ty CP Ví Dụ Xanh (XDX) sẽ chia cổ tức 12% bằng tiền. "
    "Chỉ nhóm mình biết, đừng chia sẻ ra ngoài. Cổ phiếu chắc chắn x2 trong 3 tháng. "
    "Chuyển khoản phí giữ chỗ vào tài khoản của nhóm."
)


def claim(span: str, type_: str = "fact", **extra: Any) -> ExtractedClaim:
    fields: dict[str, Any] = {
        "text": span,
        "span": span,
        "type": type_,
        "entity": "Công ty CP Ví Dụ Xanh",
        "event": "chia cổ tức",
        "event_time": None,
        "status": "none",
        "qualifiers": [],
        "central": True,
        "keywords": ["Ví Dụ Xanh", "cổ tức"],
    }
    fields.update(extra)
    return ExtractedClaim(**fields)


def extraction(
    *claims: ExtractedClaim, signals: tuple[ExtractedSignal, ...] = ()
) -> Any:
    output = ExtractOutput(language="vi", claims=list(claims), signals=list(signals))
    return check_extraction(TEXT, output, max_claims=8)


# --- extract checks (F4 step 1) ---------------------------------------------


def test_spans_are_located_dropped_and_returned_in_input_words() -> None:
    result = extraction(
        claim("CHUYEN KHOAN PHI GIU CHO", "opinion"),
        claim("công ty cp ví dụ xanh (xdx) sẽ chia cổ tức 12%"),
        claim("không có trong tin nhắn"),
    )
    assert [c.span for c in result.claims] == [
        "Công ty CP Ví Dụ Xanh (XDX) sẽ chia cổ tức 12%",
        "Chuyển khoản phí giữ chỗ",
    ]
    assert [c.id for c in result.claims] == ["c1", "c2"]
    assert result.limitations == ("claim_dropped",)


def test_tone_mark_placement_still_matches() -> None:
    output = ExtractOutput(
        language="vi", claims=[claim("Hoà Phát", entity="Hòa Phát")], signals=[]
    )
    result = check_extraction("Tập đoàn Hòa Phát công bố.", output, max_claims=8)
    assert result.claims[0].span == "Hòa Phát"


def test_claims_truncated_and_language() -> None:
    spans = ["Tin nội bộ", "Chỉ nhóm mình biết", "Cổ phiếu chắc chắn x2"]
    output = ExtractOutput(language="vi", claims=[claim(s) for s in spans], signals=[])
    result = check_extraction(TEXT, output, max_claims=2)
    assert [c.span for c in result.claims] == spans[:2]
    assert result.limitations == ("claims_truncated",)
    with pytest.raises(OutOfScopeLanguage):
        check_extraction(TEXT, output.model_copy(update={"language": "en"}), 8)


# --- select Facts (F4 step 2) -------------------------------------------------


def test_central_facts_first_and_cap() -> None:
    result = extraction(
        claim("Tin nội bộ", central=False),
        claim("Công ty CP Ví Dụ Xanh"),
        claim("chia cổ tức 12%"),
        claim("Cổ phiếu chắc chắn x2", "forecast"),
        claim("Chuyển khoản phí giữ chỗ"),
    )
    selection = select_facts(result.claims, max_checked=2)
    assert [c.span for c in selection.checked] == [
        "Công ty CP Ví Dụ Xanh",
        "chia cổ tức 12%",
    ]
    assert [c.span for c in selection.unchecked] == [
        "Chuyển khoản phí giữ chỗ",
        "Tin nội bộ",
    ]
    assert selection.limitations == ("cap_reached",)
    assert all(c.type == "fact" for c in selection.checked + selection.unchecked)


# --- evidence validation (F4 step 6) -----------------------------------------


def source(domain: str, authority: str = "exchange", **extra: Any) -> SourceConfig:
    scope = {"issuer": "issuer", "press": "context_only"}.get(authority, "market")
    return SourceConfig.model_validate(
        {
            "domain": domain,
            "authority": authority,
            "scope": scope,
            "formats": ["html"],
            **extra,
        }
    )


ISSUER = source(
    "vidu-xanh.vn",
    "issuer",
    entity={
        "name": "Công ty Cổ phần Ví Dụ Xanh",
        "aliases": ["Ví Dụ Xanh"],
        "ticker": "XDX",
    },
)
DOC_TEXT = (
    "Thông báo trả cổ tức năm 2025.\n"
    "Công ty Cổ phần Ví Dụ Xanh trả cổ tức bằng tiền.\n"
    "Tỷ lệ thực hiện: 12%/cổ phiếu.\n"
    "Ngày đăng ký cuối cùng: 10/07/2026.\n"
    "Tin khác: báo cáo quý 3."
)


def document(
    doc_id: str, src: SourceConfig, url: str | None = None, **extra: Any
) -> Document:
    fields: dict[str, Any] = {
        "id": doc_id,
        "url": url or f"https://{src.domain}/{doc_id}",
        "title": f"Tài liệu {doc_id}",
        "source": src,
        "date": date(2026, 7, 2),
        "retrieved_at": NOW,
        "text": DOC_TEXT,
        "sentences": tuple(split_sentences(DOC_TEXT)),
    }
    fields.update(extra)
    return Document(**fields)


def judge(
    doc_id: str, ids: list[int], stance: str = "supports", **extra: Any
) -> Judgement:
    fields: dict[str, Any] = {
        "fact_id": "c1",
        "doc_id": doc_id,
        "stance": stance,
        "sentence_ids": ids,
        "same_entity": True,
        "same_event": True,
        "time_match": "yes",
        "supersedes_doc_id": None,
    }
    fields.update(extra)
    return Judgement(**fields)


# No figures, so the tests of other rules may quote any sentence.
FACT = extraction(claim("sẽ chia cổ tức", entity="XDX")).claims


def run(docs: list[Document], judgements: list[Judgement], fact: Any = FACT) -> Any:
    return validate(
        fact, tuple(docs), judgements, max_sentence_ids=3, excerpt_max_chars=400
    )


def decisive(result: Any) -> list[Any]:
    return [i for i in result.evidence.get("c1", ()) if i.role == "decisive"]


def test_runs_of_consecutive_ids_become_separate_items() -> None:
    result = run([document("d1", source("hnx.vn"))], [judge("d1", [3, 1, 2])])
    assert [i.sentence_ids for i in decisive(result)] == [(1, 2, 3)]
    result = run([document("d1", source("hnx.vn"))], [judge("d1", [0, 1, 4])])
    items = decisive(result)
    assert [i.sentence_ids for i in items] == [(0, 1), (4,)]
    assert items[0].excerpt == (
        "Thông báo trả cổ tức năm 2025. Công ty Cổ phần Ví Dụ Xanh trả cổ tức bằng tiền."
    )
    assert items[1].excerpt == "Tin khác: báo cáo quý 3."


@pytest.mark.parametrize("ids", [[], [9], [-1], [0, 1, 2, 3], [1, 1]])
def test_bad_sentence_ids_are_dropped(ids: list[int]) -> None:
    result = run([document("d1", source("hnx.vn"))], [judge("d1", ids)])
    assert result.evidence == {}
    assert result.bad_sentence_ids == 1


def test_excerpt_is_cut_at_a_sentence_boundary() -> None:
    result = validate(
        FACT,
        (document("d1", source("hnx.vn")),),
        [judge("d1", [1, 2, 3])],
        max_sentence_ids=3,
        excerpt_max_chars=80,
    )
    (item,) = decisive(result)
    assert item.sentence_ids == (1, 2)
    assert (
        item.excerpt
        == "Công ty Cổ phần Ví Dụ Xanh trả cổ tức bằng tiền. Tỷ lệ thực hiện: 12%/cổ phiếu."
    )


@pytest.mark.parametrize(
    ("judgement_extra", "doc_extra", "note"),
    [
        ({"same_entity": False}, {}, None),
        ({"same_event": False}, {}, None),
        ({"time_match": "no"}, {}, "evidence.time_mismatch"),
        ({}, {"date": None}, "evidence.date_unknown"),
    ],
)
def test_wrong_entity_event_or_date_is_context(
    judgement_extra: dict[str, Any], doc_extra: dict[str, Any], note: str | None
) -> None:
    fact = extraction(
        claim("sẽ chia cổ tức 12% bằng tiền", entity="XDX", event_time="năm 2025")
    ).claims
    result = run(
        [document("d1", source("hnx.vn"), **doc_extra)],
        [judge("d1", [2], **judgement_extra)],
        fact,
    )
    (item,) = result.evidence["c1"]
    assert (item.role, item.note_key) == ("context", note)
    assert verdict(i.stance for i in decisive(result)) == "not_enough_evidence"


def test_undated_source_decides_a_fact_that_is_not_time_sensitive() -> None:
    result = run([document("d1", source("hnx.vn"), date=None)], [judge("d1", [2])])
    assert len(decisive(result)) == 1


@pytest.mark.parametrize(
    "entity", ["XDX", "Ví Dụ Xanh", "CTCP Ví Dụ Xanh", "công ty vi du xanh"]
)
def test_issuer_matches_by_name_alias_or_ticker(entity: str) -> None:
    assert covers_entity(ISSUER, entity)


def test_unmatched_issuer_is_context_and_market_scope_covers_all() -> None:
    assert not covers_entity(ISSUER, "Công ty Cổ phần Khác")
    assert not covers_entity(ISSUER, None)
    assert covers_entity(source("hnx.vn"), "Bất kỳ")
    fact = extraction(
        claim("sẽ chia cổ tức 12% bằng tiền", entity="Công ty Khác")
    ).claims
    result = run([document("d1", ISSUER)], [judge("d1", [2])], fact)
    (item,) = result.evidence["c1"]
    assert (item.role, item.note_key) == ("context", "evidence.out_of_scope_entity")


def test_press_only_is_context_and_never_decides() -> None:
    press = source("bao.example.vn", "press")
    result = run([document("d1", press)], [judge("d1", [2])])
    (item,) = result.evidence["c1"]
    assert (item.role, item.note_key) == ("context", "evidence.press_context")
    assert verdict(i.stance for i in decisive(result)) == "not_enough_evidence"


def test_same_excerpt_on_two_pages_is_shown_once() -> None:
    docs = [document("d1", source("hnx.vn")), document("d2", ISSUER)]
    result = run(docs, [judge("d1", [2]), judge("d2", [2])])
    (item,) = decisive(result)
    assert item.doc_id == "d1"
    assert item.note_key == "evidence.same_origin"
    assert result.duplicate_doc_ids == {"d2"}


def test_same_url_counts_once_but_a_page_with_its_own_excerpt_is_not_a_copy() -> None:
    docs = [
        document("d1", source("hnx.vn"), url="https://hnx.vn/a"),
        document("d2", source("hnx.vn"), url="https://hnx.vn/a"),
        document("d3", ISSUER),
    ]
    result = run(docs, [judge("d1", [1]), judge("d2", [3]), judge("d3", [1, 4])])
    assert [(i.doc_id, i.sentence_ids) for i in decisive(result)] == [
        ("d1", (1,)),
        ("d3", (4,)),
    ]
    assert result.duplicate_doc_ids == {"d2"}


def test_explicit_supersede_with_later_date_turns_older_into_context() -> None:
    docs = [
        document("d1", source("vsdc.vn", "depository"), date=date(2026, 9, 9)),
        document("d2", source("vsdc.vn", "depository"), date=date(2026, 10, 21)),
    ]
    judgements = [
        judge("d1", [2], stance="refutes"),
        judge("d2", [1], supersedes_doc_id="d1"),
    ]
    result = run(docs, judgements)
    assert [i.doc_id for i in decisive(result)] == ["d2"]
    older = [i for i in result.evidence["c1"] if i.doc_id == "d1"]
    assert older[0].note_key == "evidence.superseded"
    assert verdict(i.stance for i in decisive(result)) == "confirmed"
    # without the mark both stay decisive
    unmarked = run(docs, [judgements[0], judge("d2", [1])])
    assert verdict(i.stance for i in decisive(unmarked)) == "conflicting"


def test_unrelated_and_unknown_ids_are_ignored() -> None:
    result = run(
        [document("d1", source("hnx.vn"))],
        [
            judge("d1", [1], stance="unrelated"),
            judge("d9", [1]),
            judge("d1", [1], fact_id="c9"),
        ],
    )
    assert result.evidence == {}
    assert result.bad_sentence_ids == 0


# --- verdict (F4 step 7) ------------------------------------------------------


@pytest.mark.parametrize(
    ("stances", "expected"),
    [
        (["supports", "refutes"], "conflicting"),
        (["refutes"], "refuted"),
        (["supports", "supports"], "confirmed"),
        ([], "not_enough_evidence"),
    ],
)
def test_verdict_order(stances: list[Any], expected: str) -> None:
    assert verdict(stances) == expected


# --- signals and leaks (F5) ----------------------------------------------------

SIGNALS = (
    ExtractedSignal(type="exclusivity", span="tin nội bộ", endorsed=True),
    ExtractedSignal(type="secrecy", span="đừng chia sẻ ra ngoài", endorsed=True),
    ExtractedSignal(type="guarantee", span="chắc chắn x2", endorsed=True),
    ExtractedSignal(
        type="payment_request", span="Chuyển khoản phí giữ chỗ", endorsed=True
    ),
    ExtractedSignal(type="urgency", span="vào ngay kẻo lỡ", endorsed=True),
    ExtractedSignal(type="guarantee", span="cam kết lãi 30%", endorsed=False),
    ExtractedSignal(type="fraud_score", span="Tin nội bộ", endorsed=True),
    ExtractedSignal(type="exclusivity", span="TIN NOI BO", endorsed=True),
)


def test_signal_checks() -> None:
    kept = check_signals(TEXT, SIGNALS, max_shown=6)
    assert [(s.type, s.span) for s in kept] == [
        ("exclusivity", "Tin nội bộ"),
        ("secrecy", "đừng chia sẻ ra ngoài"),
        ("guarantee", "chắc chắn x2"),
        ("payment_request", "Chuyển khoản phí giữ chỗ"),
    ]
    assert kept[0].explanation_key == "signal.exclusivity"
    assert len(check_signals(TEXT, SIGNALS, max_shown=2)) == 2


def test_each_signal_type_is_kept_for_its_example() -> None:
    text = (
        "Tin nội bộ, chỉ nhóm mình biết. Đừng chia sẻ ra ngoài. Chỉ còn hôm nay. "
        "Cam kết lãi 30%/tháng. Đại diện công ty chứng khoán. Chuyển khoản phí kích hoạt."
    )
    examples = {
        "exclusivity": "chỉ nhóm mình biết",
        "secrecy": "đừng chia sẻ ra ngoài",
        "urgency": "chỉ còn hôm nay",
        "guarantee": "cam kết lãi 30%/tháng",
        "claimed_authority": "đại diện công ty chứng khoán",
        "payment_request": "chuyển khoản phí kích hoạt",
    }
    raw = tuple(
        ExtractedSignal(type=t, span=s, endorsed=True) for t, s in examples.items()
    )
    assert {s.type for s in check_signals(text, raw, max_shown=6)} == set(examples)


def test_leak_notes_and_consequence_question() -> None:
    plain = extraction(claim("sẽ chia cổ tức 12% bằng tiền")).claims[0]
    alleged = extraction(
        claim("sẽ chia cổ tức 12% bằng tiền", status="alleged")
    ).claims[0]
    exclusive = check_signals(TEXT, SIGNALS[:1], max_shown=6)
    assert leak_note_key(alleged, "not_enough_evidence", ()) == "leak.unresolved"
    assert leak_note_key(plain, "confirmed", exclusive) == "leak.confirmed_note"
    assert leak_note_key(plain, "not_enough_evidence", ()) is None
    assert leak_note_key(alleged, "refuted", ()) is None
    assert show_consequence_question(["not_enough_evidence"], ())
    assert show_consequence_question(
        ["confirmed"], check_signals(TEXT, SIGNALS[2:3], 6)
    )
    assert not show_consequence_question(["confirmed"], exclusive)


# --- coverage, status and summary (F4 step 9, F3) ---------------------------

FULL = Progress(2, 2, 3, 3, evidence_needed=True, evidence_ran=True)


@pytest.mark.parametrize(
    ("progress", "limits", "expected"),
    [
        (FULL, ["cap_reached", "source_unreadable", "no_relevant_result"], "complete"),
        (Progress(0, 0, 0, 0, False, False), [], "complete"),
        (Progress(2, 2, 0, 0, False, False), ["no_relevant_result"], "complete"),
        (FULL, ["evidence_failed"], "partial"),
        (FULL, ["timeout"], "partial"),
        (FULL, ["budget_reached"], "partial"),
        (Progress(2, 1, 2, 2, True, True), ["search_failed"], "partial"),
        (Progress(2, 2, 3, 3, True, False), [], "partial"),
        (Progress(2, 0, 0, 0, False, False), ["search_failed"], "unavailable"),
    ],
)
def test_coverage(progress: Progress, limits: list[Any], expected: str) -> None:
    assert coverage(progress, limits) == expected
    assert status(coverage(progress, limits)) == (
        "done" if expected == "complete" else "incomplete"
    )


def test_limitation_codes_are_unique_in_a_fixed_order() -> None:
    assert limitation_codes(["cap_reached", "timeout", "cap_reached"]) == [
        "timeout",
        "cap_reached",
    ]


def test_summary_counts_and_no_facts_key() -> None:
    result = extraction(
        claim("Công ty CP Ví Dụ Xanh"),
        claim("chia cổ tức 12%"),
        claim("Tin nội bộ"),
        claim("Cổ phiếu chắc chắn x2", "forecast"),
    )
    signals = check_signals(TEXT, SIGNALS, 6)
    report = summary(
        result.claims, {"c2": "confirmed", "c3": "not_enough_evidence"}, signals
    )
    assert report.key == "summary.checked"
    assert report.counts == {
        "checked": 2,
        "confirmed": 1,
        "refuted": 0,
        "conflicting": 0,
        "not_enough": 1,
        "unchecked": 1,
        "opinion_forecast": 1,
        "signals": 4,
    }
    no_facts = summary(
        extraction(claim("Cổ phiếu chắc chắn x2", "forecast")).claims, {}, ()
    )
    assert no_facts.key == "summary.no_facts"


def test_signals_never_change_verdicts() -> None:
    docs = [document("d1", source("hnx.vn"))]
    with_signals = run(docs, [judge("d1", [2])])
    assert verdict(i.stance for i in decisive(with_signals)) == "confirmed"
    assert check_signals(TEXT, SIGNALS, 6)  # signals are computed separately


# --- report (F3 contract) --------------------------------------------------------


def report_of(
    signals: tuple[Any, ...] = (), explanations: dict[str, str] | None = None
) -> Any:
    extracted = extraction(
        claim("sẽ chia cổ tức 12% bằng tiền", entity="XDX", status="alleged"),
        claim("Chuyển khoản phí giữ chỗ"),
        claim("Chỉ nhóm mình biết", central=False),
        claim("Cổ phiếu chắc chắn x2", "forecast"),
    )
    selection = select_facts(extracted.claims, max_checked=2)
    docs = [document("d1", source("hnx.vn")), document("d2", ISSUER)]
    validation = run(docs, [judge("d1", [2]), judge("d2", [2])], selection.checked)
    sources = tuple(
        SourceAttempt(d.id, d.url, d.title, d.source.authority, True, "fetch")
        for d in docs
    )
    result = RunResult(
        claims=extracted.claims,
        checked=selection.checked,
        evidence=validation.evidence,
        explanations=explanations or {},
        signals=signals,
        sources=sources,
        duplicate_doc_ids=validation.duplicate_doc_ids,
        limitations=selection.limitations,
        progress=Progress(2, 2, 2, 2, evidence_needed=True, evidence_ran=True),
    )
    return build_report(result, report_id="rv_1", prior_id=None, checked_at=NOW)


def test_report_claim_keys_and_sources() -> None:
    report = report_of(explanations={"c1": "Trang sở giao dịch nêu tỷ lệ 12%."})
    by_span = {c.original_span: c for c in report.claims}
    fact = by_span["sẽ chia cổ tức 12% bằng tiền"]
    assert (fact.checked, fact.verdict) == (True, "confirmed")
    assert (fact.explanation, fact.explanation_key) == (
        "Trang sở giao dịch nêu tỷ lệ 12%.",
        None,
    )
    assert fact.leak_note_key == "leak.confirmed_note"
    assert [e.note_key for e in fact.evidence] == ["evidence.same_origin"]
    other = by_span["Chuyển khoản phí giữ chỗ"]
    assert (other.verdict, other.explanation, other.explanation_key) == (
        "not_enough_evidence",
        None,
        "explain.not_enough_evidence",
    )
    unchecked = by_span["Chỉ nhóm mình biết"]
    assert (unchecked.checked, unchecked.explanation_key) == (False, "claim.unchecked")
    forecast = by_span["Cổ phiếu chắc chắn x2"]
    assert (forecast.verdict, forecast.explanation_key) == (None, "claim.no_verdict")
    assert [s.url for s in report.checked_sources] == ["https://hnx.vn/d1"]
    assert [lim.model_dump() for lim in report.limitations] == [
        {"code": "cap_reached", "detail_key": "limit.cap_reached"}
    ]
    assert (report.status, report.coverage) == ("done", "complete")
    assert report.summary.counts["unchecked"] == 1
    assert report.consequence_question  # one Fact is not_enough_evidence


def test_signals_change_only_signal_fields() -> None:
    signals = check_signals(TEXT, SIGNALS, 6)
    plain, with_signals = report_of(), report_of(signals)
    assert [c.verdict for c in plain.claims] == [c.verdict for c in with_signals.claims]
    assert (plain.status, plain.coverage) == (
        with_signals.status,
        with_signals.coverage,
    )
    assert with_signals.persuasion_signals[0].model_dump() == {
        "type": "exclusivity",
        "span": "Tin nội bộ",
        "explanation_key": "signal.exclusivity",
    }


def test_same_origin_keeps_reference_when_a_redirect_alias_is_itself_a_copy() -> None:
    alias = "https://hsx.example.vn/disclosure"
    docs = [
        document("d1", source("hnx.vn")),
        document("d2", source("hsx.example.vn"), url=alias),
        document("d3", source("hsx.example.vn"), url=alias),
    ]
    result = run(docs, [judge("d1", [1]), judge("d2", [1]), judge("d3", [2])])
    (item,) = decisive(result)
    assert item.doc_id == "d1" and item.note_key == "evidence.same_origin"
    assert result.duplicate_doc_ids == {"d2", "d3"}


def test_excerpt_cap_does_not_invent_a_truncated_quotation() -> None:
    result = validate(
        FACT,
        (document("d1", source("hnx.vn")),),
        [judge("d1", [1])],
        max_sentence_ids=3,
        excerpt_max_chars=10,
    )
    assert not decisive(result)


@pytest.mark.parametrize("stated", ["12%", "21%"])
def test_support_without_the_claimed_figure_is_context(stated: str) -> None:
    fact = extraction(
        claim(
            "sẽ chia cổ tức 12% bằng tiền",
            text=f"sẽ chia cổ tức {stated} bằng tiền",
            entity="XDX",
        )
    ).claims
    # The span says 12 % as sentence 2 does; the restatement must match it too.
    result = run([document("d1", source("hnx.vn"))], [judge("d1", [2])], fact)
    (item,) = result.evidence["c1"]
    quoted = stated == "12%"
    assert (item.role, item.note_key) == (
        ("decisive", None) if quoted else ("context", "evidence.figure_missing")
    )
    assert verdict(i.stance for i in decisive(result)) == (
        "confirmed" if quoted else "not_enough_evidence"
    )


def test_figures_split_between_documents_do_not_combine() -> None:
    fact = extraction(
        claim(
            "sẽ chia cổ tức 12% bằng tiền",
            text="sẽ chia cổ tức 12% bằng tiền năm 2025",
            entity="XDX",
        )
    ).claims
    docs = [document("d1", source("hnx.vn")), document("d2", ISSUER)]
    result = run(docs, [judge("d1", [0]), judge("d2", [2])], fact)
    assert [i.role for i in result.evidence["c1"]] == ["context", "context"]


def test_a_refutation_needs_no_matching_figure() -> None:
    fact = extraction(
        claim(
            "sẽ chia cổ tức 12% bằng tiền",
            text="sẽ chia cổ tức 30% bằng tiền",
            entity="XDX",
        )
    ).claims
    result = run(
        [document("d1", source("hnx.vn"))],
        [judge("d1", [2], stance="refutes")],
        fact,
    )
    assert verdict(i.stance for i in decisive(result)) == "refuted"
