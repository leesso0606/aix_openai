import datetime

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from recipe.models import MAIN_TYPES, Ingredient, RecommendHistory, Wishlist
from recipe.services import SERVINGS, parse_names, serving_label
from shop.models import ORDER_STATUS, Orders
from .models import Fridge, Member

TABS = [("profile", "회원정보 수정"), ("pref", "선호 설정"), ("fridge", "나의 냉장고"),
        ("history", "추천받은 요리"), ("wish", "찜한 레시피"), ("orders", "주문내역")]


def login_view(request):
    if request.method == "POST":
        user = authenticate(request, username=request.POST.get("username", "").strip(), password=request.POST.get("password", ""))
        if user:
            login(request, user)
            messages.success(request, f"{user.name} 님 반가워요.")
            return redirect(request.POST.get("next") or "index")
        return render(request, "member/login.html", {"error": "아이디 또는 비밀번호가 맞지 않아요.", "next": request.POST.get("next", "")})
    return render(request, "member/login.html", {"next": request.GET.get("next", "")})


def signup(request):
    if request.method == "POST":
        p = request.POST
        username, pw, name = p.get("username", "").strip(), p.get("password", ""), p.get("name", "").strip()
        if not username or not pw or not name:
            error = "이름, 아이디, 비밀번호를 모두 입력해 주세요."
        elif Member.objects.filter(username=username).exists():
            error = "이미 있는 아이디예요."
        elif pw != p.get("password2"):
            error = "비밀번호가 서로 달라요."
        else:
            user = Member.objects.create_user(username=username, password=pw, name=name, email=p.get("email", ""))
            login(request, user)
            messages.success(request, f"가입을 환영해요, {name} 님.")
            return redirect("index")
        return render(request, "member/signup.html", {"error": error, "form": p})
    return render(request, "member/signup.html")


def logout_view(request):
    logout(request)
    messages.info(request, "로그아웃했어요.")
    return redirect("index")


@login_required
def mypage(request):
    u = request.user
    tab = request.GET.get("tab", "history")
    if request.method == "POST":
        act = request.POST.get("act")
        if act == "profile":
            u.name = request.POST.get("name", u.name).strip() or u.name
            u.phone = request.POST.get("phone", "").strip()
            u.address = request.POST.get("address", "").strip()
            u.save()
            messages.success(request, "저장했어요.")
        elif act == "pref":
            u.pref_main = request.POST.get("pref_main", "전체")
            u.pref_serving = int(request.POST.get("pref_serving", 1))
            ids, _ = parse_names(request.POST.get("dislike", ""))
            u.dislike = ", ".join(Ingredient.objects.filter(id__in=ids).values_list("name", flat=True))
            u.save()
            messages.success(request, "선호 설정을 저장했어요.")
        elif act == "fridge_add":
            ids, miss = parse_names(request.POST.get("names", ""))
            for i in ids:
                Fridge.objects.get_or_create(member=u, ingredient_id=i)
            if miss:
                messages.warning(request, f"'{', '.join(miss)}'은(는) 없는 재료예요.")
        elif act == "fridge_remove":
            Fridge.objects.filter(member=u, ingredient_id=request.POST.get("ingredient")).delete()
        elif act == "next_ship":
            o = Orders.objects.filter(member=u, pk=request.POST.get("order")).first()
            if o and o.status != ORDER_STATUS[-1]:
                o.status = ORDER_STATUS[ORDER_STATUS.index(o.status) + 1]
                o.save()
        elif act == "withdraw":
            u.delete()
            logout(request)
            messages.info(request, "탈퇴했어요.")
            return redirect("index")
        return redirect(f"{request.path}?tab={tab}")

    ctx = {"tab": tab, "tabs": TABS, "serv_label": serving_label(u.pref_serving),
           "counts": {"history": u.histories.count(), "wish": u.wishes.count(), "orders": u.orders.count()}}
    if tab == "history":
        period = int(request.GET.get("p", 30)) if request.GET.get("p", "30").isdigit() else 30
        qs = RecommendHistory.objects.filter(member=u).select_related("recipe")
        if period < 9999:
            qs = qs.filter(created_at__gte=datetime.datetime.now() - datetime.timedelta(days=period))
        ctx.update(histories=qs[:60], period=period, periods=[(30, "최근 1개월"), (90, "3개월"), (9999, "전체")],
                   wished=set(Wishlist.objects.filter(member=u).values_list("recipe_id", flat=True)))
    elif tab == "wish":
        ctx["wishes"] = Wishlist.objects.filter(member=u).select_related("recipe")
    elif tab == "fridge":
        ctx.update(fridge=Fridge.objects.filter(member=u).select_related("ingredient"), all_ings=Ingredient.objects.all())
    elif tab == "orders":
        ctx.update(orders=Orders.objects.filter(member=u).prefetch_related("items__product"), statuses=ORDER_STATUS)
    elif tab == "pref":
        ctx.update(main_types=["전체"] + MAIN_TYPES, servings=SERVINGS)
    return render(request, "member/mypage.html", ctx)
