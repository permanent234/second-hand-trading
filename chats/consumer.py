import json#处理JSON数据的序列化与反序列化
from channels.generic.websocket import AsyncWebsocketConsumer
# 将同步数据库操作转化为异步操作
from channels.db import database_sync_to_async
from chats.models import Conversation,Message
from user_api.models import User
from chats.serializers import MessageSerializer
# 时间处理
from django.utils import timezone


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # 从URL路由参数中提取对话ID
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        # 定义房间名称
        self.room_group_name = f'chat_{self.conversation_id}'
        # 验证用户是否参与对话
        is_participant= await self.check_participant()
        if not is_participant:
            await self.close()
            return

        if await self.is_participant():
            # 加入房间
            await self.channel_layer.group_add(
                self.room_group_name,
                # 当前链接的唯一标识
                self.channel_name
            )
            await self.accept()
        else:
            await self.close()

    async def disconnect(self, close_code):
        # 离开房间
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )


    # 从webSocket接收消息
    async def receive(self, text_data):
        text_data_json=json.loads(text_data)
        content=text_data_json['content']

        # 保存消息到数据库
        message=await self.save_message(content)

        # 序列化消息
        message_serializer=MessageSerializer(message)

        # 发送消息到房间
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type':'chat_message',
                'message':message_serializer.data
            }
        )

    # 从房间接收消息
    async def chat_message(self, event):
        message = event['message']

        # 发送消息到webSocket
        await self.send(text_data=json.dumps({
            'message': message,
        }))

    @database_sync_to_async
    def check_participant(self):
        # 同步ORM操作：检查用户是否为对话参与者
        try:
            conversation=Conversation.objects.get(
                id=self.conversation_id)
            user=self.scope['user']
            return (conversation.participant1==user or
                    conversation.participant2== user)
        except Conversation.DoesNotExist:
            return False

    @database_sync_to_async
    def get_conversation(self):
        # 同步ORM操作：查询对话对象
        return Conversation.objects.get(id=self.Conversation_id)

    @database_sync_to_async
    def save_message(self, content):
        # 同步ORM操作：保存消息到数据库
        conversation=Conversation.objects.get(id=self.conversation_id)
        message=Message.objects.create(
            conversation=conversation,
            sender=self.scope['user'],
            content=content
        )

        # 更新会话时间
        conversation.save()
        return message