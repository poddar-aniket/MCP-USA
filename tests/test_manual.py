import sys
import traceback
import os
from dotenv import load_dotenv

load_dotenv()

try:
    from core.ai_engine.engine import AIEngine
    print("Initializing AIEngine...")
    engine = AIEngine()
    q = "laptop in the range 400$ and 600$"
    print("Handling input...")
    res, sug = engine.handle_input(q, [])
    print("SUCCESS")
except Exception as e:
    print("ERROR:")
    traceback.print_exc()
