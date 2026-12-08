from .models import Product, Cart


def product_for(ingredient_id, serving=1):
    """재료 + 인분 → 팔고 있는 상품 하나"""
    want = "3~4인분" if int(serving) == 3 else f"{int(serving)}인분"
    qs = list(Product.objects.filter(ingredient_id=ingredient_id, status="판매중"))
    return (next((p for p in qs if p.serving_type == want), None)
            or next((p for p in qs if p.serving_type in ("1인분", "소용량")), None)
            or (qs[0] if qs else None))


def add_to_cart(member, product, qty=1):
    item, created = Cart.objects.get_or_create(member=member, product=product, defaults={"quantity": qty})
    if not created:
        item.quantity += qty
        item.save()
    return item


def shipping_fee(subtotal):
    """15,000원 이상 무료 (시연용 가상 기준)"""
    return 0 if subtotal == 0 or subtotal >= 15000 else 3000
