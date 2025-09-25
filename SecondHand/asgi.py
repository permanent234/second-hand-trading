"""
ASGI config for SecondHand project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
# 处理传统的HTTP请求
from django.core.asgi import get_asgi_application
#协议路由器，根据URL路径分发websocket请求到对应的消费者
from channels.routing import ProtocolTypeRouter, URLRouter
# 获取当前登录用户
from channels.auth import AuthMiddlewareStack
#协议路由器，根据URL路径分发websocket请求到对应的消费者
from channels.routing import ProtocolTypeRouter, URLRouter
import chats.routing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "SecondHand.settings")

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            chats.routing.websocket_urlpatterns
        )
    ),
})
