from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.forms import modelformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import ai
from .forms import IngredientForm, ScanForm, UNITS
from .models import PantryItem

ScanItems = modelformset_factory(
    PantryItem, form=IngredientForm, extra=0, can_delete=True,
    max_num=30, validate_max=True, absolute_max=40,
)


@login_required
def index(request):
    return render(request, "pantry/index.html", {
        "items": PantryItem.objects.filter(member=request.user).order_by("expiry_date", "name"),
        "today": timezone.localdate(),
    })


def scan(request):
    form = ScanForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        source = form.cleaned_data["source"]
        try:
            result = ai.recognize(form.cleaned_data["image"], source)
        except ai.ScanError as error:
            form.add_error("image", str(error))
        else:
            units = dict(UNITS)
            items = []
            for item in result.ingredients[:29]:
                name = item.name.strip()[:60]
                if not name:
                    continue
                unit = item.unit if item.unit in units else ""
                quantity = item.quantity if unit and item.quantity and 0 < item.quantity < 10_000_000 else None
                items.append({"name": name, "quantity": round(quantity, 2) if quantity and quantity >= 0.01 else None, "unit": unit})
            request.session["scan_items"] = items
            request.session["scan_source"] = source
            request.session["scan_unreadable"] = [value[:80] for value in result.unreadable[:15]]
            return redirect("pantry:confirm")
    return render(request, "pantry/scan.html", {"form": form})


def confirm(request):
    initial = request.session.get("scan_items", [])
    source = request.session.get("scan_source", PantryItem.Source.MANUAL)
    if request.GET.get("mode") == "manual" and request.method == "GET":
        for key in ("scan_items", "scan_source", "scan_unreadable"):
            request.session.pop(key, None)
        return redirect("pantry:confirm")
    data = request.POST if request.method == "POST" else None
    formset = ScanItems(data, queryset=PantryItem.objects.none(), initial=[*initial, {}] if data is None else None)
    if data is None:
        formset.extra = len(initial) + 1
    if data is not None and formset.is_valid():
        items = [
            form.cleaned_data
            for form in formset.forms
            if form.cleaned_data.get("name") and not form.cleaned_data.get("DELETE")
        ]
        if not items:
            messages.error(request, "재료를 한 가지 이상 입력해 주세요.")
        elif request.POST.get("action") == "save":
            if not request.user.is_authenticated:
                messages.error(request, "냉장고에 저장하려면 로그인해 주세요. 로그인 없이 요리 추천도 가능합니다.")
            else:
                with transaction.atomic():
                    PantryItem.objects.bulk_create([
                        PantryItem(
                            member=request.user, source=source, name=item["name"],
                            quantity=item["quantity"], unit=item["unit"], expiry_date=item["expiry_date"],
                        ) for item in items
                    ])
                for key in ("scan_items", "scan_source", "scan_unreadable"):
                    request.session.pop(key, None)
                messages.success(request, "냉장고에 재료를 저장했습니다.")
                return redirect("pantry:index")
        else:
            request.session["extra_ingredients"] = [
                {"name": item["name"], "quantity": str(item["quantity"]) if item["quantity"] is not None else None, "unit": item["unit"]}
                for item in items
            ]
            return redirect("recipes:recommend")
    return render(request, "pantry/confirm.html", {"formset": formset, "unreadable": request.session.get("scan_unreadable", []), "source": source})


@login_required
def edit(request, pk):
    item = get_object_or_404(PantryItem, pk=pk, member=request.user)
    form = IngredientForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("pantry:index")
    return render(request, "pantry/edit.html", {"form": form, "item": item})


@login_required
@require_POST
def delete(request, pk):
    get_object_or_404(PantryItem, pk=pk, member=request.user).delete()
    return redirect("pantry:index")
