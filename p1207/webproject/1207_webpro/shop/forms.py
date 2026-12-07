from django import forms
from django.core.validators import RegexValidator
from .models import Order


class CheckoutForm(forms.ModelForm):
    token = forms.UUIDField(widget=forms.HiddenInput)
    phone = forms.CharField(label="연락처", max_length=20, validators=[RegexValidator(r"^[0-9+() -]{8,20}$", "전화번호를 확인해 주세요.")])

    class Meta:
        model = Order
        fields = ["recipient_name", "shipping_address", "phone"]
        labels = {"recipient_name": "수령인", "shipping_address": "배송지"}
