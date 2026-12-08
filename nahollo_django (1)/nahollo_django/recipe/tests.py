"""검증 · 테스트:  python manage.py test

외부 API 없이 돌아가요 (OpenAI 호출은 가짜 객체로 바꿔서 확인해요).
"""
import io
import shutil
import sys
import tempfile
import types
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from board.models import Review
from member.models import Fridge, Member
from shop.models import Cart, Product
from . import vision
from .models import FridgePhoto, Ingredient, Recipe, RecipeIngredient, RecommendHistory
from .services import photo_top2, recommend

TMP_MEDIA = tempfile.mkdtemp()


def jpg_bytes():
    bio = io.BytesIO()
    Image.new("RGB", (40, 30), (120, 200, 120)).save(bio, "JPEG")
    return bio.getvalue()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class BaseData(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        I = {}
        for n, c in [("감자", "채소"), ("양파", "채소"), ("당근", "채소"), ("애호박", "채소"), ("계란", "달걀·두부"),
                     ("부침가루", "가공식품"), ("소금", "양념"), ("돼지고기", "정육")]:
            I[n] = Ingredient.objects.create(name=n, category=c, is_vegan=n not in ("계란", "돼지고기"))
        cls.I = I

        def make(name, main_type, items, pop):
            r = Recipe.objects.create(name=name, main_type=main_type, dish_type="반찬", cuisine="한식", cook_time=15, popularity=pop)
            for n, main in items:
                RecipeIngredient.objects.create(recipe=r, ingredient=I[n], amount=Decimal("1"), unit="개", is_main=main)
            return r
        cls.potato = make("감자채 볶음", "채소", [("감자", True), ("양파", False), ("당근", False), ("소금", False)], 77)
        cls.jeon = make("애호박 달걀전", "채소", [("애호박", True), ("계란", True), ("부침가루", False)], 80)
        cls.pork = make("양파 제육볶음", "고기", [("돼지고기", True), ("양파", False)], 96)
        cls.kit = Product.objects.create(recipe=cls.potato, name="감자채 볶음 밀키트 1인분", category="밀키트",
                                         serving_type="1인분", price=6000, stock=10, is_vegan=True)
        cls.p_potato = Product.objects.create(ingredient=I["감자"], name="감자 1개", category="채소", serving_type="1인분", price=800, stock=10)
        cls.user = Member.objects.create_user(username="hong", password="pw12345!", name="홍길동")


class MatchRateTest(BaseData):
    def test_pantry_is_excluded(self):
        """기본 양념(소금)은 빼고 계산 → 감자·양파·당근이 있으면 100%"""
        top = recommend([self.I["감자"].id, self.I["양파"].id, self.I["당근"].id])[0]
        self.assertEqual(top["recipe"], self.potato)
        self.assertEqual(top["rate"], 100)

    def test_main_ingredient_counts_double(self):
        """핵심 재료 2점, 그 외 1점: 감자(2) / 감자2+양파1+당근1 = 50%"""
        o = next(o for o in recommend([self.I["감자"].id]) if o["recipe"] == self.potato)
        self.assertEqual(o["rate"], 50)
        self.assertEqual({i.name for i in o["miss"]}, {"양파", "당근"})

    def test_dislike_excluded(self):
        names = [o["recipe"].name for o in recommend([self.I["양파"].id], dislike=["돼지고기"])]
        self.assertNotIn("양파 제육볶음", names)


class PhotoTop2Test(BaseData):
    def test_returns_two_in_rate_order(self):
        res = photo_top2([self.I[n].id for n in ["감자", "양파", "당근", "애호박"]])
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]["recipe"], self.potato)  # 100%
        self.assertGreaterEqual(res[0]["rate"], res[1]["rate"])

    def test_empty_input(self):
        self.assertEqual(photo_top2([]), [])


class VisionTest(BaseData):
    def test_keep_known_filters_unknown_and_duplicates(self):
        self.assertEqual(vision.keep_known(["감자", "외계채소", "감자", "양파"]), ["감자", "양파"])

    @mock.patch.dict("os.environ", {}, clear=True)
    def test_demo_mode_without_key(self):
        self.assertEqual(vision.analyze("x.jpg"), {"names": [], "mode": "demo", "error": ""})

    @mock.patch.dict("os.environ", {"OPENAI_API_KEY": "test"})
    def test_openai_result_is_validated(self):
        """OpenAI 응답 중 우리 목록에 없는 이름(브로콜리 아님 → '수박')은 버려요"""
        msg = types.SimpleNamespace(content='{"items": ["감자", "수박", "당근"]}')
        fake_client = mock.MagicMock()
        fake_client.chat.completions.create.return_value = types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
        fake_mod = types.SimpleNamespace(OpenAI=mock.MagicMock(return_value=fake_client))
        f = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
        f.write(jpg_bytes())
        f.close()
        with mock.patch.dict(sys.modules, {"openai": fake_mod}):
            res = vision.analyze(f.name)
        self.assertEqual(res["mode"], "openai")
        self.assertEqual(res["names"], ["감자", "당근"])

    @mock.patch.dict("os.environ", {"OPENAI_API_KEY": "test"})
    def test_openai_error_falls_back_to_demo(self):
        bad = types.SimpleNamespace(OpenAI=mock.MagicMock(side_effect=RuntimeError("network")))
        with mock.patch.dict(sys.modules, {"openai": bad}):
            res = vision.analyze("x.jpg")
        self.assertEqual(res["mode"], "demo")
        self.assertIn("network", res["error"])


