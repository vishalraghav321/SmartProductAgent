"""Console app entrypoint for Smart Product Recommendation Agent."""

import os
from typing import Optional

from src.api_dummyjson import fetch_categories
from src.recommendation_service import run_recommendations


def _read_optional_budget() -> Optional[float]:
    """
    Read budget from user input.
    Returns None if the user leaves it empty.
    """
    raw_value = input("Enter max budget (or press Enter to skip): ").strip()
    if not raw_value:
        return None

    try:
        return float(raw_value)
    except ValueError:
        print("Invalid budget value. Ignoring budget filter.")
        return None


def main() -> None:
    print("\n=== Smart Product Recommendation Agent ===\n")

    try:
        categories = fetch_categories()
        print("Available categories (first 15):")
        for category in categories[:15]:
            print(f"- {category}")
    except Exception as error:
        print(f"Warning: Could not fetch categories. ({error})")

    category_input = input("\nEnter category (or press Enter to skip): ").strip()
    max_budget = _read_optional_budget()

    if not os.getenv("GEMINI_API_KEY"):
        print(
            "\nNote: GEMINI_API_KEY is not set in the environment; "
            "using fallback text summaries. Set the variable to enable Gemini."
        )

    print("\nFetching products and computing recommendations...")
    result = run_recommendations(category_input=category_input, max_budget=max_budget)

    if result.get("error"):
        print(f"\nError: {result['error']}")
        return

    print(f"Debug: Total fetched products = {result.get('total_products', 0)}")
    print(f"Debug: Matched category = {result.get('matched_category') or 'None'}")

    for msg in result.get("info_messages", []):
        print(f"\n{msg}")

    print("\nTop Recommended Products:")
    for index, product in enumerate(result.get("recommendations", []), start=1):
        print(
            f"{index}. {product.get('title')} | "
            f"Category: {product.get('category')} | "
            f"Price: ${product.get('price')} | "
            f"Rating: {product.get('rating')} | "
            f"Discount: {product.get('discountPercentage')}% | "
            f"Score: {product.get('recommendationScore', 'N/A')}"
        )

    stock = result.get("stock_alerts", [])
    discount = result.get("discount_alerts", [])
    if stock or discount:
        print("\nAlerts:")
        for alert in stock + discount:
            print(f"- {alert}")

    price_alerts = result.get("price_alerts", [])
    if price_alerts:
        print("\nPrice Change Alerts:")
        for alert in price_alerts:
            print(f"- {alert}")

    print("\nRecommendation Summary:")
    print(result.get("summary", ""))


if __name__ == "__main__":
    main()
