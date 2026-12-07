from django import forms
from .models import PantryItem

UNITS = [("", "선택"), ("개", "개"), ("g", "g"), ("kg", "kg"), ("ml", "ml"), ("L", "L"), ("봉", "봉"), ("팩", "팩"), ("장", "장"), ("큰술", "큰술")]


class IngredientForm(forms.ModelForm):
    unit = forms.ChoiceField(choices=UNITS, required=False, label="단위")

    class Meta:
        model = PantryItem
        fields = ["name", "quantity", "unit", "expiry_date"]
        labels = {"name": "재료명", "quantity": "수량", "expiry_date": "포장지 기한"}
        widgets = {"expiry_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean(self):
        data = super().clean()
        if data.get("quantity") is not None and not data.get("unit"):
            self.add_error("unit", "수량의 단위를 선택해 주세요.")
        return data


class ScanForm(forms.Form):
    source = forms.ChoiceField(choices=[("photo", "냉장고 사진"), ("receipt", "영수증")])
    image = forms.FileField(label="이미지")
