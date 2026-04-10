from core.mcp_server.tools.generate_query import generate_query_from_text
from services.search.amazon import search_amazon
from services.search.ebay import search_ebay
from services.search.walmart import search_walmart
from services.ranking.final import rank_results


def main():
    user_input = "iPhone 14 128GB blue"

    # Step 1: generate product query
    product = generate_query_from_text(user_input)

    # Step 2: search marketplaces
    amazon_results = search_amazon(product)
    ebay_results = search_ebay(product)
    walmart_results = search_walmart(product)

    all_results = amazon_results + ebay_results + walmart_results

    # Step 3: rank results
    ranked_results = rank_results(all_results)

    # Step 4: print output
    print("Final ranked results:\n")
    for item in ranked_results:
        print(item)


if __name__ == "__main__":
    main()
