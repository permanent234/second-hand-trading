"""
ASGI config for SecondHand project.

It exposes the ASGI callable as a module-level variable named `[application](file://d:\houduangxiangmu\second-hand\SecondHand\asg2.py#L22-L29)`.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
# 必须在其他导入之前设置环境变量
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "SecondHand.settings")

# 处理传统的HTTP请求
from django.core.asgi import get_asgi_application
#协议路由器，根据URL路径分发websocket请求到对应的消费者
from channels.routing import ProtocolTypeRouter, URLRouter
# 获取当前登录用户
from channels.auth import AuthMiddlewareStack

# 延迟导入 Django 相关模块，确保 Django 设置已加载
from django.urls import re_path

# 先定义 HTTP 应用
django_asgi_app = get_asgi_application()

# 延迟导入路由，确保 Django 已完全初始化
def get_websocket_routing():
    import chats.routing
    return chats.routing.websocket_urlpatterns

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            get_websocket_routing()
        )
    ),
})