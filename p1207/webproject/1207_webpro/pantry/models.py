from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class PantryItem(models.Model):
    class Source(models.TextChoices):
        PHOTO = "photo", "냉장고 사진"
        RECEIPT = "receipt", "영수증"
        MANUAL = "manual", "직접 입력"

    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=60)
    quantity = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0.01)])
    unit = models.CharField(max_length=8, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=8, choices=Source.choices, default=Source.MANUAL)
