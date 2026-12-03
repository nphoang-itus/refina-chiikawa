import json
from dataclasses import replace
from datetime import UTC, datetime
from html import escape

from app.config import load_config
from app.main import DEFAULT_CONFIG_DIR
from app.providers.search_tavily import SearchResult
from app.text.html import PageText, extract_html
from app.verification.extract import Claim
from app.verification.search import SearchBatch, build_query, choose_candidates


def test_embedded_article_excludes_related_items_and_fails_closed() -> None:
    sources = load_config(DEFAULT_CONFIG_DIR).sources
    source = sources.match_host("ir.vng.com.vn")
    assert source is not None
    data = {"post": [0, {"body": [0, "<p>Article body.</p>"], "related": "Other news"}]}
    element = f'<astro-island props="{escape(json.dumps(data))}"></astro-island>'

    def read(body: str) -> PageText | None:
        return extract_html(
            f"<main>{body}</main>", source.content_xpath, source.embedded_html
        )

    article = read(element)
    assert article is not None and article.text == "Article body."
    for bad in (element * 2, '<astro-island props="{}"/>', '<astro-island props="!"/>'):
        assert read(bad) is None


def test_scoped_candidates_promote_correct_disclosure_over_stale_results() -> None:
    sources = load_config(DEFAULT_CONFIG_DIR).sources
    fact = Claim(
        "a", "", "", 0, "fact", "VNM", "cổ tức", "2024", "none", (), True, ("cổ tức",)
    )
    hits = [
        SearchResult(url, title, None)
        for url, title in [
            ("https://fpt.com/a", "Cổ tức 2024"),
            ("https://vsdc.vn/b", "VNM cổ tức 2023"),
            ("https://vsdc.vn/c", "VNM cổ tức 2024"),
        ]
    ]
    batch = SearchBatch(fact, hits, datetime.now(UTC))
    picked = choose_candidates(
        {"a": batch}, sources, 3, include_press=False, input_urls=frozenset()
    )
    assert [x.result.url for x in picked] == [hits[2].url, hits[1].url]


def test_paired_public_search_replay() -> None:
    """Replay the eight basic searches without contacting the provider."""
    from pathlib import Path

    cases = json.loads(
        (Path(__file__).parents[1] / "fixtures/search_relevance.json").read_text()
    )
    sources = load_config(DEFAULT_CONFIG_DIR).sources
    for case in cases:
        entity = case["entity"]
        fact = Claim(
            "a",
            "",
            "",
            0,
            "fact",
            entity,
            None,
            case["event_time"],
            "none",
            (),
            True,
            tuple(case["keywords"]),
        )
        hits = [
            SearchResult(item["url"], item["title"], None) for item in case["scoped"]
        ]
        picked = choose_candidates(
            {"a": SearchBatch(fact, hits, datetime.now(UTC))},
            sources,
            3,
            include_press=False,
            input_urls=frozenset(),
        )
        assert (case["target"] in case["original"][:3]) == (entity == "HPG")
        if entity == "VNM":
            assert case["target"] not in [hit.url for hit in hits]
        else:
            assert picked[0].result.url == case["target"]


def test_search_preserves_explicit_date_and_prefers_matching_dividend_tranche() -> None:
    sources = load_config(DEFAULT_CONFIG_DIR).sources
    fact = Claim(
        "a",
        "",
        "",
        0,
        "fact",
        "VNM",
        "tạm ứng cổ tức",
        "2024",
        "none",
        (),
        True,
        ("tạm ứng cổ tức", "đợt 1", "2024"),
    )
    dated = replace(fact, keywords=(*fact.keywords, "09/09/2024"))
    assert (
        build_query(dated, "Thông báo của VNM.")
        == "VNM tạm ứng cổ tức đợt 1 2024 09/09/2024"
    )
    hits = [
        SearchResult(
            "https://vsdc.vn/vi/ad/177392",
            "VNM: Tạm ứng cổ tức đợt 2 năm 2024; ngày 1",
            None,
        ),
        SearchResult(
            "https://vsdc.vn/vi/ad/174349",
            "VNM: Thanh toán cổ tức đợt cuối năm 2023 và tạm ứng cổ tức đợt 1 năm 2024 bằng tiền mặt",
            None,
        ),
    ]
    candidates = choose_candidates(
        {"a": SearchBatch(fact, hits, datetime.now(UTC))},
        sources,
        3,
        include_press=False,
        input_urls=frozenset(),
    )
    assert candidates[0].result.url == hits[1].url
