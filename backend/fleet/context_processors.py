from django.conf import settings

from .roles import get_user_role


def demo_mode(request):
    return {"demo_mode": settings.DEMO_MODE}


def user_role(request):
    return {"user_role": get_user_role(request.user)}
