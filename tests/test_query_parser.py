from core.ai_engine.query_parser import parse_query


def test_parse_search_query_uses_us_market_platforms():
    parsed = parse_query("Find me laptop under 800")
    assert parsed["intent"] == "search"
    assert parsed["platforms"] == ["amazon", "ebay", "walmart"]


def test_parse_similarity_query_extracts_reference():
    parsed = parse_query("similar to iphone 14")
    assert parsed["intent"] == "similar"
    assert parsed["reference_product"] == "iphone 14"
