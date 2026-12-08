from django.contrib.auth.models import AbstractUser
from django.db import models


class Member(AbstractUser):
    """회원 (ERD: member). 아이디·비밀번호는 Django 기본 username/password 를 그대로 써요."""
    id = models.BigAutoField(primary_key=True, db_column="member_id")
    name = models.CharField("이름", max_length=30)
    phone = models.CharField("연락처", max_length=20, blank=True)
    address = models.CharField("배송지", max_length=200, blank=True)
    pref_main = models.CharField("선호 요리 분류", max_length=20, default="전체")
    pref_serving = models.IntegerField("기본 인분", default=1)  # 1, 2, 3(=3~4인분)
    dislike = models.CharField("안 먹는 재료", max_length=200, blank=True, help_text="쉼표로 구분")
    role = models.CharField("권한", max_length=10, default="USER")
    created_at = models.DateTimeField("가입일", auto_now_add=True)

    REQUIRED_FIELDS = ["name", "email"]

    class Meta:
        db_table = "member"

    def dislike_names(self):
        return [s.strip() for s in self.dislike.split(",") if s.strip()]

    def __str__(self):
        return f"{self.name}({self.username})"


class Fridge(models.Model):
    """나의 냉장고 (ERD: fridge)"""
    id = models.BigAutoField(primary_key=True, db_column="fridge_id")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="fridge")
    ingredient = models.ForeignKey("recipe.Ingredient", on_delete=models.CASCADE)
    quantity = models.CharField("남은 양", max_length=20, blank=True)
    created_at = models.DateTimeField("등록일", auto_now_add=True)

    class Meta:
        db_table = "fridge"
        unique_together = ("member", "ingredient")
