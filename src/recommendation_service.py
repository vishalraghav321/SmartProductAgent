"""
Shared recommendation pipeline for console (main.py) and web (app.py).

This module calls the same backend functions as the original main flow:
DummyJSON fetch, scoring, fuzzy category matching, Gemini summary, price history, alerts.
"""

from typing import Any, Dict, List, Optional, Set, Tuple

from src.api_dummyjson import fetch_categories, fetch_products
from src.crew_flow import summarize_recommendations
from src.price_history import (
    build_current_price_map,
    detect_price_change_alerts,
    load_price_history,
    product_ids_with_price_drop,
    save_price_history,
)
from src.recommendation import (
    budget_fallback_same_category,
    category_budget_info,
    nearest_matching_products,
    products_in_category,
    recommend_products,
    score_product,
    suggest_closest_category,
)


def _split_alert_types(products: List[Dict[str, Any]]) -> Tuple[List[str], List[str]]:
    """
    Split stock vs discount alerts so the UI can show them in separate sections.
    Uses the same rules as build_alerts but returns two lists.
    """
    stock_alerts: List[str] = []
    discount_alerts: List[str] = []
    for product in products:
        title = str(product.get("title", "Unknown Product"))
        stock = int(product.get("stock", 0))
        discount = float(product.get("discountPercentage", 0))
        if stock < 10:
            stock_alerts.append(f"[Low Stock] {title} has only {stock} items left.")
        if discount >= 15:
            discount_alerts.append(
                f"[Great Deal] {title} has a {discount:.1f}% discount."
            )
    return stock_alerts, discount_alerts


