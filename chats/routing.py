# chats/routing.py
from django.urls import re_path
from chats import consumer

# 注意：这里必须使用 websocket_urlpatterns 作为变量名
websocket_urlpatterns = [
    re_path(r'ws/chat/(?P<conversation_id>[^/]+)/$', consumer.ChatConsumer.as_asgi()),
    re_path(r'ws/notifications/(?P<user_id>[^/]+)/$', consumer.NotificationConsumer.as_asgi()),
]