import sys
import os
from dotenv import load_dotenv

load_dotenv()
from core.ai_engine.llm_adapter import LLMAdapter

llm = LLMAdapter()
res = llm.analyze_user_intent("laptop in range 400 and 800")
print("LLM RESPONSE:")
print(res.model_dump_json(indent=2))

from core.ai_engine.query_parser import parse_query
print("REGEX RESPONSE:")
print(parse_query("laptop in range 400 and 800"))
