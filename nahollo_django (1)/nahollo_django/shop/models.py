from django.conf import settings
from django.db import models

SHOP_CATEGORIES = ["채소", "과일", "정육", "수산", "달걀·두부", "유제품", "양념", "가공식품", "간식"]
KIT_CATEGORY = "밀키트"  # 밀키트는 '1인분 장보기 > 밀키트' 탭에 따로 보여요
SERVING_TYPES = ["1인분", "2인분", "3~4인분", "소용량"]
ORDER_STATUS = ["결제완료", "배송중", "배송완료"]


class Product(models.Model):
    """상품 (ERD: product)"""
    id = models.BigAutoField(primary_key=True, db_column="product_id")
    ingredient = models.ForeignKey("recipe.Ingredient", on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    recipe = models.ForeignKey("recipe.Recipe", on_delete=models.SET_NULL, null=True, blank=True, related_name="kits",
                               help_text="밀키트일 때만: 어떤 레시피의 밀키트인지")
    name = models.CharField("상품명", max_length=100)
    category = models.CharField("종류", max_length=20)
    serving_type = models.CharField("인분", max_length=10)
    weight = models.CharField("용량", max_length=30, blank=True)
    price = models.IntegerField("가격")
    stock = models.IntegerField("재고", default=0)
    is_vegan = models.BooleanField("비건 여부", default=False)
    status = models.CharField("판매 상태", max_length=10, default="판매중")
    image = models.ImageField("상품 사진", upload_to="products/", max_length=200, blank=True)

    class Meta:
        db_table = "product"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Cart(models.Model):
    """장바구니 (ERD: cart)"""
    id = models.BigAutoField(primary_key=True, db_column="cart_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField("수량", default=1)
    created_at = models.DateTimeField("담은 날", auto_now_add=True)

    class Meta:
        db_table = "cart"
        unique_together = ("member", "product")

    @property
    def subtotal(self):
        return self.product.price * self.quantity


class Orders(models.Model):
    """주문 (ERD: orders)"""
    id = models.BigAutoField(primary_key=True, db_column="order_id")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    total_price = models.IntegerField("결제 금액")
    receiver = models.CharField("받는 사람", max_length=30)
    address = models.CharField("배송지", max_length=200)
    status = models.CharField("주문 상태", max_length=10, default="결제완료")
    ordered_at = models.DateTimeField("주문일", auto_now_add=True)

    class Meta:
        db_table = "orders"
        ordering = ["-ordered_at"]


class OrderItem(models.Model):
    """주문 상품 (ERD: order_item)"""
    id = models.BigAutoField(primary_key=True, db_column="item_id")
    order = models.ForeignKey(Orders, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField("수량")
    price = models.IntegerField("주문 당시 가격")

    class Meta:
        db_table = "order_item"
