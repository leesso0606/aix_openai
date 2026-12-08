import datetime
from urllib.parse import urlencode

from django.contrib import messages
from member.decorators import login_required_back
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from member.models import Fridge
from recipe.models import Ingredient, Recipe
from recipe.services import SERVINGS, need_items, parse_names
from shop.services import product_for
from .models import MealPlan
from .services import DAYS, build_plan


def _monday():
    t = datetime.date.today()
    return t - datetime.timedelta(days=t.weekday())


def planner(request):
    g = request.GET
    tab = g.get("tab", "leftover")
    left = []
    for v in g.getlist("left") + g.getlist("ing"):
        if v.isdigit() and int(v) not in left:
            left.append(int(v))
    serv = int(g.get("serv", 1)) if g.get("serv", "1").isdigit() else 1
    if "add" in g or "load_fridge" in g or "ing" in g:
        if "add" in g:
            ids, miss = parse_names(g.get("add", ""))
            left += [i for i in ids if i not in left]
            if miss:
                messages.warning(request, f"'{', '.join(miss)}'은(는) 없는 재료예요.")
        if "load_fridge" in g and request.user.is_authenticated:
            left += [i for i in Fridge.objects.filter(member=request.user).values_list("ingredient_id", flat=True) if i not in left]
        params = [("tab", "leftover"), ("serv", serv)] + [("left", i) for i in left]
        if g.get("make"):
            params.append(("make", 1))
        return redirect(f"{request.path}?{urlencode(params)}")

    ctx = {"tab": tab, "serv": serv, "servings": SERVINGS, "left": Ingredient.objects.filter(id__in=left), "left_ids": left,
           "all_ings": Ingredient.objects.all(), "days": DAYS}
    user = request.user
    if tab == "leftover" and g.get("make") and left:
        ctx["plan"] = build_plan(left, serv, user.dislike_names() if user.is_authenticated else [])
    if tab == "week":
        if not user.is_authenticated:
            ctx["need_login"] = True
        else:
            mon = _monday()
            plans = {p.plan_date: p for p in MealPlan.objects.filter(member=user, plan_date__gte=mon, plan_date__lt=mon + datetime.timedelta(days=7), meal_type="저녁").select_related("recipe")}
            week = [{"day": d, "plan": plans.get(mon + datetime.timedelta(days=i))} for i, d in enumerate(DAYS)]
            have = set(Fridge.objects.filter(member=user).values_list("ingredient_id", flat=True))
            need = []
            for w in week:
                if w["plan"]:
                    for ri in need_items(w["plan"].recipe):
                        if ri.ingredient_id not in have and ri.ingredient_id not in need:
                            need.append(ri.ingredient_id)
            shop = [p for p in (product_for(i, serv) for i in need) if p]
            ctx.update(week=week, recipes=Recipe.objects.all().order_by("name"), week_shop=shop, week_total=sum(p.price for p in shop))
    return render(request, "planner/planner.html", ctx)


@require_POST
@login_required_back
def save_plan(request):
    """남은 재료 식단 → 이번 주 월~금 저녁에 저장"""
    mon = _monday()
    rids, notes = request.POST.getlist("recipe"), request.POST.getlist("note")
    for i, rid in enumerate(rids[:5]):
        MealPlan.objects.update_or_create(member=request.user, plan_date=mon + datetime.timedelta(days=i), meal_type="저녁",
                                          defaults={"recipe_id": int(rid), "serving": int(request.POST.get("serv", 1)),
                                                    "is_leftover": True, "leftover_note": (notes[i] if i < len(notes) else "")[:100]})
    messages.success(request, "이번 주 식단에 저장했어요.")
    return redirect("/planner/?tab=week")


@require_POST
@login_required_back
def set_plan(request):
    day = request.POST.get("day")
    if day in DAYS and request.POST.get("recipe", "").isdigit():
        r = get_object_or_404(Recipe, pk=int(request.POST["recipe"]))
        MealPlan.objects.update_or_create(member=request.user, plan_date=_monday() + datetime.timedelta(days=DAYS.index(day)), meal_type="저녁",
                                          defaults={"recipe": r, "is_leftover": False, "leftover_note": ""})
    return redirect("/planner/?tab=week")


@require_POST
@login_required_back
def remove_plan(request, pk):
    MealPlan.objects.filter(pk=pk, member=request.user).delete()
    return redirect("/planner/?tab=week")
