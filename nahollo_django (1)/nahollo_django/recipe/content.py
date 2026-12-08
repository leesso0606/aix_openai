"""data/seed.json 에서 메인 기획전 · 예시 냉장고 사진 정보를 읽어요"""
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings


@lru_cache(maxsize=1)
def seed():
    return json.loads((Path(settings.BASE_DIR) / "data" / "seed.json").read_text(encoding="utf-8"))


def season():
    return seed().get("season", {})


def fridge_samples():
    """시연용 예시 사진 3장 — 사진은 static/img/fridge/1~3.jpg, 분석 결과는 미리 정해 둔 채소"""
    return seed().get("fridge_samples", [])


def fridge_sample(n):
    return next((s for s in fridge_samples() if str(s["id"]) == str(n)), None)
