"""냉장고 야채칸 사진 → 채소 이름 목록 (이미지 분석)

- OPENAI_API_KEY 가 있으면 OpenAI 비전 모델(기본 gpt-4o-mini)에 사진을 보내 채소를 찾아요.
- 키가 없거나 오류가 나면 '시연 모드'로 돌아가요: 빈 목록을 돌려주고, 화면에서 사용자가 채소를 직접 골라요.
- 어떤 경우든 우리 재료 목록(Ingredient)에 있는 이름만 남겨요 → 추천 로직에 바로 쓸 수 있어요.
"""
import base64
import json
import mimetypes
import os

from .models import Ingredient

VEG_CATEGORIES = ["채소", "과일"]
PROMPT = (
    "냉장고 야채칸 사진이에요. 아래 목록에 있는 재료 중 사진에서 분명히 보이는 것만 골라 주세요.\n"
    "목록: {names}\n"
    '답은 JSON 한 줄로만: {{"items": ["재료명", ...]}} (목록에 없는 이름은 쓰지 마세요)'
)


def candidates():
    return list(Ingredient.objects.filter(category__in=VEG_CATEGORIES).values_list("name", flat=True))


def _to_data_url(path):
    mime = mimetypes.guess_type(str(path))[0] or "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def keep_known(names, allowed=None):
    """모델이 돌려준 이름 중 우리 목록에 있는 것만, 순서 유지 · 중복 제거"""
    allowed = set(allowed or candidates())
    out = []
    for n in names:
        n = str(n).strip()
        if n in allowed and n not in out:
            out.append(n)
    return out


def analyze(path):
    """사진 경로 → {"names": [...], "mode": "openai" | "demo", "error": ""}"""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return {"names": [], "mode": "demo", "error": ""}
    try:
        from openai import OpenAI  # pip install openai
        names = candidates()
        client = OpenAI(api_key=key)
        res = client.chat.completions.create(
            model=os.environ.get("OPENAI_VISION_MODEL", "gpt-4o-mini"),
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": [
                {"type": "text", "text": PROMPT.format(names=", ".join(names))},
                {"type": "image_url", "image_url": {"url": _to_data_url(path)}},
            ]}],
            max_tokens=200,
        )
        items = json.loads(res.choices[0].message.content or "{}").get("items", [])
        return {"names": keep_known(items, names), "mode": "openai", "error": ""}
    except Exception as e:  # 키 오류 · 네트워크 · 패키지 없음 → 시연 모드로
        return {"names": [], "mode": "demo", "error": str(e)[:200]}
