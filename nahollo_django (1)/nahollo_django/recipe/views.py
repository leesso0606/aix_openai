import datetime
from urllib.parse import urlencode

from django.contrib import messages
from member.decorators import login_required_back
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.views.decorators.http import require_POST

from member.models import Fridge
from planner.models import MealPlan
from shop.models import Product
from shop.services import add_to_cart, product_for
from board.models import Review
from member.models import Fridge as FridgeItem
from shop.models import KIT_CATEGORY
from . import content, vision
from .models import CUISINES, DISH_TYPES, MAIN_TYPES, FridgePhoto, Ingredient, Recipe, RecommendHistory, Wishlist
from .services import (SERVINGS, fmt_amount, for_you, need_items, parse_names, photo_top2, recommend,
                       serving_label, serving_mul)

TAGS = ["#15분요리", "#다이어트", "#도시락", "#야식", "#손님초대", "#해장"]
# 메인 배너 4장 — 사진은 static/img/banner/1~4.jpg, 제목의 *단어* 는 노란색 강조
HERO = [
    {"eyebrow": "12월 기획전", "title": "퇴근하고 *15분*,\n냉장고 털어 한 끼", "text": "계란 두 알과 남은 채소로 만드는 저녁 메뉴 모음", "url": "recipe:recommend", "btn": "메뉴 보러 가기"},
    {"eyebrow": "식단 플래너", "title": "월요일에 남은 애호박,\n*수요일에* 써요", "text": "남은 재료를 이어 쓰는 일주일 식단", "url": "planner:planner", "btn": "식단 짜러 가기"},
    {"eyebrow": "1인분 장보기", "title": "대파 한 단 대신\n*딱 한 번* 먹을 만큼", "text": "1인분 · 2인분 · 3~4인분으로 나눠 파는 식재료", "url": "shop:list", "btn": "장보러 가기"},
    {"eyebrow": "보관 가이드", "title": "우유 뜯고 *며칠까지*\n먹어도 될까?", "text": "재료별 일반적인 보관 기간과 보관 팁", "url": "recipe:guide", "btn": "보관법 보기"},
]
QUICK = ["계란", "양파", "두부", "대파", "김치", "감자", "애호박", "돼지고기", "참치캔", "스팸"]


def _ids(request, key="ing"):
    out = []
    for v in request.GET.getlist(key):
        if v.isdigit() and int(v) not in out:
            out.append(int(v))
    return out


def _fridge_ids(user):
    return list(Fridge.objects.filter(member=user).values_list("ingredient_id", flat=True)) if user.is_authenticated else []


def index(request):
    h = request.GET.get("hero", "0")
    n = int(h) % len(HERO) if h.isdigit() else 0
    hero = dict(HERO[n], img=f"img/banner/{n + 1}.jpg", n=n + 1, prev=(n - 1) % len(HERO), next=(n + 1) % len(HERO))
    mserv = request.GET.get("mserv", "1인분")
    products = Product.objects.filter(serving_type=mserv, ingredient__isnull=False,
                                      category__in=["채소", "정육", "달걀·두부", "수산"])[:5]
    se = content.season()
    season = {**se, "ings": Ingredient.objects.filter(name__in=se.get("ingredients", [])),
              "recipe_list": Recipe.objects.filter(id__in=se.get("recipes", []))}
    fy, fy_why = for_you(request.user) if request.user.is_authenticated else ([], "")
    return render(request, "recipe/index.html", {
        "kits": Product.objects.filter(category=KIT_CATEGORY, serving_type="1인분").select_related("recipe")[:6],
        "reviews": Review.objects.select_related("member", "recipe")[:6], "season": season,
        "for_you": fy, "for_you_why": fy_why,
        "hero": hero, "popular": Recipe.objects.prefetch_related("recipe_ingredients__ingredient")[:6],
        "quick": Ingredient.objects.filter(name__in=QUICK), "products": products, "mserv": mserv,
        "main_types": MAIN_TYPES, "dish_quick": ["밥·덮밥", "면·파스타", "국·찌개", "반찬", "간식·디저트"],
    })


