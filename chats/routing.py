from django.urls import re_path
from chats import consumer

websocket_urlpatterns = [
    re_path(r'ws/chat/(?P<conversation_id>\w+)/$', consumer.ChatConsumer.as_asgi()),
]