from django.core.management.base import BaseCommand
from django.db import transaction

from recipes.models import Recipe, RecipeIngredient
from shop.models import Product

# 수업 시연용 레시피와 가상 판매 상품
RECIPES = [
    ("채소볶음밥", "main", 15, "🍚", "냉장고 속 자투리 채소로 만드는 든든한 한 그릇.",
     [("밥", 200, "g"), ("양파", 50, "g"), ("당근", 40, "g"), ("대파", 20, "g"), ("식용유", 10, "ml"), ("간장", 10, "ml")],
     ["양파·당근·대파를 잘게 썬다.", "팬에 기름을 두르고 대파와 나머지 채소를 차례로 볶는다.", "밥과 간장을 넣고 고루 섞어 볶는다."]),
    ("간장 달걀 덮밥", "main", 10, "🍳", "달걀과 양파를 올린 간단한 덮밥.",
     [("밥", 200, "g"), ("달걀", 2, "개"), ("양파", 50, "g"), ("간장", 10, "ml"), ("식용유", 5, "ml")],
     ["양파를 얇게 썰어 기름에 볶는다.", "풀어 둔 달걀과 간장을 넣고 달걀이 익을 때까지 볶는다.", "따뜻한 밥 위에 얹는다."]),
    ("두부김치 덮밥", "main", 10, "🥘", "두부와 볶은 김치를 곁들인 덮밥.",
     [("밥", 200, "g"), ("두부", 150, "g"), ("김치", 80, "g"), ("식용유", 10, "ml")],
     ["두부와 김치를 먹기 좋게 썬다.", "팬에서 두부를 굽고 김치를 볶는다.", "따뜻한 밥 위에 두부와 김치를 얹는다."]),
    ("채소전", "side", 20, "🥞", "당근과 대파를 더해 바삭하게 부치는 전.",
     [("양파", 50, "g"), ("당근", 50, "g"), ("대파", 20, "g"), ("부침가루", 80, "g"), ("물", 100, "ml"), ("식용유", 15, "ml")],
     ["채소를 얇게 썰어 준비한다.", "부침가루에 물과 채소를 넣고 반죽한다.", "팬에 기름을 둘러 얇게 펴고 양면을 노릇하게 부친다."]),
    ("당근 달걀볶음", "side", 10, "🥕", "채 썬 당근과 달걀을 부드럽게 볶은 반찬.",
     [("당근", 80, "g"), ("달걀", 2, "개"), ("식용유", 5, "ml"), ("소금", 1, "g")],
     ["당근을 가늘게 채 썰고 달걀을 푼다.", "당근을 기름에 볶다가 달걀을 붓는다.", "달걀이 익을 때까지 저어 볶은 뒤 소금으로 간한다."]),
    ("두부 간장무침", "side", 10, "🥬", "따뜻한 두부에 대파 간장을 곁들인 반찬.",
     [("두부", 150, "g"), ("대파", 20, "g"), ("간장", 15, "ml"), ("참기름", 5, "ml")],
     ["두부를 전자레인지용 그릇에 담아 따뜻하게 데운다.", "대파를 썰어 간장과 참기름에 섞는다.", "두부 위에 양념을 골고루 뿌린다."]),
]

PRODUCTS = [
    ("즉석밥", "밥", 200, "g", 1700, "🍚"), ("양파", "양파", 300, "g", 2100, "🧅"),
    ("당근", "당근", 300, "g", 2400, "🥕"), ("대파", "대파", 150, "g", 2300, "🌱"),
    ("달걀", "달걀", 6, "개", 3900, "🥚"), ("두부", "두부", 300, "g", 2200, "◻️"),
    ("배추김치", "김치", 300, "g", 4200, "🥬"), ("부침가루", "부침가루", 500, "g", 2900, "🥣"),
    ("식용유", "식용유", 500, "ml", 5100, "🫙"), ("간장", "간장", 150, "ml", 3400, "🫙"),
    ("소금", "소금", 100, "g", 1900, "🧂"), ("참기름", "참기름", 100, "ml", 4900, "🫙"),
]


class Command(BaseCommand):
    help = "수업 시연용 레시피 6개와 모의 주문 상품을 등록합니다."

    @transaction.atomic
    def handle(self, *args, **options):
        for title, category, minutes, icon, description, ingredients, steps in RECIPES:
            recipe, created = Recipe.objects.get_or_create(member=None, title=title, defaults={
                "category": category, "servings": 1, "cook_minutes": minutes, "icon": icon,
                "description": description, "steps": "\n".join(steps),
            })
            if created:
                RecipeIngredient.objects.bulk_create([
                    RecipeIngredient(recipe=recipe, name=name, quantity=quantity, unit=unit)
                    for name, quantity, unit in ingredients
                ])
            if title in ("채소볶음밥", "채소전", "간장 달걀 덮밥"):
                Product.objects.get_or_create(recipe=recipe, category="kit", name=f"{title} 밀키트", defaults={
                    "price": 6900, "icon": icon, "description": f"{title} 1인분을 만들 수 있는 수업 시연용 밀키트.",
                })
        for title, name, amount, unit, price, icon in PRODUCTS:
            Product.objects.get_or_create(category="ingredient", name=title, defaults={
                "ingredient_name": name, "pack_quantity": amount, "pack_unit": unit,
                "price": price, "icon": icon, "description": f"{title} {amount}{unit} · 수업 시연용 상품.",
            })
        self.stdout.write(self.style.SUCCESS("시연용 레시피와 상품을 등록했습니다."))
