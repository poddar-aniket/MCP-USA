import sys
from core.ai_engine.engine import AIEngine
engine = AIEngine()

query = {
    "intent": "search",
    "min_price": 400,
    "max_price": 800,
    "product_name": "laptop",
    "raw_query": "laptop in range 400 and 800"
}

results = [
    {"title": "Cheap Laptop", "price": 176.0},
    {"title": "Good Laptop", "price": 500.0},
    {"title": "Expensive Laptop", "price": 1200.0}
]

filtered = engine._common_sense_filter(results, query, "any")
print("Filtered list:", filtered)
