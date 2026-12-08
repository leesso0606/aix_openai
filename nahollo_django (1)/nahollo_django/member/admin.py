from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Fridge, Member


@admin.register(Member)
class MemberAdmin(UserAdmin):
    list_display = ("username", "name", "email", "pref_main", "pref_serving", "role", "created_at")
    fieldsets = UserAdmin.fieldsets + (("나홀로요리", {"fields": ("name", "phone", "address", "pref_main", "pref_serving", "dislike", "role")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("나홀로요리", {"fields": ("name", "email")}),)


@admin.register(Fridge)
class FridgeAdmin(admin.ModelAdmin):
    list_display = ("member", "ingredient", "quantity", "created_at")
