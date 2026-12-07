from collections import defaultdict
from decimal import Decimal

from django.utils import timezone
from pantry.models import PantryItem
from shop.models import Product

ALIASES = {
    "계란": "달걀", "대파": "대파", "파": "대파", "흰쌀밥": "밥", "즉석밥": "밥",
    "국간장": "국간장", "진간장": "간장", "올리브유": "식용유",
}
UNIT_CONVERSIONS = {"kg": ("g", 1000), "L": ("ml", 1000)}


def food_key(name):
    name = "".join(name.lower().split())
    return ALIASES.get(name, name)


def standard_unit(unit):
    return UNIT_CONVERSIONS.get(unit, (unit, 1))


def summarize(items):
    named = set()
    quantities = defaultdict(Decimal)
    unknown = set()
    for item in items:
        name = food_key(item["name"])
        unit, factor = standard_unit(item["unit"])
        named.add(name)
        if item["quantity"] is None or not unit:
            unknown.add(name)
        else:
            quantities[name, unit] += Decimal(str(item["quantity"])) * factor
    return named, quantities, unknown


def inventory(request):
    stored = []
    if request.user.is_authenticated:
        stored = PantryItem.objects.filter(member=request.user).exclude(
            expiry_date__lt=timezone.localdate()
        ).values("name", "quantity", "unit")
    scanned = request.session.get("extra_ingredients", [])
    saved_names, saved_counts, saved_unknown = summarize(stored)
    scan_names, scan_counts, scan_unknown = summarize(scanned)
    counts = {
        key: max(saved_counts.get(key, Decimal(0)), scan_counts.get(key, Decimal(0)))
        for key in saved_counts.keys() | scan_counts.keys()
    }
    return saved_names | scan_names, counts, saved_unknown | scan_unknown


def recipe_details(recipe, servings, stock, products):
    names, counts, unknown = stock
    available_counts = counts.copy()
    rows = []
    matched = 0
    for ingredient in recipe.ingredients.all():
        name = food_key(ingredient.name)
        matched += name in names
        unit, factor = standard_unit(ingredient.unit)
        required = ingredient.quantity * servings / recipe.servings
        key = name, unit
        available = available_counts.get(key, Decimal(0))
        deficit = max(required - available / factor, Decimal(0))
        available_counts[key] = max(available - required * factor, Decimal(0))
        uncertain = deficit > 0 and name in names and (name in unknown or key not in counts)
        offer = products.get(name)
        pack_count = None
        if deficit and not uncertain and offer and offer.pack_quantity:
            offer_unit, offer_factor = standard_unit(offer.pack_unit)
            if offer_unit == unit:
                pack_count = int((deficit * factor / (offer.pack_quantity * offer_factor)).to_integral_value(rounding="ROUND_CEILING"))
        rows.append({
            "ingredient": ingredient, "required": required, "deficit": deficit,
            "uncertain": uncertain, "product": offer, "pack_count": pack_count,
        })
    return {"recipe": recipe, "rows": rows, "matched": matched, "missing": sum(row["deficit"] > 0 for row in rows)}


def ingredient_products():
    products = {}
    for product in Product.objects.filter(category="ingredient", is_active=True).order_by("id"):
        products.setdefault(food_key(product.ingredient_name or product.name), product)
    return products
