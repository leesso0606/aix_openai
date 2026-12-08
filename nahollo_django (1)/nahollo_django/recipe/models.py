from django.conf import settings
from django.db import models

MAIN_TYPES = ["고기", "해산물", "달걀·두부", "채소", "비건"]
DISH_TYPES = ["밥·덮밥", "면·파스타", "국·찌개", "볶음·구이", "반찬", "샐러드", "간식·디저트", "안주"]
CUISINES = ["한식", "양식", "중식", "일식", "아시안"]
ING_CATEGORIES = ["채소", "과일", "정육", "수산", "달걀·두부", "유제품", "양념", "가공식품"]
PANTRY = {"간장", "소금", "설탕", "식용유", "참기름", "후추"}  # 기본 양념: 일치율 계산에서 빼요


class Ingredient(models.Model):
    """재료 + 보관 가이드 (ERD: ingredient)"""
    id = models.BigAutoField(primary_key=True, db_column="ingredient_id")
    name = models.CharField("재료명", max_length=50, unique=True)
    category = models.CharField("재료 분류", max_length=20)
    is_vegan = models.BooleanField("비건 여부", default=True)
    storage_method = models.CharField("보관 방법", max_length=50, blank=True)
    storage_period = models.CharField("일반 보관 기간", max_length=50, blank=True)
    storage_tip = models.CharField("보관 팁", max_length=200, blank=True)

    class Meta:
        db_table = "ingredient"
        ordering = ["id"]

    @property
    def is_pantry(self):
        return self.name in PANTRY

    def __str__(self):
        return self.name


class Recipe(models.Model):
    """레시피 (ERD: recipe)"""
    id = models.BigAutoField(primary_key=True, db_column="recipe_id")
    name = models.CharField("요리명", max_length=100)
    main_type = models.CharField("주재료 분류", max_length=20)
    dish_type = models.CharField("요리 종류", max_length=20)
    cuisine = models.CharField("나라별", max_length=10)
    cook_time = models.IntegerField("조리시간(분)")
    difficulty = models.CharField("난이도", max_length=10, default="쉬움")
    calorie = models.IntegerField("칼로리", null=True, blank=True)
    base_serving = models.IntegerField("기준 인분", default=1)
    popularity = models.IntegerField("인기 점수", default=0)
    description = models.CharField("소개", max_length=500, blank=True)
    image = models.ImageField("대표 사진", upload_to="recipes/", max_length=200, blank=True)

    class Meta:
        db_table = "recipe"
        ordering = ["-popularity"]

    @property
    def is_vegan(self):
        return all(ri.ingredient.is_vegan for ri in self.recipe_ingredients.all())

    def tag_list(self):
        return [t.tag_name for t in self.tags.all()]

    def __str__(self):
        return self.name


class RecipeIngredient(models.Model):
    """레시피 재료 (ERD: recipe_ingredient)"""
    id = models.BigAutoField(primary_key=True, db_column="ri_id")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="recipe_ingredients")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    amount = models.DecimalField("양", max_digits=6, decimal_places=2)
    unit = models.CharField("단위", max_length=10)
    is_main = models.BooleanField("핵심 재료", default=False)

    class Meta:
        db_table = "recipe_ingredient"
        ordering = ["id"]


class RecipeStep(models.Model):
    """조리 순서 (ERD: recipe_step)"""
    id = models.BigAutoField(primary_key=True, db_column="step_id")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="steps")
    step_no = models.IntegerField("순서")
    content = models.CharField("설명", max_length=500)
    image = models.CharField("과정 사진", max_length=200, blank=True)

    class Meta:
        db_table = "recipe_step"
        ordering = ["step_no"]


class RecipeTag(models.Model):
    """레시피 태그 (ERD: recipe_tag)"""
    id = models.BigAutoField(primary_key=True, db_column="tag_id")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="tags")
    tag_name = models.CharField("태그", max_length=30)

    class Meta:
        db_table = "recipe_tag"


class RecommendHistory(models.Model):
    """추천 기록 (ERD: recommend_history)"""
    id = models.BigAutoField(primary_key=True, db_column="history_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="histories")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    input_ingredients = models.CharField("입력 재료", max_length=300, blank=True)
    recommend_type = models.CharField("추천 방식", max_length=20)
    match_rate = models.IntegerField("일치율(%)", null=True, blank=True)
    created_at = models.DateTimeField("추천일", auto_now_add=True)

    class Meta:
        db_table = "recommend_history"
        ordering = ["-created_at", "-id"]


class Wishlist(models.Model):
    """찜 (ERD: wishlist)"""
    id = models.BigAutoField(primary_key=True, db_column="wish_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishes")
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    created_at = models.DateTimeField("찜한 날", auto_now_add=True)

    class Meta:
        db_table = "wishlist"
        unique_together = ("member", "recipe")
        ordering = ["-created_at"]


class FridgePhoto(models.Model):
    """냉장고 야채칸 사진 + 이미지 분석 결과 (ERD: fridge_photo)"""
    id = models.BigAutoField(primary_key=True, db_column="photo_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fridge_photos")
    image = models.ImageField("사진", upload_to="fridge/%Y%m/", max_length=200)
    detected = models.CharField("인식한 재료", max_length=300, blank=True, help_text="쉼표로 구분")
    analyze_mode = models.CharField("분석 방식", max_length=10, default="demo")  # openai / demo
    created_at = models.DateTimeField("올린 날", auto_now_add=True)

    class Meta:
        db_table = "fridge_photo"
        ordering = ["-created_at"]

    def detected_names(self):
        return [s.strip() for s in self.detected.split(",") if s.strip()]
