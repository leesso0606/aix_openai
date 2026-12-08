from django.contrib import messages
from member.decorators import login_required_back
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from recipe.models import Recipe
from .models import Inquiry, Notice, Review


def _image_or_blank(f):
    """후기 사진: 5MB 이하 이미지만 받아요"""
    if not f or not (f.content_type or "").startswith("image/") or f.size > 5 * 1024 * 1024:
        return ""
    return f


def community(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("member:login")
        p = request.POST
        if p.get("title", "").strip() and p.get("content", "").strip():
            Review.objects.create(member=request.user, recipe=get_object_or_404(Recipe, pk=p.get("recipe")),
                                  title=p["title"].strip()[:100], content=p["content"].strip(), rating=int(p.get("rating", 5)),
                                  image=_image_or_blank(request.FILES.get("image")))
            messages.success(request, "후기를 등록했어요.")
        return redirect("board:community")
    return render(request, "board/community.html", {
        "reviews": Review.objects.select_related("member", "recipe")[:50],
        "recipes": Recipe.objects.order_by("name"), "ratings": [5, 4, 3, 2, 1],
    })


@require_POST
@login_required_back
def review_delete(request, pk):
    Review.objects.filter(pk=pk, member=request.user).delete()
    return redirect("board:community")


def support(request):
    tab = request.GET.get("tab", "notice")
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("member:login")
        if request.POST.get("title", "").strip() and request.POST.get("content", "").strip():
            Inquiry.objects.create(member=request.user, title=request.POST["title"].strip()[:100], content=request.POST["content"].strip())
            messages.success(request, "문의를 등록했어요.")
        return redirect("/board/support/?tab=ask")
    ctx = {"tab": tab, "tabs": [("notice", "공지사항"), ("faq", "FAQ"), ("ask", "1:1 문의")]}
    if tab == "ask":
        ctx["mine"] = Inquiry.objects.filter(member=request.user) if request.user.is_authenticated else []
    else:
        ctx["notices"] = Notice.objects.filter(category="공지" if tab == "notice" else "FAQ")
    return render(request, "board/support.html", ctx)