class PhotoViewTest(BaseData):
    def upload(self, data=None, name="fridge.jpg", ctype="image/jpeg"):
        f = SimpleUploadedFile(name, data or jpg_bytes(), content_type=ctype)
        return self.client.post(reverse("recipe:photo"), {"photo": f})

    def test_page_opens(self):
        r = self.client.get(reverse("recipe:photo"))
        self.assertContains(r, "냉장고 사진으로 추천받기")

    def test_upload_demo_mode_asks_user_to_pick(self):
        with mock.patch.object(vision, "analyze", return_value={"names": [], "mode": "demo", "error": ""}):
            r = self.upload()
        fp = FridgePhoto.objects.get()
        self.assertRedirects(r, reverse("recipe:photo_result", args=[fp.pk]))
        page = self.client.get(reverse("recipe:photo_result", args=[fp.pk]))
        self.assertContains(page, "사진 속 채소를 골라 주세요")

    def test_upload_analyzed_shows_two_and_saves_history(self):
        self.client.login(username="hong", password="pw12345!")
        with mock.patch.object(vision, "analyze", return_value={"names": ["감자", "양파", "당근", "애호박"], "mode": "openai", "error": ""}):
            r = self.upload()
        page = self.client.get(r["Location"])
        self.assertEqual(len(page.context["results"]), 2)
        self.assertContains(page, "감자채 볶음")
        self.assertEqual(RecommendHistory.objects.filter(member=self.user, recommend_type="사진 분석").count(), 2)
        self.assertEqual(FridgePhoto.objects.get().member, self.user)

    def test_edit_detected_chips(self):
        with mock.patch.object(vision, "analyze", return_value={"names": ["감자"], "mode": "openai", "error": ""}):
            r = self.upload()
        page = self.client.get(r["Location"] + f"?edit=1&ing={self.I['애호박'].id}&ing={self.I['계란'].id}")
        self.assertEqual(page.context["results"][0]["recipe"], self.jeon)

    def test_rejects_non_image(self):
        r = self.upload(data=b"hello", name="a.txt", ctype="text/plain")
        self.assertRedirects(r, reverse("recipe:photo"))
        self.assertFalse(FridgePhoto.objects.exists())

    def test_rejects_broken_image(self):
        self.upload(data=b"not really a jpeg", name="a.jpg")
        self.assertFalse(FridgePhoto.objects.exists())

    def test_other_members_photo_is_hidden(self):
        other = Member.objects.create_user(username="kim", password="pw12345!", name="김")
        fp = FridgePhoto.objects.create(member=other, image=SimpleUploadedFile("a.jpg", jpg_bytes()))
        self.client.login(username="hong", password="pw12345!")
        self.assertEqual(self.client.get(reverse("recipe:photo_result", args=[fp.pk])).status_code, 404)

    def test_sample_photo(self):
        """시연용 예시 사진 1: 감자·양파·당근·애호박 → 1위 감자채 볶음"""
        page = self.client.get(reverse("recipe:photo") + "?sample=1")
        self.assertEqual(page.context["results"][0]["recipe"], self.potato)

    def test_save_to_fridge(self):
        self.client.login(username="hong", password="pw12345!")
        self.client.post(reverse("recipe:photo_to_fridge"), {"ing": [self.I["감자"].id, self.I["양파"].id]})
        self.assertEqual(Fridge.objects.filter(member=self.user).count(), 2)


class ShopKitTest(BaseData):
    def test_kit_tab_and_ingredient_tab(self):
        kits = self.client.get(reverse("shop:list") + "?type=kit").context["products"]
        self.assertEqual(list(kits), [self.kit])
        ings = self.client.get(reverse("shop:list")).context["products"]
        self.assertNotIn(self.kit, list(ings))

    def test_kit_detail_without_pantry(self):
        page = self.client.get(reverse("shop:kit", args=[self.kit.pk]))
        self.assertEqual([x["name"] for x in page.context["rows"]], ["감자", "양파", "당근"])
        self.assertEqual(page.context["pantry"], ["소금"])

    def test_add_kit_to_cart(self):
        self.client.login(username="hong", password="pw12345!")
        self.client.post(reverse("shop:cart_add"), {"product": self.kit.pk})
        self.assertTrue(Cart.objects.filter(member=self.user, product=self.kit).exists())

    def test_recipe_detail_links_kit(self):
        self.assertContains(self.client.get(reverse("recipe:detail", args=[self.potato.pk])), "밀키트로 한 번에 사기")


class MainPageTest(BaseData):
    def test_sections(self):
        Review.objects.create(member=self.user, recipe=self.potato, title="예시 후기", content="맛있어요", rating=5, is_sample=True)
        page = self.client.get(reverse("index"))
        for text in ["냉장고 야채칸, 사진 한 장이면", "오늘의 밀키트", "사용후기", "나를 위한 추천", "제철 재료 기획전"]:
            self.assertContains(page, text)

    def test_for_you_when_logged_in(self):
        self.user.pref_main = "고기"
        self.user.save()
        self.client.login(username="hong", password="pw12345!")
        page = self.client.get(reverse("index"))
        self.assertEqual(page.context["for_you"][0], self.pork)
