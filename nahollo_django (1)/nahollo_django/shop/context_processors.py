from django.db.models import Sum


def cart_count(request):
    if request.user.is_authenticated:
        n = request.user.cart_items.aggregate(n=Sum("quantity"))["n"] or 0
    else:
        n = 0
    return {"cart_count": n}
