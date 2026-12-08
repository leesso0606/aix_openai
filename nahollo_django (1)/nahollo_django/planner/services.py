"""남은 재료 이어쓰기 식단 로직

1. 남은 재료를 가장 많이(핵심 재료면 더 높게) 쓰는 요리를 고른다.
2. 그 요리에 없는 재료는 새로 사고, 채소·달걀처럼 남기 쉬운 재료는 다음 요일 요리에 이어 쓸 후보로 남긴다.
3. 월~금 5번 반복한다.
"""
from recipe.models import Recipe
from recipe.services import need_items
from shop.services import product_for

DAYS = ["월", "화", "수", "목", "금", "토", "일"]
KEEPS = {"채소", "달걀·두부", "가공식품", "유제품", "과일"}


def build_plan(left_ids, serving=1, dislike=()):
    recipes = list(Recipe.objects.prefetch_related("recipe_ingredients__ingredient"))
    pool = {i: {"uses": 2, "from": "start"} for i in left_ids}
    chain, buy, used, touched, days = {}, [], set(), set(), []
    names = {}
    for d in range(5):
        best = None
        for r in recipes:
            items = list(r.recipe_ingredients.all())
            if r.id in used or r.dish_type == "간식·디저트" or any(ri.ingredient.name in dislike for ri in items):
                continue
            need = need_items(r)
            hit = [ri for ri in need if ri.ingredient_id in pool]
            score = len(hit) * 3 + sum(2 for ri in hit if ri.is_main) - (len(need) - len(hit)) * 1.2 + r.popularity / 100
            if best is None or score > best[0]:
                best = (score, r, need)
        if not best:
            break
        _, r, need = best
        used.add(r.id)
        notes, bought = [], []
        for ri in need:
            ing = ri.ingredient
            names[ing.id] = ing.name
            if ing.id in pool:
                p = pool[ing.id]
                notes.append(f"남은 {ing.name}" if p["from"] == "start" else f"{DAYS[p['from']]}요일 {ing.name} 이어쓰기")
                chain.setdefault(ing.id, ["남은 재료" if p["from"] == "start" else DAYS[p["from"]]]).append(DAYS[d])
                if p["from"] == "start":
                    touched.add(ing.id)
                p["uses"] -= 1
                if p["uses"] <= 0:
                    del pool[ing.id]
            else:
                bought.append(ing.name)
                if ing.id not in buy:
                    buy.append(ing.id)
                if ing.category in KEEPS:
                    pool[ing.id] = {"uses": 1, "from": d}
                    chain.setdefault(ing.id, []).append(f"{DAYS[d]}(구매)")
        days.append({"day": DAYS[d], "recipe": r, "notes": notes, "bought": bought})
    shop = [p for p in (product_for(i, serving) for i in buy) if p]
    chains = [f"{names[i]} {' → '.join(v)}" for i, v in chain.items() if len(v) > 1]
    from recipe.models import Ingredient
    unused = [i.name for i in Ingredient.objects.filter(id__in=[x for x in left_ids if x not in touched])]
    return {"days": days, "shop": shop, "chains": chains, "unused": unused, "total": sum(p.price for p in shop)}
