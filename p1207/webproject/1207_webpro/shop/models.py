import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    class Category(models.TextChoices):
        INGREDIENT = "ingredient", "식재료"
        KIT = "kit", "밀키트"

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=12, choices=Category.choices)
    description = models.TextField()
    price = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
    ingredient_name = models.CharField(max_length=60, blank=True)
    pack_quantity = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0.01)])
    pack_unit = models.CharField(max_length=8, blank=True)
    recipe = models.ForeignKey("recipes.Recipe", null=True, blank=True, on_delete=models.SET_NULL)
    icon = models.CharField(max_length=8, default="🛍️")

    def __str__(self):
        return self.name


class Order(models.Model):
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    checkout_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    recipient_name = models.CharField(max_length=60)
    shipping_address = models.CharField(max_length=220)
    phone = models.CharField(max_length=20)
    ordered_at = models.DateTimeField(auto_now_add=True)

    @property
    def total(self):
        return sum(line.subtotal for line in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL)
    product_name = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.unit_price * self.quantity
