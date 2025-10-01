from django.db import models
from django.conf import settings
from user_api.models import User
from django.utils import timezone
from storages.backends.s3boto3 import S3Boto3Storage


class R2Storage(S3Boto3Storage):
    location = 'secondHand/message'  # 在 R2 中创建 avatars 文件夹
    file_overwrite = False

class Conversation(models.Model):
    """聊天界面,用于卖家和买家间的交流"""
    participant1 = models.ForeignKey(
        User,
        related_name='conversation1',
        on_delete=models.CASCADE
    )
    participant2 = models.ForeignKey(
        User,
        related_name='conversation2',
        on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
         # 确保一个买家和卖家就一个商品只能有一个聊天房间
        db_table = 'conversation'
        verbose_name = '聊天界面'
        verbose_name_plural = '聊天界面'


    def __str__(self):
        return f" {self.participant1.username} 与 {self.participant2.username} 的对话"


class Message(models.Model):
    MESSAGE_TYPE_CHOICES = (
        ('text', '文本'),
        ('image', '图片'),
    )

    # 聊天消息
    # 关联的聊天房间，一个房间可以有多个消息
    conversation = models.ForeignKey(
        Conversation,
        related_name='messages',
        on_delete=models.CASCADE
    )
    sender = models.ForeignKey(
        User,
        related_name='sent_messages',
        on_delete=models.CASCADE
    )
    content = models.TextField(blank=True, null=True)  # 文本内容，允许为空
    image = models.ImageField(
        upload_to='',  # 因为 R2Storage 已经指定了 location，这里可以留空
        storage=R2Storage(),  # 使用自定义的 R2 存储
        blank=True,
        null=True,
        verbose_name='图片消息'
    )
    message_type = models.CharField(
        max_length=10,
        choices=MESSAGE_TYPE_CHOICES,
        default='text',
        verbose_name='消息类型'
    )
    # 消息发送时间，自动设置为记录创建时的时间
    created_at = models.DateTimeField(default=timezone.now)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    is_withdraw = models.BooleanField(default=False)

    class Meta:
        db_table = 'message'
        ordering = ['timestamp']
        verbose_name = '消息'
        verbose_name_plural = '消息'

    def __str__(self):
        if self.message_type == 'text':
            return f"{self.sender.username}: {self.content[:20]}"
        else:
            return f"{self.sender.username}: [图片消息]"

class Category(models.Model):
    # "商品分类"
    name=models.CharField(max_length=100)
    description=models.TextField(blank=True, null=True)

    class Meta:
        db_table='category'
        verbose_name = '商品分类'
        verbose_name_plural = '商品分类'

    def __str__(self):
        return self.name

class Product(models.Model):
    """商品模型"""
    title=models.CharField(max_length=200)
    description=models.TextField(blank=True, null=True)
    price=models.DecimalField(max_digits=10, decimal_places=2)
    image=models.ImageField(upload_to='products/')
    category=models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null= True,
        related_name='products'
    )
    seller=models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='products'
    )
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    is_active=models.BooleanField(default=True)

    class Meta:
        db_table='product'
        verbose_name="商品"
        verbose_name_plural="商品"
        ordering=('-created_at',)

    def __str__(self):
        return self.title
