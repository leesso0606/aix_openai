"""메뉴추천 AI 로직: 재료 일치율 계산 + 규칙 기반 설명 (나중에 OpenAI API로 바꿀 자리)"""
from decimal import Decimal
from .models import Ingredient, Recipe, PANTRY

SUBSTITUTE = {"계란": "두부", "우유": "두유", "버터": "올리브유", "생크림": "두유", "굴소스": "간장",
              "셀러리": "양파", "청양고추": "고춧가루", "모짜렐라": "슬라이스 치즈"}
SERVINGS = [(1, "1인분"), (2, "2인분"), (3, "3~4인분")]


def serving_label(s):
    return "3~4인분" if int(s) == 3 else f"{int(s)}인분"


def serving_mul(s):
    return Decimal("3.5") if int(s) == 3 else Decimal(int(s))


def fmt_amount(a):
    """0.5 → 1/2 처럼 보기 좋게"""
    frac = {Decimal("0.13"): "1/8", Decimal("0.17"): "1/6", Decimal("0.25"): "1/4", Decimal("0.3"): "1/3",
            Decimal("0.33"): "1/3", Decimal("0.5"): "1/2", Decimal("0.67"): "2/3", Decimal("0.75"): "3/4"}
    r = Decimal(a).quantize(Decimal("0.01"))
    if r in frac:
        return frac[r]
    whole = int(r)
    f = (r - whole).quantize(Decimal("0.01"))
    if whole and f in frac:
        return f"{whole}과 {frac[f]}"
    return str(int(r)) if r == whole else str(r.normalize())


def parse_names(text):
    """'계란, 양파' → ([재료 id], [못 찾은 단어])"""
    ids, miss = [], []
    all_ings = list(Ingredient.objects.all())
    for w in [s.strip() for s in text.replace(",", " ").split() if s.strip()]:
        hit = next((i for i in all_ings if i.name == w), None) or next((i for i in all_ings if w in i.name or i.name in w), None)
        if hit:
            if hit.id not in ids:
                ids.append(hit.id)
        else:
            miss.append(w)
    return ids, miss


def need_items(recipe):
    return [ri for ri in recipe.recipe_ingredients.all() if ri.ingredient.name not in PANTRY]


def recommend(have_ids, main="전체", dish="전체", cuisine="전체", tag=None, dislike=(), sort="match"):
    have = set(have_ids)
    qs = Recipe.objects.prefetch_related("recipe_ingredients__ingredient", "tags")
    out = []
    for r in qs:
        items = list(r.recipe_ingredients.all())
        if main != "전체":
            if main == "비건" and not all(ri.ingredient.is_vegan for ri in items):
                continue
            if main != "비건" and r.main_type != main:
                continue
        if dish != "전체" and r.dish_type != dish:
            continue
        if cuisine != "전체" and r.cuisine != cuisine:
            continue
        if tag and tag not in r.tag_list():
            continue
        if any(ri.ingredient.name in dislike for ri in items):
            continue
        need = need_items(r)
        total = sum(2 if ri.is_main else 1 for ri in need)
        got = [ri for ri in need if ri.ingredient_id in have]
        rate = round(100 * sum(2 if ri.is_main else 1 for ri in got) / total) if total else 0
        out.append({"recipe": r, "rate": rate,
                    "used": [ri.ingredient for ri in got],
                    "miss": [ri.ingredient for ri in need if ri.ingredient_id not in have]})
    if have:
        out = [o for o in out if o["rate"] > 0]
    keys = {"match": lambda o: (-o["rate"], -o["recipe"].popularity),
            "time": lambda o: (o["recipe"].cook_time, -o["rate"]),
            "pop": lambda o: -o["recipe"].popularity}
    out.sort(key=keys.get(sort, keys["match"]))
    for o in out:
        o["note"] = ai_note(o)
    return out


def ai_note(o):
    r, used, miss = o["recipe"], [i.name for i in o["used"]], [i.name for i in o["miss"]]
    if used:
        t = f"가진 재료 중 {'·'.join(used[:3])}{' 등' if len(used) > 3 else ''}을(를) 써요."
    else:
        t = f"{r.cook_time}분이면 만드는 {r.dish_type} 요리예요."
    subs = [f"{n} 대신 {SUBSTITUTE[n]}" for n in miss if n in SUBSTITUTE]
    if subs:
        t += f" 없으면 {', '.join(subs)}도 괜찮아요."
    elif miss:
        t += f" {'·'.join(miss[:2])}만 더 있으면 돼요."
    else:
        t += " 지금 바로 만들 수 있어요."
    return t


def photo_top2(ids, dislike=()):
    """사진에서 찾은 채소만 '가진 재료'로 보고 일치율 1·2위 (같으면 인기순) — 필터 없음"""
    return recommend(ids, dislike=dislike, sort="match")[:2] if ids else []


def for_you(user, limit=3):
    """메인 '나를 위한 추천': 선호 분류 +30, 최근 많이 본 분류 +15, 인기/10, 최근 추천받은 요리 -40, 안 먹는 재료 제외"""
    from collections import Counter
    recent = list(user.histories.select_related("recipe")[:20])
    seen = {h.recipe_id for h in recent}
    fav = Counter(h.recipe.main_type for h in recent).most_common(1)
    fav = fav[0][0] if fav else None
    dislike = set(user.dislike_names())
    pm = user.pref_main or "전체"
    out = []
    for r in Recipe.objects.prefetch_related("recipe_ingredients__ingredient"):
        items = list(r.recipe_ingredients.all())
        if any(ri.ingredient.name in dislike for ri in items):
            continue
        vegan = all(ri.ingredient.is_vegan for ri in items)
        s = r.popularity / 10
        if pm != "전체" and (vegan if pm == "비건" else r.main_type == pm):
            s += 30
        if fav and r.main_type == fav:
            s += 15
        if r.id in seen:
            s -= 40
        out.append((s, r))
    out.sort(key=lambda x: -x[0])
    why = f"선호 '{pm}'" if pm != "전체" else (f"최근 많이 본 '{fav}'" if fav else "인기")
    return [r for _, r in out[:limit]], why
