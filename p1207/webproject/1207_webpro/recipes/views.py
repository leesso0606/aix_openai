from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import IngredientSet, OptionsForm, RecipeForm
from .matching import ingredient_products, inventory, recipe_details
from .models import Bookmark, Recipe
from shop.models import Product


def recommend(request):
    params = request.GET.copy()
    params.setdefault("servings", "1")
    params.setdefault("max_minutes", "30")
    form = OptionsForm(params)
    stock = inventory(request)
    results = []
    if form.is_valid():
        options = form.cleaned_data
        recipes = Recipe.objects.filter(cook_minutes__lte=options["max_minutes"]).prefetch_related("ingredients")
        if options["category"]:
            recipes = recipes.filter(category=options["category"])
        products = ingredient_products()
        ranked = [recipe_details(recipe, options["servings"], stock, products) for recipe in recipes]
        results = sorted(ranked, key=lambda item: (-item["matched"], item["missing"], item["recipe"].cook_minutes, item["recipe"].pk))[:2]
        kits = {p.recipe_id: p for p in Product.objects.filter(is_active=True, category="kit", recipe_id__in=[r["recipe"].pk for r in results]).order_by("-id")}
        for result in results:
            result["kit"] = kits.get(result["recipe"].pk)
    return render(request, "recipes/recommend.html", {"form": form, "results": results, "stock": sorted(stock[0])})


def index(request):
    recipes = Recipe.objects.order_by("-id")
    if request.user.is_authenticated:
        saved = recipes.filter(Q(bookmark__member=request.user) | Q(reviews__member=request.user, reviews__rating=5)).distinct()
    else:
        saved = Recipe.objects.none()
    return render(request, "recipes/index.html", {"recipes": recipes, "saved": saved})


def detail(request, pk):
    recipe = get_object_or_404(Recipe.objects.prefetch_related("ingredients", "reviews"), pk=pk)
    bookmarked = request.user.is_authenticated and Bookmark.objects.filter(member=request.user, recipe=recipe).exists()
    kit = Product.objects.filter(category="kit", recipe=recipe, is_active=True).first()
    return render(request, "recipes/detail.html", {
        "recipe": recipe, "steps": recipe.steps.splitlines(), "bookmarked": bookmarked, "kit": kit,
    })


@login_required
@require_POST
def bookmark(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.POST.get("action") == "remove":
        Bookmark.objects.filter(member=request.user, recipe=recipe).delete()
    else:
        Bookmark.objects.get_or_create(member=request.user, recipe=recipe)
    return redirect("recipes:detail", pk=pk)


@login_required
def create(request):
    data = request.POST if request.method == "POST" else None
    form = RecipeForm(data)
    ingredients = IngredientSet(data, instance=form.instance)
    if request.method == "POST" and form.is_valid() and ingredients.is_valid():
        with transaction.atomic():
            recipe = form.save(commit=False)
            recipe.member = request.user
            recipe.save()
            ingredients.save()
        messages.success(request, "레시피를 등록했습니다.")
        return redirect("recipes:detail", pk=recipe.pk)
    return render(request, "recipes/create.html", {"form": form, "ingredients": ingredients})


@require_POST
def clear(request):
    request.session.pop("extra_ingredients", None)
    return redirect("recipes:recommend")
