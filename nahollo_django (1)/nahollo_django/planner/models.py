from django.conf import settings
from django.db import models


class MealPlan(models.Model):
    """식단 (ERD: meal_plan)"""
    id = models.BigAutoField(primary_key=True, db_column="plan_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="meal_plans")
    recipe = models.ForeignKey("recipe.Recipe", on_delete=models.CASCADE)
    plan_date = models.DateField("날짜")
    meal_type = models.CharField("끼니", max_length=10, default="저녁")
    serving = models.IntegerField("인분", default=1)
    is_leftover = models.BooleanField("남은 재료 식단", default=False)
    leftover_note = models.CharField("이어쓰기 메모", max_length=100, blank=True)

    class Meta:
        db_table = "meal_plan"
        unique_together = ("member", "plan_date", "meal_type")
        ordering = ["plan_date"]
