import json
import base64
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from chats.models import Conversation, Message
from user_api.models import User
from chats.serializers import MessageSerializer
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

        except Exception as e:
            print(f"❌ 处理消息时出错: {e}")

    # 从房间接收消息
    async def chat_message(self, event):
        message = event['message']
        # 发送消息到webSocket
        await self.send(text_data=json.dumps({
            'message': message,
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
                    token = Token.objects.get(key=token_key)
                    self.scope['user'] = token.user
                    print(f"✅ Token认证成功: 用户={token.user.username}")
                    return

            # 方法2: 如果session认证有效，self.scope['user']应该已经是认证用户
            if self.scope['user'].is_authenticated:
                print(f"✅ Session认证成功: 用户={self.scope['user'].username}")
            else:
                print("⚠️ 用户未认证: AnonymousUser")

        except Token.DoesNotExist:
            print("❌ Token无效")
        except Exception as e:
            print(f"❌ 认证过程中出错: {e}")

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
                        ext = format.split('/')[-1]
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