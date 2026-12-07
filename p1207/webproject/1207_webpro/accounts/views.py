from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from recipes.models import Recipe
from shop.models import Order


class SignupForm(UserCreationForm):
    first_name = forms.CharField(label="닉네임", max_length=30)
    email = forms.EmailField(label="이메일", required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "email")


def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("accounts:profile")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    return render(request, "accounts/profile.html", {
        "recipes": Recipe.objects.filter(member=request.user).order_by("-id"),
        "orders": Order.objects.filter(member=request.user).prefetch_related("items").order_by("-id"),
    })
