def calculate_total(items: list[dict], discount_percent: float = 0.0) -> float:
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("Discount must be between 0 and 100")
    subtotal = sum(item["price"] * item["quantity"] for item in items)
    total = subtotal * (1 - discount_percent / 100.0)
    return round(total, 2)