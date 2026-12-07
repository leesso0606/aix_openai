from django import forms
from django.forms import inlineformset_factory

from pantry.forms import UNITS
from .models import Recipe, RecipeIngredient


class OptionsForm(forms.Form):
    servings = forms.TypedChoiceField(label="인분", choices=[(1, "1인분"), (2, "2인분")], coerce=int, initial=1)
    category = forms.ChoiceField(label="요리 종류", choices=[("", "전체"), *Recipe.Category.choices], required=False)
    max_minutes = forms.TypedChoiceField(
        label="최대 조리 시간", choices=[(n, f"{n}분") for n in range(10, 61, 10)] + [(15, "15분")],
        coerce=int, initial=30,
    )


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = ["title", "description", "category", "servings", "cook_minutes", "steps"]
        labels = dict(title="요리명", description="소개", category="종류", servings="인분", cook_minutes="조리 시간(분)", steps="조리 순서")
        widgets = {"steps": forms.Textarea(attrs={"rows": 4, "placeholder": "한 줄에 한 단계씩 입력하세요."})}


class RecipeIngredientForm(forms.ModelForm):
    unit = forms.ChoiceField(label="단위", choices=UNITS[1:])

    class Meta:
        model = RecipeIngredient
        fields = ["name", "quantity", "unit"]
        labels = {"name": "재료명", "quantity": "수량"}


IngredientSet = inlineformset_factory(
    Recipe, RecipeIngredient, form=RecipeIngredientForm,
    extra=0, min_num=1, validate_min=True, max_num=20, validate_max=True, can_delete=True,
)
