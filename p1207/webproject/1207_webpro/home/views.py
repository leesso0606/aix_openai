from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from pantry.models import PantryItem
from reviews.models import Review


def index(request):
    today = timezone.localdate()
    expiring = PantryItem.objects.none()
    if request.user.is_authenticated:
        expiring = PantryItem.objects.filter(
            member=request.user, expiry_date__range=(today, today + timedelta(days=3))
        ).order_by("expiry_date", "name")
    return render(request, "home/index.html", {
        "reviews": Review.objects.select_related("recipe").order_by("-id")[:5],
        "expiring": expiring,
    })