def recommend_view(request):
    g = request.GET
    chips = _ids(request)
    # 1) 재료 글자로 추가 / 냉장고 불러오기 → 정리된 주소로 다시 이동
    if "add" in g or "load_fridge" in g:
        if "add" in g:
            ids, miss = parse_names(g.get("add", ""))
            chips += [i for i in ids if i not in chips]
            if miss:
                messages.warning(request, f"'{', '.join(miss)}'은(는) 아직 없는 재료예요. 목록에서 골라 주세요.")
        if "load_fridge" in g:
            if not request.user.is_authenticated:
                messages.info(request, "로그인하면 나의 냉장고를 불러올 수 있어요.")
            else:
                fr = _fridge_ids(request.user)
                chips += [i for i in fr if i not in chips]
                messages.success(request, "나의 냉장고 재료를 불러왔어요." if fr else "나의 냉장고가 비었어요.")
        keep = [(k, v) for k, v in g.lists() if k not in ("add", "load_fridge", "ing")]
        params = [("ing", i) for i in chips] + [(k, x) for k, vs in keep for x in vs]
        return redirect(f"{request.path}?{urlencode(params)}")

    user = request.user
    pref_main = user.pref_main if user.is_authenticated else "전체"
    pref_serv = user.pref_serving if user.is_authenticated else 1
    main, dish, cui = g.get("main", pref_main), g.get("dish", "전체"), g.get("cui", "전체")
    serv = int(g.get("serv", pref_serv)) if str(g.get("serv", pref_serv)).isdigit() else 1
    tag, sort = g.get("tag") or None, g.get("sort", "match")
    results, error = None, ""
    if g.get("run"):
        if not chips and not tag:
            error = "재료를 하나 이상 넣거나 상황별 해시태그를 골라 주세요."
        else:
            dislike = user.dislike_names() if user.is_authenticated else []
            results = recommend(chips, main, dish, cui, tag, dislike, sort)
            if g.get("save") and user.is_authenticated and results:
                names = ", ".join(Ingredient.objects.filter(id__in=chips).values_list("name", flat=True))
                for o in results[:3]:
                    RecommendHistory.objects.create(member=user, recipe=o["recipe"], input_ingredients=names,
                                                    recommend_type=tag if (tag and not chips) else "재료 입력", match_rate=o["rate"])
    return render(request, "recipe/recommend.html", {
        "chips": Ingredient.objects.filter(id__in=chips), "chip_ids": chips, "all_ings": Ingredient.objects.all(),
        "main": main, "dish": dish, "cui": cui, "serv": serv, "tag": tag, "sort": sort,
        "main_types": ["전체"] + MAIN_TYPES, "dish_types": ["전체"] + DISH_TYPES, "cuisines": ["전체"] + CUISINES,
        "servings": SERVINGS, "tags": TAGS, "results": results[:12] if results else results,
        "count": len(results) if results is not None else 0, "error": error, "serv_label": serving_label(serv),
    })


