from functools import wraps
from urllib.parse import quote, urlparse

from django.contrib import messages
from django.shortcuts import redirect


def login_required_back(view):
    """POST 버튼(담기·찜 등)을 비회원이 누르면 로그인 후 보던 화면으로 돌아오게 해요."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return view(request, *args, **kwargs)
        messages.info(request, "로그인이 필요해요.")
        back = request.POST.get("next") or urlparse(request.META.get("HTTP_REFERER", "/")).path or "/"
        return redirect(f"/member/login/?next={quote(back)}")
    return wrapper
