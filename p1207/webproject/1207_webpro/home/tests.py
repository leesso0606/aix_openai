from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

import httpx
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openai import OpenAI
from PIL import Image

from pantry.models import PantryItem
from recipes.models import Recipe
from shop.models import Order, Product


def picture():
    buffer = BytesIO()
    Image.new("RGB", (40, 40), "green").save(buffer, "PNG")
    return SimpleUploadedFile("sample.png", buffer.getvalue(), content_type="image/png")


class SiteFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.member = User.objects.create_user("cook", password="random-secret-42")

    def test_home_and_manual_recommendation_for_guest(self):
        self.assertContains(self.client.get("/"), "오늘 무슨 요리를")
        self.assertContains(self.client.get(reverse("pantry:confirm")), 'name="form-0-name"')
        response = self.client.post(reverse("pantry:confirm"), {
            "form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 0,
            "form-0-name": "양파", "form-0-quantity": "85", "form-0-unit": "g", "action": "recommend",
        })
        self.assertRedirects(response, reverse("recipes:recommend"))
        response = self.client.get("/recommend/?category=main&servings=2&max_minutes=20")
        self.assertEqual(len(response.context["results"]), 2)
        recipe = next(result for result in response.context["results"] if result["recipe"].title == "채소볶음밥")
        onion = next(row for row in recipe["rows"] if row["ingredient"].name == "양파")
        self.assertEqual(onion["deficit"], 15)
        self.assertEqual(onion["pack_count"], 1)

    @override_settings(OPENAI_API_KEY="test-only")
    def test_photo_and_receipt_use_image_api_and_save_confirmed_rows(self):
        self.client.force_login(self.member)
        for source, quantity in [("photo", None), ("receipt", 3)]:
            with self.subTest(source=source):
                instruction_fragment = {"photo": "채소칸 사진", "receipt": "영수증에 적힌"}[source]
                def fake_api(request):
                    import json
                    body = json.loads(request.content)
                    self.assertIn(instruction_fragment, body["instructions"])
                    self.assertFalse(body["store"])
                    self.assertTrue(body["input"][0]["content"][0]["image_url"].startswith("data:image/jpeg;base64,"))
                    return httpx.Response(200, json={
                        "id": "resp_example", "object": "response", "created_at": 1, "status": "completed",
                        "model": "gpt-5.4-mini", "output": [{
                            "id": "msg_example", "role": "assistant", "status": "completed", "type": "message",
                            "content": [{"type": "output_text", "text": json.dumps({
                                "ingredients": [{"name": "양파", "quantity": quantity, "unit": "개" if quantity else None}],
                                "unreadable": [],
                            }), "annotations": []}],
                        }],
                    })
                api = OpenAI(api_key="test-only", http_client=httpx.Client(transport=httpx.MockTransport(fake_api)))
                with patch("pantry.ai.OpenAI", return_value=api):
                    response = self.client.post(reverse("pantry:scan"), {"source": source, "image": picture()})
                self.assertRedirects(response, reverse("pantry:confirm"))
                response = self.client.post(reverse("pantry:confirm"), {
                    "form-TOTAL_FORMS": 2, "form-INITIAL_FORMS": 0, "form-0-name": "양파",
                    "form-0-quantity": quantity or "", "form-0-unit": "개" if quantity else "",
                    "action": "save",
                })
                self.assertRedirects(response, reverse("pantry:index"))
                self.assertEqual(PantryItem.objects.get(source=source).quantity, quantity)

    @override_settings(OPENAI_API_KEY="")
    def test_missing_key_and_invalid_image(self):
        url = reverse("pantry:scan")
        self.assertContains(self.client.post(url, {"source": "photo", "image": picture()}), "OPENAI_API_KEY")
        bad = SimpleUploadedFile("not-image.png", b"not an image")
        self.assertContains(self.client.post(url, {"source": "receipt", "image": bad}), "이미지를 읽을 수 없습니다")

    def test_pantry_permissions_and_expiry(self):
        other = User.objects.create_user("other")
        today = timezone.localdate()
        PantryItem.objects.create(member=self.member, name="임박 재료", expiry_date=today + timedelta(days=2))
        secret = PantryItem.objects.create(member=other, name="다른 회원 재료", expiry_date=today)
        self.client.force_login(self.member)
        self.assertContains(self.client.get("/"), "임박 재료")
        self.assertNotContains(self.client.get("/"), secret.name)
        self.assertEqual(self.client.post(reverse("pantry:delete", args=[secret.pk])).status_code, 404)

    def test_checkout_and_retry(self):
        self.client.force_login(self.member)
        for category in ("ingredient", "kit"):
            product = Product.objects.filter(category=category).first()
            self.client.post(reverse("shop:update", args=[product.pk]), {"quantity": 2})
        self.assertContains(self.client.get(reverse("shop:cart")), "밀키트")
        url = reverse("shop:checkout")
        data = {
            "recipient_name": "시연", "shipping_address": "서울시 샘플 주소",
            "phone": "010-0000-0000", "token": str(self.client.get(url).context["form"].initial["token"]),
        }
        response = self.client.post(url, data)
        order = Order.objects.get()
        self.assertRedirects(response, reverse("shop:order", args=[order.pk]))
        self.assertEqual(order.items.count(), 2)
        self.assertRedirects(self.client.post(url, data), reverse("shop:order", args=[order.pk]))
        self.assertEqual(Order.objects.count(), 1)

    def test_create_recipe_bookmark_and_review_photo(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse("recipes:create"), {
            "title": "내 반찬", "category": "side", "servings": 1, "cook_minutes": 10,
            "steps": "썬다.\n볶는다.", "ingredients-TOTAL_FORMS": 1, "ingredients-INITIAL_FORMS": 0,
            "ingredients-0-name": "양파", "ingredients-0-quantity": "20", "ingredients-0-unit": "g",
        })
        recipe = Recipe.objects.get(member=self.member)
        self.assertRedirects(response, reverse("recipes:detail", args=[recipe.pk]))
        self.client.post(reverse("recipes:bookmark", args=[recipe.pk]), {"action": "add"})
        self.assertEqual(self.client.get(reverse("recipes:index")).context["saved"].get(), recipe)
        self.client.post(reverse("reviews:create", args=[recipe.pk]), {
            "rating": 5, "content": "간단해서 자주 만들어요.", "image": picture(),
        })
        review = recipe.reviews.get()
        self.assertEqual(self.client.get(reverse("reviews:photo", args=[review.pk]))["Content-Type"], "image/jpeg")
        self.assertContains(self.client.get("/"), review.content)
