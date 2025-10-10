# chats/notification_consumer.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework.authtoken.models import Token
from user_api.models import User


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            # 用户认证
            await self.authenticate_user()

            if not self.scope["user"].is_authenticated:
                print("❌ 通知WebSocket用户未认证，拒绝连接")
                await self.close()
                return

            self.user = self.scope["user"]
            self.user_id = self.scope['url_route']['kwargs']['user_id']

            # 验证用户ID匹配
            if self.user.id != self.user_id:
                print("❌ 用户ID不匹配，拒绝连接")
                await self.close()
                return

            # 创建用户通知组
            self.notification_group_name = f"user_{self.user_id}_notifications"

            # 加入通知组
            await self.channel_layer.group_add(
                self.notification_group_name,
                self.channel_name
            )

            await self.accept()
            print(f"✅ 通知WebSocket连接成功 - 用户: {self.user.username} (ID: {self.user_id})")

        except Exception as e:
            print(f"❌ 通知WebSocket连接错误: {e}")
            await self.close()

    async def disconnect(self, close_code):
        # 离开通知组
        if hasattr(self, 'notification_group_name'):
            await self.channel_layer.group_discard(
                self.notification_group_name,
                self.channel_name
            )
        print(f"🔌 通知WebSocket断开 - 用户: {self.user.username if hasattr(self, 'user') else 'Unknown'}")

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type', 'ping')

            if message_type == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong'}))

        except Exception as e:
            print(f"❌ 处理通知WebSocket消息时出错: {e}")

    async def global_notification(self, event):
        """处理全局通知事件"""
        notification_data = event['notification']

        # 发送通知到WebSocket
        await self.send(text_data=json.dumps({
            'notification': notification_data
        }))

    @database_sync_to_async
    def authenticate_user(self):
        """通过token认证用户"""
        try:
            # 从查询参数获取token
            query_string = self.scope.get('query_string', b'').decode('utf-8')
            if query_string:
                params = dict(param.split('=') for param in query_string.split('&') if '=' in param)
                token_key = params.get('token')
                if token_key:
                    try:
                        token = Token.objects.get(key=token_key)
                        self.scope['user'] = token.user
                        print(f"✅ Token认证成功: 用户={token.user.username}")
                        return
                    except Token.DoesNotExist:
                        print("❌ Token无效")
                        return

            # 如果没有token，检查session认证
            if not hasattr(self.scope['user'], 'is_authenticated') or not self.scope['user'].is_authenticated:
                print("⚠️ 用户未认证")
                self.scope['user'] = None

        except Exception as e:
            print(f"❌ 认证过程中出错: {e}")
            self.scope['user'] = None