# 创建序列化器
from rest_framework import serializers
from chats.models import Conversation,Message,Product,Category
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
    category_name= serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'title', 'price', 'description',
                  'image','category', 'category_name',
                  'seller_info','created_at', 'updated_at',
                  'is_active']
        read_only_fields = ['seller']
        # 指定seller字段为只读，确保卖家信息不会被客户端篡改

class MessageSerializer(serializers.ModelSerializer):
    """消息内容序列化器"""
    # 嵌套显示发送者的基本信息
    sender_info = UserMinSerializer(source='sender', read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'content', 'conversation',
                  'sender', 'sender_info', 'timestamp',
                  'is_read']
        read_only_fields = ['sender','timestamp']

class ConversationSerializer(serializers.ModelSerializer):
    participant1_info = UserMinSerializer(source='participant1', read_only=True)
    participant2_info = UserMinSerializer(source='participant2', read_only=True)
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ['id', 'participant1', 'participant2',
                  'participant1_info', 'participant2_info',
                  'last_message', 'created_at', 'updated_at']
        read_only_fields = ['created_at','updated_at']

    def get_last_message(self, obj):
        last_message = obj.messages.order_by('-timestamp').first()
        if last_message:
            return MessageSerializer(last_message).data
        return None