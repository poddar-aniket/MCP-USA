import json
from dotenv import load_dotenv

from mcp.server.fastmcp import FastMCP

from core.ai_engine.engine import AIEngine
from services.search.amazon import search_amazon as _search_amazon
from services.search.ebay import search_ebay as _search_ebay
from services.search.walmart import search_walmart as _search_walmart

# Ensure environment variables are loaded
load_dotenv()

# Instantiate the AIEngine globally so FAISS memory state persists
print("Instantiating Global AIEngine for MCP...")
engine = AIEngine()

# Initialize FastMCP Server
mcp = FastMCP("CommerceSearch")

@mcp.tool()
def search_all_markets(query: str, result_mode: str = "top_5_overall", item_condition: str = "any") -> str:
    """
    Core AI engine tool that searches multiple marketplaces (Amazon, eBay, Walmart) 
    for a given product query, filtering junk, and returning highest ranked products.
    """
    try:
        results, suggestion = engine.handle_input(
            user_input=query, 
            history=[], 
            result_mode=result_mode, 
            item_condition=item_condition
        )
        
        output = f"Suggestion: {suggestion}\n\n"
        
        if isinstance(results, str):
            output += results
        elif isinstance(results, list):
            for i, item in enumerate(results, 1):
                # Handle dictionary items or Pydantic models
                if isinstance(item, dict):
                    price = item.get("price", "N/A")
                    rating = item.get("rating", "N/A")
                    title = item.get("title", "Unknown")
                    platform = item.get("platform", "Unknown")
                    url = item.get("url", "")
                else:
                    price = getattr(item, "price", "N/A")
                    rating = getattr(item, "rating", "N/A")
                    title = getattr(item, "title", "Unknown")
                    platform = getattr(item, "platform", "Unknown")
                    url = getattr(item, "url", "")
                
                output += f"{i}. [{platform}] {title} - ${price} (Rating: {rating})\n"
                output += f"   URL: {url}\n\n"
        else:
            output += str(results)
            
        return output
    except Exception as e:
        return f"Error executing search: {str(e)}"

@mcp.tool()
def search_amazon_only(query: str) -> str:
    """
    Searches only Amazon for the given string precisely, returning up to 5 best matches.
    """
    res = _search_amazon({"query": query})
    return json.dumps(res, indent=2)

@mcp.tool()
def search_ebay_only(query: str) -> str:
    """
    Searches only eBay for the given string precisely, returning up to 5 best matches.
    """
    res = _search_ebay({"query": query})
    return json.dumps(res, indent=2)

@mcp.tool()
def search_walmart_only(query: str) -> str:
    """
    Searches only Walmart for the given string precisely, returning up to 5 best matches.
    """
    res = _search_walmart({"query": query})
    return json.dumps(res, indent=2)

if __name__ == "__main__":
    # Start the FastMCP Server (will run over stdio by default)
    mcp.run()
