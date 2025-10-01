# 创建序列化器
from rest_framework import serializers
from chats.models import Conversation, Message, Product, Category
from user_api.models import User


class UserMinSerializer(serializers.ModelSerializer):
    """简化的用户信息序列化器"""

    class Meta:
        model = User
        fields = ['id', 'username', 'avatar']
        # avatar头像


class CategorySerializer(serializers.ModelSerializer):
    """商品分类序列化器"""

    class Meta:
        model = Category
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    seller_info = UserMinSerializer(source='seller', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'title', 'price', 'description',
                  'image', 'category', 'category_name',
                  'seller_info', 'created_at', 'updated_at',
                  'is_active']
        read_only_fields = ['seller']
        # 指定seller字段为只读，确保卖家信息不会被客户端篡改


class MessageSerializer(serializers.ModelSerializer):
    """消息内容序列化器"""
    # 嵌套显示发送者的基本信息
    sender_info = UserMinSerializer(source='sender', read_only=True)
    # 图片URL字段
    image_url = serializers.SerializerMethodField()
    # 消息类型显示名称
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'content', 'conversation', 'sender', 'sender_info',
                  'timestamp', 'is_read', 'is_withdraw', 'message_type',
                  'message_type_display', 'image', 'image_url', 'created_at']
        read_only_fields = ['sender', 'timestamp', 'created_at']

    def get_image_url(self, obj):
        """获取图片的完整URL"""
        if obj.image and hasattr(obj.image, 'url'):
            request = self.context.get('request')
            if request is not None:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def to_representation(self, instance):
        """自定义序列化输出"""
        data = super().to_representation(instance)

        # 根据消息类型清理数据
        if instance.message_type == 'text':
            # 文本消息：确保有内容，清除图片相关字段
            if not data['content']:
                data['content'] = ''
            data['image'] = None
            data['image_url'] = None
        elif instance.message_type == 'image':
            # 图片消息：内容可以为空
            if not data['content']:
                data['content'] = ''

        return data


class ConversationSerializer(serializers.ModelSerializer):
    participant1_info = UserMinSerializer(source='participant1', read_only=True)
    participant2_info = UserMinSerializer(source='participant2', read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'participant1', 'participant2',
                  'participant1_info', 'participant2_info',
                  'last_message', 'created_at', 'updated_at', 'unread_count']
        read_only_fields = ['created_at', 'updated_at']

    def get_last_message(self, obj):
        last_message = obj.messages.order_by('-timestamp').first()
        if last_message:
            # 传递上下文以确保图片URL正确生成
            serializer = MessageSerializer(last_message, context=self.context)
            return serializer.data
        return None