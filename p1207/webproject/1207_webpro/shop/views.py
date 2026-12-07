from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm
from .models import Order, OrderItem, Product


def index(request):
    category = request.GET.get("category", "ingredient")
    if category not in Product.Category.values:
        category = "ingredient"
    return render(request, "shop/index.html", {
        "products": Product.objects.filter(category=category, is_active=True).order_by("name"),
        "category": category,
    })


def product(request, pk):
    return render(request, "shop/product.html", {"product": get_object_or_404(Product, pk=pk, is_active=True)})


def cart_rows(request):
    cart = request.session.get("cart", {})
    return [
        {"product": p, "quantity": cart[str(p.pk)], "subtotal": p.price * cart[str(p.pk)]}
        for p in Product.objects.filter(pk__in=cart, is_active=True).order_by("category", "id")
    ]


def cart(request):
    rows = cart_rows(request)
    return render(request, "shop/cart.html", {"rows": rows, "total": sum(row["subtotal"] for row in rows)})


@require_POST
def update(request, pk):
    basket = request.session.get("cart", {})
    action = request.POST.get("action")
    key = str(pk)
    if action == "remove":
        basket.pop(key, None)
    else:
        get_object_or_404(Product, pk=pk, is_active=True)
        try:
            quantity = int(request.POST.get("quantity", "1"))
        except ValueError:
            quantity = 0
        if 1 <= quantity <= 99:
            basket[key] = quantity if action == "set" else min(99, basket.get(key, 0) + quantity)
        else:
            messages.error(request, "수량은 1~99 사이로 입력해 주세요.")
    request.session["cart"] = basket
    request.session.pop("checkout_token", None)
    return redirect("shop:cart")


@login_required
def checkout(request):
    rows = cart_rows(request)
    token = request.session.get("checkout_token")
    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            submitted = form.cleaned_data["token"]
            previous = Order.objects.filter(member=request.user, checkout_token=submitted).first()
            if previous:
                return redirect("shop:order", pk=previous.pk)
            if not rows or str(submitted) != token:
                messages.error(request, "장바구니가 변경됐습니다. 주문 내용을 확인해 주세요.")
                return redirect("shop:cart")
            with transaction.atomic():
                order, created = Order.objects.get_or_create(
                    checkout_token=submitted, member=request.user,
                    defaults={field: form.cleaned_data[field] for field in ("recipient_name", "shipping_address", "phone")},
                )
                if created:
                    OrderItem.objects.bulk_create([
                        OrderItem(
                            order=order, product=row["product"], product_name=row["product"].name,
                            quantity=row["quantity"], unit_price=row["product"].price,
                        ) for row in rows
                    ])
            request.session.pop("cart", None)
            request.session.pop("checkout_token", None)
            return redirect("shop:order", pk=order.pk)
    else:
        if not rows:
            return redirect("shop:cart")
        if not token:
            token = request.session["checkout_token"] = str(uuid4())
        form = CheckoutForm(initial={"token": token})
    return render(request, "shop/checkout.html", {"form": form, "total": sum(row["subtotal"] for row in rows)})


@login_required
def order(request, pk):
    entry = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk, member=request.user)
    return render(request, "shop/order.html", {"order": entry})
