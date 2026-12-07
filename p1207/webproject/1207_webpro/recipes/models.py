from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Recipe(models.Model):
    class Category(models.TextChoices):
        MAIN = "main", "메인요리"
        SIDE = "side", "반찬"

    member = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=8, choices=Category.choices)
    servings = models.PositiveSmallIntegerField(choices=[(1, "1인분"), (2, "2인분")])
    cook_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    steps = models.TextField()
    icon = models.CharField(max_length=8, default="🍽️")

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, related_name="ingredients", on_delete=models.CASCADE)
    name = models.CharField(max_length=60)
    quantity = models.DecimalField(max_digits=9, decimal_places=2, validators=[MinValueValidator(0.01)])
    unit = models.CharField(max_length=8)


class Bookmark(models.Model):
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["member", "recipe"], name="one_bookmark_per_recipe")]
