"""Gemini-based summary flow with a safe fallback."""

import os
from typing import Any, Dict, List


def _fallback_summary(products: List[Dict[str, Any]], user_goal: str) -> str:
    """
    Simple text summary when Gemini cannot run.
    """
    if not products:
        return "No products found for your preferences."

    lines = [f"Goal: {user_goal}", "Top recommendations:"]
    for index, product in enumerate(products, start=1):
        lines.append(
            f"{index}. {product.get('title')} - ${product.get('price')} "
            f"(Rating: {product.get('rating')}, Discount: {product.get('discountPercentage')}%)"
        )
    return "\n".join(lines)


def summarize_recommendations(products: List[Dict[str, Any]], user_goal: str) -> str:
    """
    Use Gemini API to summarize recommendations.

    If Gemini SDK or an API key is unavailable, this function falls back gracefully.
    """
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return _fallback_summary(products, user_goal)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _fallback_summary(products, user_goal)

    if not products:
        return "No products found for your preferences."

    product_lines = []
    for p in products:
        product_lines.append(
            f"- {p.get('title')} | category={p.get('category')} | "
            f"price=${p.get('price')} | rating={p.get('rating')} | "
            f"discount={p.get('discountPercentage')}%"
        )

    prompt = (
        "You are a helpful shopping recommendation assistant.\n"
        "Write a natural, friendly summary for a beginner user.\n"
        "Explain WHY the products are good choices.\n"
        "Mention rating, price value, and discount advantages clearly.\n"
        "Keep it short: 2 short paragraphs plus 3 bullet points.\n"
        "Do not repeat raw data mechanically.\n\n"
        f"User goal:\n{user_goal}\n\n"
        f"Recommended products:\n{chr(10).join(product_lines)}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=400,
            ),
        )
        text = (getattr(response, "text", None) or "").strip()
        return text if text else _fallback_summary(products, user_goal)
    except Exception:
        # If Gemini call fails, return deterministic summary.
        return _fallback_summary(products, user_goal)
