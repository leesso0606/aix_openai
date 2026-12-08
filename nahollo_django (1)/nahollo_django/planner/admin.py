from django.contrib import admin
from .models import MealPlan


@admin.register(MealPlan)
class MealPlanAdmin(admin.ModelAdmin):
    list_display = ("member", "plan_date", "meal_type", "recipe", "is_leftover")
