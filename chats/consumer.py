# chats/consumers.py
import json
import base64
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Conversation, Message
from user_api.models import User
from .serializers import MessageSerializer
from django.utils import timezone
from rest_framework.authtoken.models import Token
from django.core.files.base import ContentFile
import uuid


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            # 首先进行用户认证
            await self.authenticate_user()

            # 检查用户是否认证
            if not self.scope["user"].is_authenticated:
                print("❌ 用户未认证，拒绝连接")
                await self.close()
                return

            # 从URL路由参数中提取对话ID
            self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
            # 定义房间名称
            self.room_group_name = f'chat_{self.conversation_id}'

            print(f"🔍 连接尝试: 用户={self.scope['user'].username}, 对话ID={self.conversation_id}")

            # 验证用户是否参与对话 - 只调用一次
            is_participant = await self.check_participant()
            print('is_participant', is_participant)

            if not is_participant:
                print("❌ 用户不是对话参与者")
                await self.close()
                return

            # 加入房间
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            await self.accept()
            print("✅ WebSocket连接成功建立")

        except Exception as e:
            print(f"❌ 连接过程中发生错误: {e}")
            await self.close()

    async def disconnect(self, close_code):
        # 离开房间 - 添加安全性检查
        if hasattr(self, 'room_group_name') and self.room_group_name:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
        print(f"🔌 WebSocket连接断开，代码: {close_code}")

    # 从webSocket接收消息
    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message_type = text_data_json.get('type', 'text')

            print(f"📨 收到消息类型: {message_type}, 数据: {text_data_json}")

            # 统一处理所有消息类型
            message = await self.save_message(text_data_json)

            if message:
                # 序列化消息
                message_serializer = MessageSerializer(message)
                serialized_data = message_serializer.data
                print(f"📤 发送序列化消息: {serialized_data}")

                # 发送消息到房间
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'chat_message',
                        'message': serialized_data
                    }
                )

                # 发送全局通知给另一个参与者
                await self.send_global_notification(message, serialized_data)

        except Exception as e:
            print(f"❌ 处理消息时出错: {e}")

    # 从房间接收消息
    async def chat_message(self, event):
        message = event['message']
        # 发送消息到webSocket
        await self.send(text_data=json.dumps({
            'message': message,
        }))

    async def global_notification(self, event):
        """处理全局通知事件"""
        notification_data = event['notification']
        await self.send(text_data=json.dumps({
            'notification': notification_data,
        }))

    @database_sync_to_async
    def authenticate_user(self):
        """通过token或session认证用户"""
        try:
            # 方法1: 从查询参数获取token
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

            # 方法2: 如果session认证有效，self.scope['user']应该已经是认证用户
            if hasattr(self.scope['user'], 'is_authenticated') and self.scope['user'].is_authenticated:
                print(f"✅ Session认证成功: 用户={self.scope['user'].username}")
            else:
                print("⚠️ 用户未认证: AnonymousUser")
                self.scope['user'] = None

        except Exception as e:
            print(f"❌ 认证过程中出错: {e}")
            self.scope['user'] = None

    @database_sync_to_async
    def check_participant(self):
        """检查用户是否为对话参与者"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            user = self.scope['user']

            # 检查用户是否是参与者之一
            is_participant = (conversation.participant1.id == user.id or
                              conversation.participant2.id == user.id)
            print(f"参与者检查结果: {is_participant}")

            return is_participant

        except Conversation.DoesNotExist:
            print(f"❌ 对话不存在: {self.conversation_id}")
            return False
        except Exception as e:
            print(f"❌ 检查参与者时出错: {e}")
            return False

    @database_sync_to_async
    def save_message(self, data):
        """保存消息到数据库，支持文本和图片"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            message_type = data.get('type', 'text')

            if message_type == 'text':
                # 文本消息
                message = Message.objects.create(
                    conversation=conversation,
                    sender=self.scope['user'],
                    content=data['content'],
                    message_type='text'
                )
                print(f"✅ 文本消息保存成功: {message.id}")

            elif message_type == 'image':
                # 图片消息
                image_data = data.get('image_data')

                if not image_data:
                    print("❌ 图片数据为空")
                    return None

                print(f"🖼️ 开始处理图片消息")

                # 解码base64图片数据
                try:
                    if ';base64,' in image_data:
                        # 处理 data URL 格式: data:image/png;base64,...
                        format, imgstr = image_data.split(';base64,')
                        ext = format.split('/')[-1] if '/' in format else 'jpg'
                        print(f"📷 检测到Data URL格式, 扩展名: {ext}")
                    else:
                        # 直接base64数据
                        imgstr = image_data
                        ext = 'jpg'
                        print("📷 检测到纯base64数据")

                    # 解码base64
                    image_binary = base64.b64decode(imgstr)
                    print(f"📊 图片数据大小: {len(image_binary)} bytes")

                    # 验证图片数据有效性
                    if len(image_binary) == 0:
                        print("❌ 图片数据解码后为空")
                        return None

                    # 生成唯一文件名：UUID + 时间戳
                    unique_filename = f"chat_image_{uuid.uuid4().hex}_{int(timezone.now().timestamp())}.{ext}"
                    print(f"📝 生成唯一文件名: {unique_filename}")

                    # 创建图片文件
                    image_file = ContentFile(
                        image_binary,
                        name=unique_filename
                    )

                    # 创建消息记录
                    message = Message.objects.create(
                        conversation=conversation,
                        sender=self.scope['user'],
                        message_type='image',
                        image=image_file
                    )

                    print(f"✅ 图片消息保存成功: {message.id}, 图片: {message.image.name}")

                except Exception as e:
                    print(f"❌ 处理图片数据时出错: {e}")
                    return None

            else:
                print(f"❌ 不支持的消息类型: {message_type}")
                return None

            # 更新会话时间
            conversation.updated_at = timezone.now()
            conversation.save()
            return message

        except Exception as e:
            print(f"❌ 保存消息时出错: {e}")
            return None

    async def send_global_notification(self, message, serialized_data):
        print(f"📢 发送全局通知: {message}")
        """发送全局通知给对话的另一个参与者"""
        try:
            # 获取对话信息
            conversation = await database_sync_to_async(Conversation.objects.select_related(
                'participant1', 'participant2'
            ).get)(id=self.conversation_id)

            # 确定另一个参与者
            if conversation.participant1.id == self.scope['user'].id:
                recipient = conversation.participant2
            else:
                recipient = conversation.participant1

            # 如果接收者不是发送者自己
            if recipient.id != self.scope['user'].id:
                # 构造通知数据
                notification_data = {
                    'type': 'new_message',
                    'conversation_id': str(conversation.id),
                    'conversation_name': conversation.participant1.username if conversation.participant2.id ==
                                                                               self.scope[
                                                                                   'user'].id else conversation.participant2.username,
                    'sender': {
                        'id': self.scope['user'].id,
                        'username': self.scope['user'].username,
                        'avatar': self.scope['user'].avatar.url if hasattr(self.scope['user'], 'avatar') and self.scope[
                            'user'].avatar else None
                    },
                    'message': {
                        'id': serialized_data['id'],
                        'content': serialized_data['content'][:50] + '...' if len(serialized_data['content']) > 50 else
                        serialized_data['content'],
                        'type': serialized_data['message_type'],
                        'timestamp': serialized_data['created_at']
                    }
                }

                # 发送到接收者的全局通知房间
                recipient_notification_group = f"user_{recipient.id}_notifications"
                await self.channel_layer.group_send(
                    recipient_notification_group,
                    {
                        'type': 'global_notification',
                        'notification': notification_data
                    }
                )

        except Exception as e:
            print(f"❌ 发送全局通知时出错: {e}")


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
            if str(self.user.id) != str(self.user_id):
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