def detail(request, pk):
    r = get_object_or_404(Recipe.objects.prefetch_related("recipe_ingredients__ingredient", "steps", "tags"), pk=pk)
    user = request.user
    serv = request.GET.get("serv", str(user.pref_serving if user.is_authenticated else 1))
    serv = int(serv) if serv.isdigit() and int(serv) in (1, 2, 3) else 1
    chips = _ids(request)
    have = set(chips) | set(_fridge_ids(user))
    mul = serving_mul(serv)
    rows = []
    for ri in r.recipe_ingredients.all():
        ing = ri.ingredient
        state = "pantry" if ing.is_pantry else ("have" if ing.id in have else "miss")
        rows.append({"name": ing.name, "main": ri.is_main, "amount": fmt_amount(ri.amount * mul) + ri.unit, "state": state})
    miss = [ri for ri in need_items(r) if ri.ingredient_id not in have]
    # 같이 사면 좋은 재료: 핵심 재료가 겹치는 다른 레시피에 자주 나오는 재료
    in_r = {ri.ingredient_id for ri in r.recipe_ingredients.all()}
    co = {}
    for o in Recipe.objects.exclude(id=r.id).prefetch_related("recipe_ingredients__ingredient"):
        items = list(o.recipe_ingredients.all())
        if not any(x.is_main and x.ingredient_id in in_r for x in items):
            continue
        for x in items:
            if x.ingredient_id not in in_r and not x.ingredient.is_pantry:
                co[x.ingredient_id] = co.get(x.ingredient_id, 0) + 1
    pair = [p for p in (product_for(i, serv) for i, _ in sorted(co.items(), key=lambda kv: -kv[1])[:4]) if p]
    extra = Product.objects.filter(name="후식 과일컵").first()
    if extra:
        pair.append(extra)
    wished = user.is_authenticated and Wishlist.objects.filter(member=user, recipe=r).exists()
    return render(request, "recipe/detail.html", {
        "r": r, "rows": rows, "miss_count": len(miss), "serv": serv, "servings": SERVINGS, "serv_label": serving_label(serv),
        "chip_ids": chips, "pair": pair, "wished": wished, "days": ["월", "화", "수", "목", "금", "토", "일"],
        "reviews": r.reviews.select_related("member")[:10],
        "kit": Product.objects.filter(recipe=r, serving_type="1인분").first(),
    })


@require_POST
@login_required_back
def add_missing(request, pk):
    r = get_object_or_404(Recipe, pk=pk)
    serv = int(request.POST.get("serv", 1))
    have = {int(x) for x in request.POST.getlist("ing") if x.isdigit()} | set(_fridge_ids(request.user))
    n = 0
    for ri in need_items(r):
        if ri.ingredient_id not in have:
            p = product_for(ri.ingredient_id, serv)
            if p:
                add_to_cart(request.user, p)
                n += 1
    messages.success(request, f"{r.name}에 없는 재료 {n}개를 장바구니에 담았어요.")
    return redirect(request.POST.get("next") or "shop:cart")


@require_POST
@login_required_back
def wish_toggle(request, pk):
    r = get_object_or_404(Recipe, pk=pk)
    w = Wishlist.objects.filter(member=request.user, recipe=r).first()
    if w:
        w.delete()
        messages.info(request, "찜을 풀었어요.")
    else:
        Wishlist.objects.create(member=request.user, recipe=r)
        messages.success(request, "찜했어요.")
    nxt = request.POST.get("next")
    return redirect(nxt) if nxt else redirect("recipe:detail", pk=pk)


@require_POST
@login_required_back
def to_plan(request, pk):
    r = get_object_or_404(Recipe, pk=pk)
    days = ["월", "화", "수", "목", "금", "토", "일"]
    day = request.POST.get("day", "월")
    monday = datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())
    date = monday + datetime.timedelta(days=days.index(day) if day in days else 0)
    MealPlan.objects.update_or_create(member=request.user, plan_date=date, meal_type="저녁",
                                      defaults={"recipe": r, "serving": int(request.POST.get("serv", 1))})
    messages.success(request, f"{day}요일 식단에 넣었어요.")
    return redirect("recipe:detail", pk=pk)


def guide(request):
    cat, q = request.GET.get("cat", "전체"), request.GET.get("q", "").strip()
    qs = Ingredient.objects.all()
    if cat != "전체":
        qs = qs.filter(category=cat)
    if q:
        qs = qs.filter(name__contains=q)
    cats = ["전체", "달걀·두부", "유제품", "채소", "과일", "정육", "수산", "양념", "가공식품"]
    return render(request, "recipe/guide.html", {"items": qs, "cat": cat, "q": q, "cats": cats})


# ---------- 냉장고 사진으로 추천받기 ----------
MAX_PHOTO = 10 * 1024 * 1024  # 10MB


