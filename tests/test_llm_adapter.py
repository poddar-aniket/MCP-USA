from core.ai_engine.llm_adapter import LLMAdapter


def test_deterministic_tool_sequence_when_llm_disabled(monkeypatch):
    monkeypatch.setenv("LLM_ENABLED", "false")
    adapter = LLMAdapter()
    seq = adapter.decide_tool_sequence("find me a laptop", tools={"generate_query": None, "search_amazon": None, "rank_results": None})
    assert seq == ["generate_query", "search_amazon", "rank_results"]


def test_similarity_sequence_when_llm_disabled(monkeypatch):
    monkeypatch.setenv("LLM_ENABLED", "false")
    adapter = LLMAdapter()
    seq = adapter.decide_tool_sequence("cheaper than iphone 14", tools={"find_similar_products": None})
    assert seq == ["find_similar_products"]