def _ensure_scores(
    items: List[Dict[str, Any]],
    max_budget: Optional[float],
    all_products: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Ensure each product has recommendationScore for display/sorting.
    nearest_matching_products may omit the score; compute it here when missing.
    """
    result: List[Dict[str, Any]] = []
    for item in items:
        copy_item = dict(item)
        if "recommendationScore" not in copy_item:
            cat = str(copy_item.get("category", ""))
            cat_prices = [
                float(p.get("price", 0))
                for p in all_products
                if str(p.get("category", "")) == cat
            ]
            if not cat_prices:
                cat_prices = [float(copy_item.get("price", 0))]
            copy_item["recommendationScore"] = round(
                score_product(copy_item, max_budget=max_budget, category_prices=cat_prices),
                2,
            )
        result.append(copy_item)
    return result


def _product_image_url(product: Dict[str, Any]) -> str:
    """
    DummyJSON provides `thumbnail` and often `images` (list of URLs).
    Prefer thumbnail for cards; fall back to first full image.
    """
    thumb = product.get("thumbnail")
    if isinstance(thumb, str) and thumb.strip():
        return thumb.strip()
    images = product.get("images")
    if isinstance(images, list) and images:
        first = images[0]
        if isinstance(first, str) and first.strip():
            return first.strip()
    return ""


def _serialize_product_for_display(
    product: Dict[str, Any],
    price_drop_ids: Set[str],
) -> Dict[str, Any]:
    """
    Build a plain dict for templates: prices, scores, image URL, and simple badge flags.
    Thresholds match existing alert logic (discount >= 15, stock < 10).
    """
    product_id = product.get("id")
    pid_str = str(product_id) if product_id is not None else ""
    rating = float(product.get("rating", 0))
    discount = float(product.get("discountPercentage", 0))
    stock = int(product.get("stock", 0))

    return {
        "id": product_id,
        "title": product.get("title", ""),
        "category": product.get("category", ""),
        "price": float(product.get("price", 0)),
        "rating": rating,
        "discountPercentage": discount,
        "recommendationScore": float(product.get("recommendationScore", 0)),
        "imageUrl": _product_image_url(product),
        "stock": stock,
        # Badge flags for the UI (beginner-friendly booleans in Jinja).
        "show_high_rating": rating >= 4.5,
        "show_best_deal": discount >= 15.0,
        "show_low_stock": stock < 10,
        "show_price_drop": bool(pid_str) and pid_str in price_drop_ids,
    }


def run_recommendations(
    category_input: str,
    max_budget: Optional[float],
) -> Dict[str, Any]:
    """
    Run the full recommendation pipeline once.

    Returns a dictionary used by Flask templates and optionally by the CLI.
    """
    out: Dict[str, Any] = {
        "success": False,
        "error": None,
        "recommendations": [],
        "matched_category": None,
        "info_messages": [],
        "stock_alerts": [],
        "discount_alerts": [],
        "price_alerts": [],
        "summary": "",
        "total_products": 0,
        "category_input": (category_input or "").strip(),
        "max_budget": max_budget,
    }

    categories: List[str] = []
    try:
        categories = fetch_categories()
    except Exception:
        pass

    try:
        products = fetch_products(limit=None)
    except Exception as exc:
        out["error"] = f"Could not fetch products: {exc}"
        return out

    out["total_products"] = len(products)

    previous_prices = load_price_history()
    current_prices = build_current_price_map(products)
    save_price_history(current_prices)

    recommendations, matched_category = recommend_products(
        products=products,
        category=category_input or None,
        max_budget=max_budget,
        top_n=5,
    )
    out["matched_category"] = matched_category

    if not recommendations:
        budget_fallback_mode = bool(matched_category and max_budget is not None)
        if budget_fallback_mode:
            same_category_products = products_in_category(products, matched_category)
            if same_category_products:
                min_price, suggested_range = category_budget_info(same_category_products)
                recommendations = budget_fallback_same_category(
                    category_products=same_category_products,
                    budget=max_budget,
                    top_n=5,
                )
                out["info_messages"].append(
                    "No products found within your budget. "
                    "Showing closest products from the same category."
                )
                if min_price is not None:
                    out["info_messages"].append(
                        f"Minimum available price in '{matched_category}': ${min_price:.2f}"
                    )
                if suggested_range is not None:
                    out["info_messages"].append(
                        "Suggested budget range: "
                        f"${suggested_range[0]:.2f} - ${suggested_range[1]:.2f}"
                    )
            else:
                out["error"] = (
                    "No products found in the matched category data. "
                    "Try a different category."
                )
                return out
        else:
            out["info_messages"].append("No direct matches found for your exact filters.")

        if not recommendations and not budget_fallback_mode:
            closest = suggest_closest_category(category_input, categories)
            if closest:
                out["info_messages"].append(f"Closest category suggestion: {closest}")
            near = nearest_matching_products(
                products=products,
                user_input=category_input or "",
                max_budget=max_budget,
                top_n=5,
            )
            if near:
                recommendations = _ensure_scores(near, max_budget, products)
            else:
                out["error"] = (
                    "No nearest products found. Try removing category or budget filters."
                )
                return out

    if not recommendations:
        out["error"] = "No recommendations available for this query."
        return out

    recommendations = _ensure_scores(recommendations, max_budget, products)
    recommendations = sorted(
        recommendations,
        key=lambda p: float(p.get("recommendationScore", 0)),
        reverse=True,
    )

    stock_alerts, discount_alerts = _split_alert_types(recommendations)
    price_alerts = detect_price_change_alerts(recommendations, previous_prices)
    price_drop_ids = product_ids_with_price_drop(recommendations, previous_prices)

    user_goal = (
        f"Recommend products for category='{category_input or 'any'}' "
        f"and budget='{max_budget if max_budget is not None else 'any'}'."
    )
    summary = summarize_recommendations(recommendations, user_goal=user_goal)

    out["success"] = True
    out["recommendations"] = [
        _serialize_product_for_display(p, price_drop_ids) for p in recommendations
    ]
    out["stock_alerts"] = stock_alerts
    out["discount_alerts"] = discount_alerts
    out["price_alerts"] = price_alerts
    out["summary"] = summary
    return out
