"""템플릿 도우미: 접시 그림, 상품 그림, 원 표시, 주소 파라미터 바꾸기"""
import math
import re
from urllib.parse import urlencode

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()
TYPE_COLOR = {"고기": "#B4532A", "해산물": "#E0895A", "달걀·두부": "#F2C14E", "채소": "#6E9F4E", "비건": "#3D7A3A"}
PAL = {"채소": ("#E6EAE2", "#6E9F4E"), "과일": ("#F5E7DA", "#E0895A"), "정육": ("#F2E2DC", "#B4532A"),
       "수산": ("#E3EAEE", "#5C8AA6"), "달걀·두부": ("#F6EED8", "#E0A92E"), "유제품": ("#EEF0F3", "#8FA3B8"),
       "양념": ("#EFE6DE", "#8A5A3C"), "가공식품": ("#EDE9E3", "#8A817A"), "간식": ("#F3E8EC", "#C0607B")}


@register.simple_tag
def recipe_thumb(r, cls=""):
    c, seed = TYPE_COLOR.get(r.main_type, "#888"), r.id * 37
    dots = ""
    for i in range(5):
        a = (seed + i * 71) % 360 * math.pi / 180
        d = 18 + (seed * (i + 3)) % 14
        dots += f'<circle cx="{60 + math.cos(a) * d:.1f}" cy="{60 + math.sin(a) * d * .8:.1f}" r="{4 + i % 3}" fill="{"#F7F1E6" if i % 2 else "#5E8F43"}" opacity=".9"/>'
    bg = "#EFE9E1" if r.id % 2 else "#E6EAE2"
    if r.image:
        return mark_safe(f'<span class="pic th {cls}"><img src="{escape(r.image.url)}" alt="{escape(r.name)}" loading="lazy"></span>')
    return mark_safe(
        f'<span class="pic th {cls}" role="img" aria-label="{escape(r.name)}"><svg viewBox="0 0 120 120" aria-hidden="true"><rect width="120" height="120" fill="{bg}"/>'
        f'<ellipse cx="60" cy="68" rx="44" ry="36" fill="#000" opacity=".06"/><circle cx="60" cy="60" r="42" fill="#fff"/>'
        f'<circle cx="60" cy="60" r="34" fill="#FAF8F4"/><ellipse cx="60" cy="60" rx="27" ry="22" fill="{c}"/>'
        f'<ellipse cx="54" cy="53" rx="12" ry="6" fill="#fff" opacity=".25"/>{dots}</svg></span>')


@register.simple_tag
def product_thumb(p):
    if p.recipe_id:  # 밀키트는 요리 사진(없으면 접시 그림)
        return recipe_thumb(p.recipe, "pth")
    bg, top = PAL.get(p.category, ("#EEE", "#999"))
    word = p.ingredient.name if p.ingredient_id else p.name.split(" ")[0]
    fs = 15 if len(word) > 4 else 19
    if p.image:
        return mark_safe(f'<span class="pic pth"><img src="{escape(p.image.url)}" alt="{escape(p.name)}" loading="lazy"></span>')
    return mark_safe(
        f'<span class="pic pth" role="img" aria-label="{escape(p.name)}"><svg viewBox="0 0 160 200" aria-hidden="true"><rect width="160" height="200" fill="{bg}"/>'
        f'<rect x="34" y="52" width="92" height="104" rx="6" fill="#fff"/><rect x="34" y="52" width="92" height="30" rx="6" fill="{top}"/>'
        f'<text x="80" y="124" text-anchor="middle" font-size="{fs}" font-weight="700" fill="#333">{escape(word)}</text>'
        f'<text x="80" y="144" text-anchor="middle" font-size="11" fill="#888">{escape(p.serving_type)}</text></svg></span>')


@register.filter
def won(n):
    try:
        return f"{int(n):,}원"
    except (TypeError, ValueError):
        return n


@register.simple_tag(takes_context=True)
def qs(context, **changes):
    """현재 주소의 파라미터 일부만 바꾼 ?쿼리 (값이 None이면 지움)"""
    q = context["request"].GET.copy()
    for k, v in changes.items():
        if v is None or v == "":
            q.pop(k, None)
        else:
            q[k] = v
    q.pop("save", None)
    return "?" + q.urlencode()


@register.simple_tag(takes_context=True)
def qs_without(context, key, value):
    """ing=3 처럼 여러 값 중 하나만 뺀 쿼리"""
    q = context["request"].GET.copy()
    vals = [v for v in q.getlist(key) if v != str(value)]
    q.setlist(key, vals)
    q.pop("save", None)
    return "?" + q.urlencode()


@register.simple_tag
def ing_params(ids):
    return urlencode([("ing", i) for i in ids])


@register.filter
def highlight(s):
    """배너 제목: 줄바꿈(\\n)은 <br>, *단어* 는 <em>단어</em> (나머지 글자는 이스케이프)"""
    out = escape(s)
    out = re.sub(r"\*(.+?)\*", r"<em>\1</em>", out)
    return mark_safe(out.replace("\n", "<br>"))
