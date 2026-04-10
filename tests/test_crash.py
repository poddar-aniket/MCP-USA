import traceback
from core.ai_engine.engine import AIEngine

def test():
    try:
        engine = AIEngine()
        results, suggestion = engine.handle_input('headphones')
        print(f"Success! {len(results)} items found.")
    except Exception as e:
        traceback.print_exc()

if __name__ == "__main__":
    test()
