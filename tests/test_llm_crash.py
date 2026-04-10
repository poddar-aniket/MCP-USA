import sys
import traceback
import os
from dotenv import load_dotenv

load_dotenv()
from core.ai_engine.llm_adapter import LLMAdapter

with open('llm_error_log.txt', 'w') as f:
    try:
        llm = LLMAdapter()
        f.write(f"LLM Enabled: {llm.enabled}\n")
        f.write(f"API Key Starts With: {os.getenv('GOOGLE_API_KEY')[:10] if os.getenv('GOOGLE_API_KEY') else 'None'}\n")
        f.write("Calling analyze_user_intent...\n")
        
        # Test direct client access
        if llm.client:
            try:
                from google.genai import types
                response = llm.client.models.generate_content(
                    model="gemini-1.5-flash",
                    contents="Hello",
                )
                f.write(f"Direct API test success: {response.text}\n")
            except Exception as e:
                f.write("Direct API test FAILED:\n")
                f.write(traceback.format_exc())
                
        res = llm.analyze_user_intent("laptop in range 400 and 800")
        f.write("LLM RESPONSE:\n")
        f.write(res.model_dump_json(indent=2))
        f.write("\n")
    except Exception as e:
        f.write("General Exception:\n")
        f.write(traceback.format_exc())
        f.write("\n")
