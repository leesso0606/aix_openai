from django.contrib import admin
from .models import FridgePhoto, Ingredient, Recipe, RecipeIngredient, RecipeStep, RecipeTag, RecommendHistory, Wishlist


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 0


class RecipeStepInline(admin.TabularInline):
    model = RecipeStep
    extra = 0


class RecipeTagInline(admin.TabularInline):
    model = RecipeTag
    extra = 0


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "main_type", "dish_type", "cuisine", "cook_time", "popularity")
    list_filter = ("main_type", "dish_type", "cuisine")
    search_fields = ("name",)
    inlines = [RecipeIngredientInline, RecipeStepInline, RecipeTagInline]


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "is_vegan", "storage_method", "storage_period")
    list_filter = ("category", "is_vegan")
    search_fields = ("name",)


@admin.register(RecommendHistory)
class RecommendHistoryAdmin(admin.ModelAdmin):
    list_display = ("member", "recipe", "recommend_type", "match_rate", "created_at")


admin.site.register(Wishlist)


@admin.register(FridgePhoto)
class FridgePhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "member", "detected", "analyze_mode", "created_at")
    list_filter = ("analyze_mode",)
