from django.contrib import admin
from .models import Inquiry, Notice, Review


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "title", "created_at")


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("id", "member", "title", "status", "created_at")
    list_editable = ("status",)
    fields = ("member", "title", "content", "answer", "status")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "member", "recipe", "title", "rating", "created_at")
