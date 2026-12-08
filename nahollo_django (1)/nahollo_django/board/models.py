from django.conf import settings
from django.db import models


class Review(models.Model):
    """요리 후기 (ERD: review)"""
    id = models.BigAutoField(primary_key=True, db_column="review_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    recipe = models.ForeignKey("recipe.Recipe", on_delete=models.CASCADE, related_name="reviews")
    title = models.CharField("제목", max_length=100)
    content = models.TextField("내용")
    rating = models.IntegerField("별점", default=5)
    image = models.ImageField("후기 사진", upload_to="reviews/", max_length=200, blank=True)
    is_sample = models.BooleanField("시연용 예시 후기", default=False)
    created_at = models.DateTimeField("작성일", auto_now_add=True)

    class Meta:
        db_table = "review"
        ordering = ["-created_at"]

    def stars(self):
        return "★" * self.rating + "☆" * (5 - self.rating)


class Notice(models.Model):
    """공지·FAQ (ERD: notice)"""
    id = models.BigAutoField(primary_key=True, db_column="notice_id")
    category = models.CharField("구분", max_length=10)  # 공지 / FAQ
    title = models.CharField("제목", max_length=100)
    content = models.TextField("내용")
    created_at = models.DateTimeField("작성일", auto_now_add=True)

    class Meta:
        db_table = "notice"
        ordering = ["id"]


class Inquiry(models.Model):
    """1:1 문의 (ERD: inquiry)"""
    id = models.BigAutoField(primary_key=True, db_column="inquiry_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inquiries")
    title = models.CharField("제목", max_length=100)
    content = models.TextField("내용")
    answer = models.TextField("답변", blank=True)
    status = models.CharField("처리 상태", max_length=10, default="대기")
    created_at = models.DateTimeField("작성일", auto_now_add=True)

    class Meta:
        db_table = "inquiry"
        ordering = ["-created_at"]
