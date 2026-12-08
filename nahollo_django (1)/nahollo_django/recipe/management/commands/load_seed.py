"""가상 데이터 넣기:  python manage.py load_seed

data/seed.json 의 재료 70개 · 레시피 35개 · 상품 137개(밀키트 24개 포함) · 공지/FAQ · 시연용 예시 후기 6개를 DB에 넣어요.
이미 있으면 지우고 다시 넣어요(회원 데이터는 그대로).
나중에 식품안전나라 레시피 DB 같은 공공데이터로 바꿀 때도 이 명령만 고치면 돼요.
"""
import json
import shutil
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from board.models import Notice, Review
from member.models import Member
from recipe.models import Ingredient, Recipe, RecipeIngredient, RecipeStep, RecipeTag
from shop.models import Product


class Command(BaseCommand):
    help = "data/seed.json 가상 데이터를 DB에 넣어요"

    @transaction.atomic
    def handle(self, *args, **opts):
        data = json.loads((Path(settings.BASE_DIR) / "data" / "seed.json").read_text(encoding="utf-8"))
        Product.objects.all().delete()
        Recipe.objects.all().delete()
        Ingredient.objects.all().delete()
        Notice.objects.all().delete()
        for i in data["ingredients"]:
            Ingredient.objects.create(id=i["id"], name=i["name"], category=i["category"], is_vegan=i["is_vegan"],
                                      storage_method=i["storage_method"], storage_period=i["storage_period"], storage_tip=i["storage_tip"])
        for r in data["recipes"]:
            rec = Recipe.objects.create(id=r["id"], name=r["name"], main_type=r["main_type"], dish_type=r["dish_type"], cuisine=r["cuisine"],
                                        cook_time=r["cook_time"], difficulty=r["difficulty"], calorie=r["calorie"], base_serving=r["base_serving"],
                                        popularity=r["popularity"], description=r["description"])
            for x in r["ingredients"]:
                RecipeIngredient.objects.create(recipe=rec, ingredient_id=x["ingredient_id"], amount=Decimal(str(x["amount"])).quantize(Decimal("0.01")),
                                                unit=x["unit"], is_main=bool(x["is_main"]))
            for n, s in enumerate(r["steps"], 1):
                RecipeStep.objects.create(recipe=rec, step_no=n, content=s)
            for t in r["tags"]:
                RecipeTag.objects.create(recipe=rec, tag_name=t)
        for p in data["products"]:
            Product.objects.create(id=p["id"], ingredient_id=p["ingredient_id"], recipe_id=p.get("recipe_id"), name=p["name"], category=p["category"],
                                   serving_type=p["serving_type"], weight=p["weight"], price=p["price"], stock=p["stock"],
                                   is_vegan=p["is_vegan"], status=p["status"])
        # 사진: data/images/products/재료명.jpg → 그 재료의 모든 상품, data/images/recipes/요리명.jpg → 그 레시피
        img_dir = Path(settings.BASE_DIR) / "data" / "images"
        exts = (".jpg", ".jpeg", ".png", ".webp")

        def find(folder, *names):
            # 영문·숫자 이름(i001.jpg, r001.jpg, p071.jpg)을 먼저 찾고, 없으면 한글 이름(양파.jpg)도 찾아요
            for n in names:
                for ext in exts:
                    f = img_dir / folder / f"{n}{ext}"
                    if f.exists():
                        return f
            return None

        # 예전에 복사한 사진은 지우고 다시 연결
        for sub in ("products", "recipes"):
            shutil.rmtree(Path(settings.MEDIA_ROOT) / sub, ignore_errors=True)
        n_img, missing = 0, []
        for p in Product.objects.filter(recipe__isnull=True).select_related("ingredient"):  # 밀키트는 요리 사진을 써요
            f = find("products", f"i{p.ingredient_id:03d}", p.ingredient.name) if p.ingredient_id else find("products", f"p{p.id:03d}", p.name)
            if f:
                with open(f, "rb") as fh:
                    p.image.save(f"product_{p.id}{f.suffix}", File(fh), save=True)
                n_img += 1
            else:
                missing.append(p.name)
        for r in Recipe.objects.all():
            f = find("recipes", f"r{r.id:03d}", r.name)
            if f:
                with open(f, "rb") as fh:
                    r.image.save(f"recipe_{r.id}{f.suffix}", File(fh), save=True)
                n_img += 1
            else:
                missing.append(r.name)
        if missing:
            self.stdout.write(self.style.WARNING(f"사진을 못 찾은 항목 {len(missing)}개: {', '.join(missing[:10])}{' …' if len(missing) > 10 else ''}"))
        self.stdout.write(f"사진 {n_img}장을 연결했어요.")
        for n in data["notices"]:
            Notice.objects.create(category=n["category"], title=n["title"], content=n["content"])
        # 메인 '사용후기' 시연용 예시 후기 — 로그인할 수 없는 예시 회원(sample_1 …)이 쓴 것으로 넣고, 화면에 '예시'로 표시해요
        Review.objects.filter(is_sample=True).delete()
        Member.objects.filter(username__startswith="sample_").delete()
        for v in data.get("reviews", []):
            m = Member.objects.create(username=f"sample_{v['id']}", name=v["name"], is_active=False)
            m.set_unusable_password()
            m.save()
            Review.objects.create(member=m, recipe_id=v["recipe_id"], title=v["title"], content=v["content"],
                                  rating=v["rating"], is_sample=True)
        self.stdout.write(self.style.SUCCESS(
            f"재료 {len(data['ingredients'])}개 · 레시피 {len(data['recipes'])}개 · 상품 {len(data['products'])}개 · 공지/FAQ {len(data['notices'])}개 · 예시 후기 {len(data.get('reviews', []))}개를 넣었어요."))
