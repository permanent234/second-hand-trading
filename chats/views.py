from datetime import timedelta
from django.utils import timezone
from django.db.models import Count, Case, When, Q
from django.db import models
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from chats.models import Message, Conversation
from chats.serializers import ConversationSerializer, MessageSerializer
from user_api.models import User

class IsParticipant(permissions.BasePermission):
    """验证用户是否为会话参与者"""
    def has_object_permission(self, request, view, obj):
        return (obj.participant1 == request.user or
                obj.participant2 == request.user)

class ConversationViewSet(viewsets.ModelViewSet):
    """聊天会话视图集"""
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated, IsParticipant]

    def get_queryset(self):
        """获取当前用户参与的所有会话，并添加未读消息数"""
        user = self.request.user
        queryset = Conversation.objects.filter(
            Q(participant1=user) | Q(participant2=user)
        ).annotate(
            unread_count=Count(
                'messages',
                filter=Q(messages__is_read=False) & ~Q(messages__sender=user)
            )
        ).order_by('-updated_at')
        return queryset

    @action(methods=['GET'], detail=True)
    def messages(self, request, pk=None):
        """获取会话中的所有消息"""
        conversation = self.get_object()
        messages = conversation.messages.all()

        # 标记未读消息为已读
        messages.filter(~Q(sender=request.user), is_read=False).update(is_read=True)
        serializer = MessageSerializer(messages, many=True)
        return Response(
            {
              'code': '01',
              'data': serializer.data
            })

    @action(methods=['POST'], detail=False)
    def start_conversation(self, request):
        """创建新会话或获取已有会话"""
        other_user_id = request.data.get('other_user_id')

        if not other_user_id:
            return Response(
                {'error': 'other_user_id is required'},
                status=status.HTTP_400_BAD_REQUEST)
        try:
            other_user = User.objects.get(id=other_user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User does not exist'},
                status=status.HTTP_404_NOT_FOUND)

        # 检查是否已有会话
        conversation = Conversation.objects.filter(
            Q(participant1=request.user, participant2=other_user) |
            Q(participant1=other_user, participant2=request.user)
        ).first()

        if conversation:
            serializer = ConversationSerializer(conversation)
            return Response({'data': serializer.data, 'code': '01'})

        # 创建新会话
        conversation = Conversation.objects.create(
            participant1=request.user,
            participant2=other_user)

        serializer = ConversationSerializer(conversation)
        return Response({'data': serializer.data, 'code': '01'}, status=status.HTTP_201_CREATED)
class MessageViewSet(viewsets.ModelViewSet):
    """消息视图集"""
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的所有消息"""
        return Message.objects.filter(
            Q(conversation__participant1=self.request.user)
            | Q(conversation__participant2=self.request.user))

    def perform_create(self, serializer):
        """发送消息时更新会话时间"""
        conversation=serializer.validated_data['conversation']

        # 验证用户是否为会话参与者
        if(conversation.participant1!=self.request.user
            and conversation.participant2!=self.request.user):
            raise serializer.ValidationError('用户不是此会话的参与者')

        # "保存消息"
        serializer.save(sender=self.request.user)

        # 更新会话时间
        conversation.save()

    def destroy(self, request, *args, **kwargs):
        """删除消息"""
        message=self.get_object()

        # 检查是否为消息发送者或会话参与者
        if not (message.sender==request.user or
            message.conversation.participant1==request.user or
            message.conversation.participant2==request.user
        ):
            return Response(
                {'error': '用户不是此消息的作者或会话的参与者'},
                status=status.HTTP_403_FORBIDDEN)

        self.perform_destroy(message)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(methods=['GET'], detail=False)
    def unread_count(self, request):
        """
        获取未读消息数
        """
        unread_count = Message.objects.filter(
            conversation__participant1=request.user,
            is_read=False
        ).exclude(sender=request.user).count() + Message.objects.filter(  # 这里加上 exclude
            conversation__participant2=request.user,
            is_read=False
        ).exclude(sender=request.user).count()

        return Response({
            'unread_count': unread_count,
            'code':'01'
        })

    @action(methods=['POST'], detail=True)
    def withdraw(self, request, pk=None):
        """撤回消息（消息保留但标记为以撤回"""
        # # 处理“未传 pk”的情况（避免因 pk 缺失导致的500）
        # if not pk:
        #     return Response(
        #         {'error': '请指定要撤回的消息ID（pk），URL格式应为 /messages/<pk>/withdraw/'},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        message=self.get_object()

        # 检查消息是否在可撤回的时间范围内
        withdraw_window=timedelta(minutes=5)
        if timezone.now()-message.created_at>withdraw_window:
            return Response(
                {
                    'error': '消息已超过撤回时间',
                    "code":'00'
                }
            )

        # 标记消息为已撤回，清空内容
        message.is_withdrawn=True
        # 保存原始内容以便后续可能的审核要求
        if message.image:
            # message.original_image = message.image
            message.image = None
            message.message_type = 'text'

        message.original_content=message.content
        message.content="[消息已撤回]"
        message.save()

        serializer=self.get_serializer(message)
        return Response({
            'data':serializer.data,
            "code":'01'
        })