from django.contrib import messages
from django.contrib.auth.decorators import login_required
from member.decorators import login_required_back
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import KIT_CATEGORY, SHOP_CATEGORIES, Cart, OrderItem, Orders, Product
from .services import add_to_cart, shipping_fee


def product_list(request):
    g = request.GET
    kind = "kit" if g.get("type") == "kit" else "ing"  # 식재료 / 밀키트 탭
    cat, q, sort = g.get("cat", "전체"), g.get("q", "").strip(), g.get("sort", "rec")
    serv = g.get("serv", "전체" if kind == "kit" else "1인분")
    vegan = g.get("vegan") == "1"
    qs = Product.objects.filter(status="판매중").select_related("ingredient", "recipe")
    if kind == "kit":
        qs = qs.filter(category=KIT_CATEGORY)
    else:
        qs = qs.exclude(category=KIT_CATEGORY)
        if cat != "전체":
            qs = qs.filter(category=cat)
    if serv == "1인분":
        qs = qs.filter(serving_type__in=["1인분", "소용량"])
    elif serv != "전체":
        qs = qs.filter(serving_type=serv)
    if vegan:
        qs = qs.filter(is_vegan=True)
    if q:
        qs = qs.filter(name__contains=q)
    qs = qs.order_by({"low": "price", "high": "-price"}.get(sort, "id"))
    return render(request, "shop/list.html", {
        "products": qs, "cat": cat, "serv": serv, "q": q, "sort": sort, "vegan": vegan, "kind": kind,
        "cats": ["전체"] + SHOP_CATEGORIES,
        "servs": ["전체", "1인분", "2인분"] if kind == "kit" else ["전체", "1인분", "2인분", "3~4인분"],
    })


def kit_detail(request, pk):
    """밀키트 상세: 레시피 재료 중 기본 양념을 뺀 재료를 손질해서 담아요"""
    from recipe.services import fmt_amount, need_items
    k = get_object_or_404(Product.objects.select_related("recipe"), pk=pk, category=KIT_CATEGORY)
    r = k.recipe
    mul = 2 if k.serving_type == "2인분" else 1
    prep = {"채소": "씻어서 썰어 둠", "과일": "씻어서 썰어 둠", "정육": "한입 크기 손질", "수산": "한입 크기 손질"}
    rows = [{"name": ri.ingredient.name, "amount": fmt_amount(ri.amount * mul) + ri.unit,
             "prep": prep.get(ri.ingredient.category, "소분 포장")} for ri in need_items(r)]
    pantry = [ri.ingredient.name for ri in r.recipe_ingredients.all() if ri.ingredient.is_pantry]
    return render(request, "shop/kit.html", {"k": k, "r": r, "rows": rows, "pantry": pantry,
                                             "options": Product.objects.filter(recipe=r).order_by("serving_type")})


@require_POST
@login_required_back
def cart_add(request):
    p = get_object_or_404(Product, pk=request.POST.get("product"))
    add_to_cart(request.user, p, int(request.POST.get("qty", 1)))
    messages.success(request, f"{p.name} 담았어요.")
    return redirect(request.POST.get("next") or "shop:cart")


@require_POST
@login_required_back
def cart_add_many(request):
    ids = [int(x) for x in request.POST.getlist("product") if x.isdigit()]
    for p in Product.objects.filter(id__in=ids):
        add_to_cart(request.user, p)
    messages.success(request, f"재료 {len(ids)}개를 장바구니에 담았어요.")
    return redirect(request.POST.get("next") or "shop:cart")


@login_required
def cart(request):
    items = Cart.objects.filter(member=request.user).select_related("product__ingredient")
    sub = sum(i.subtotal for i in items)
    return render(request, "shop/cart.html", {"items": items, "sub": sub, "fee": shipping_fee(sub), "total": sub + shipping_fee(sub)})


@require_POST
@login_required_back
def cart_update(request, pk):
    item = get_object_or_404(Cart, pk=pk, member=request.user)
    act = request.POST.get("act")
    if act == "remove":
        item.delete()
    else:
        item.quantity += 1 if act == "plus" else -1
        item.delete() if item.quantity < 1 else item.save()
    return redirect("shop:cart")


@require_POST
@login_required_back
def cart_clear(request):
    Cart.objects.filter(member=request.user).delete()
    return redirect("shop:cart")


@login_required
def order(request):
    items = list(Cart.objects.filter(member=request.user).select_related("product"))
    if not items:
        messages.info(request, "주문할 상품이 없어요.")
        return redirect("shop:list")
    sub = sum(i.subtotal for i in items)
    total = sub + shipping_fee(sub)
    if request.method == "POST":
        receiver, address = request.POST.get("receiver", "").strip(), request.POST.get("address", "").strip()
        if not receiver or not address:
            messages.error(request, "받는 사람과 배송지를 입력해 주세요.")
        else:
            with transaction.atomic():
                o = Orders.objects.create(member=request.user, total_price=total, receiver=receiver, address=address)
                for i in items:
                    OrderItem.objects.create(order=o, product=i.product, quantity=i.quantity, price=i.product.price)
                    i.product.stock = max(0, i.product.stock - i.quantity)
                    i.product.save(update_fields=["stock"])
                Cart.objects.filter(member=request.user).delete()
                request.user.address = address
                request.user.save(update_fields=["address"])
            messages.success(request, f"주문 완료! 주문번호 {o.id}")
            return redirect("/member/mypage/?tab=orders")
    return render(request, "shop/order.html", {"items": items, "sub": sub, "fee": shipping_fee(sub), "total": total})