def _photo_context(request, img_url, detected_ids, ids, **extra):
    user = request.user
    dislike = user.dislike_names() if user.is_authenticated else []
    results = photo_top2(ids, dislike)
    return {"img_url": img_url, "detected_ids": detected_ids, "ids": ids,
            "chips": Ingredient.objects.filter(id__in=ids),
            "vegs": Ingredient.objects.filter(category__in=vision.VEG_CATEGORIES).exclude(id__in=ids),
            "results": results, "samples": content.fridge_samples(), **extra}


def _save_photo_history(user, results, names):
    if user.is_authenticated:
        for o in results:
            RecommendHistory.objects.create(member=user, recipe=o["recipe"], input_ingredients=", ".join(names),
                                            recommend_type="사진 분석", match_rate=o["rate"])


def _ids_by_names(names):
    found = dict(Ingredient.objects.filter(name__in=names).values_list("name", "id"))
    return [found[n] for n in names if n in found]


def photo(request):
    """1) 사진 올리기(POST) → 저장 · 분석 → 결과 화면  2) 시연용 예시 사진(?sample=1)"""
    if request.method == "POST":
        f = request.FILES.get("photo")
        if not f:
            messages.error(request, "사진 파일을 골라 주세요.")
            return redirect("recipe:photo")
        if not (f.content_type or "").startswith("image/") or f.size > MAX_PHOTO:
            messages.error(request, "10MB 이하의 사진 파일(JPG, PNG)만 올릴 수 있어요.")
            return redirect("recipe:photo")
        try:
            from PIL import Image
            Image.open(f).verify()
            f.seek(0)
        except Exception:
            messages.error(request, "사진을 읽을 수 없어요. 다른 사진으로 해 주세요.")
            return redirect("recipe:photo")
        fp = FridgePhoto.objects.create(member=request.user if request.user.is_authenticated else None, image=f)
        res = vision.analyze(fp.image.path)
        fp.detected, fp.analyze_mode = ", ".join(res["names"]), res["mode"]
        fp.save(update_fields=["detected", "analyze_mode"])
        ids = _ids_by_names(res["names"])
        dislike = request.user.dislike_names() if request.user.is_authenticated else []
        _save_photo_history(request.user, photo_top2(ids, dislike), res["names"])
        return redirect("recipe:photo_result", pk=fp.pk)

    s = content.fridge_sample(request.GET.get("sample", ""))
    if not s:
        return render(request, "recipe/photo.html", {"samples": content.fridge_samples(), "step": 1})
    preset = _ids_by_names(s["ingredients"])
    ids = _ids(request) if "edit" in request.GET else preset
    ctx = _photo_context(request, static(f"img/fridge/{s['id']}.jpg"), preset, ids, sample=s, step=3 if ids else 2,
                         mode="sample")
    if request.GET.get("save") and ctx["results"]:
        _save_photo_history(request.user, ctx["results"], list(ctx["chips"].values_list("name", flat=True)))
    return render(request, "recipe/photo.html", ctx)


def photo_result(request, pk):
    fp = get_object_or_404(FridgePhoto, pk=pk)
    if fp.member_id and fp.member_id != getattr(request.user, "id", None):
        raise Http404
    detected = _ids_by_names(fp.detected_names())
    ids = _ids(request) if "edit" in request.GET else detected
    ctx = _photo_context(request, fp.image.url, detected, ids, photo=fp, step=3 if ids else 2, mode=fp.analyze_mode)
    if request.GET.get("save") and ctx["results"]:
        _save_photo_history(request.user, ctx["results"], list(ctx["chips"].values_list("name", flat=True)))
    return render(request, "recipe/photo.html", ctx)


@require_POST
@login_required_back
def photo_to_fridge(request):
    ids = [int(x) for x in request.POST.getlist("ing") if x.isdigit()]
    n = 0
    for ing in Ingredient.objects.filter(id__in=ids):
        n += FridgeItem.objects.get_or_create(member=request.user, ingredient=ing)[1]
    messages.success(request, f"나의 냉장고에 {n}개를 저장했어요." if n else "이미 나의 냉장고에 있는 재료예요.")
    return redirect(request.POST.get("next") or "member:mypage")
