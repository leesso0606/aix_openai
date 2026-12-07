from django import forms
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from pantry.ai import ScanError, image_bytes
from recipes.models import Recipe
from .models import Review


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(label="별점", choices=[(n, f"{n}점") for n in range(5, 0, -1)], coerce=int)
    image = forms.FileField(label="후기 사진 (선택)", required=False)

    class Meta:
        model = Review
        fields = ["rating", "content"]
        labels = {"content": "후기"}
        widgets = {"content": forms.Textarea(attrs={"rows": 5})}

    def clean_image(self):
        upload = self.cleaned_data["image"]
        if upload:
            try:
                return image_bytes(upload, max_size=5 * 1024 * 1024, max_side=1000)
            except ScanError as error:
                raise forms.ValidationError(str(error)) from error
        return None


def detail(request, pk):
    review = get_object_or_404(Review.objects.select_related("recipe").defer("photo"), pk=pk)
    return render(request, "reviews/detail.html", {"review": review})


def photo(request, pk):
    review = get_object_or_404(Review.objects.only("photo"), pk=pk)
    if not review.photo:
        raise Http404
    return HttpResponse(bytes(review.photo), content_type="image/jpeg")


@login_required
def create(request, recipe_id):
    recipe = get_object_or_404(Recipe, pk=recipe_id)
    form = ReviewForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        review = form.save(commit=False)
        review.member = request.user
        review.recipe = recipe
        review.photo = form.cleaned_data["image"]
        review.save()
        return redirect("reviews:detail", pk=review.pk)
    return render(request, "reviews/create.html", {"form": form, "recipe": recipe})
