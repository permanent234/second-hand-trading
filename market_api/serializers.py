# serializers.py
from rest_framework import serializers
from .models import Product
from user_api.models import Category


class ProductSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    user = serializers.SerializerMethodField()
    name = serializers.CharField(max_length=100)
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    # image = serializers.CharField(allow_null=True, required=False)
    # 修改 image 字段为 ImageField 支持文件上传
    image = serializers.ImageField(
        required=False,
        allow_null=True,
        help_text="商品图片"
    )
    description = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    is_sold = serializers.BooleanField(default=False)
    created_at = serializers.DateTimeField(read_only=True)

    # 外键字段：接收 Cid（整数），写入用
    category = serializers.IntegerField(
        write_only=True,
        required=False,
        allow_null=True,
        help_text="分类的 Cid，可为空"
    )
    category_info = serializers.SerializerMethodField(read_only=True)

    def get_user(self, obj):
        user = obj.user
        return {
            "id": user.id,
            "username": user.username,
            "XH": getattr(user, 'XH', None),
            "QSH": getattr(user, 'QSH', None),
            "grade": getattr(user, 'grade', None),
            "avatar": user.avatar.url if user.avatar else None,
        }

    def get_category_info(self, obj):
        """返回分类信息"""
        if obj.category:
            return {
                "cid": obj.category.Cid,
                "cname": obj.category.Cname
            }
        return None

    def validate_category(self, value):
        """
        验证传入的 Cid 是否存在，并返回对应的 Category 实例
        """
        if value is None or value == '':
            return None
        try:
            return Category.objects.get(Cid=value)  # ✅ 返回 Category 实例
        except Category.DoesNotExist:
            raise serializers.ValidationError(f"不存在 Cid 为 {value} 的分类")

    def create(self, validated_data):
        # 从 validated_data 中提取 category（已经是 Category 实例）
        category = validated_data.pop('category', None)
        user = self.context['request'].user

        # 创建商品，传入 user 和 category 实例
        product = Product.objects.create(
            user=user,
            category=category,  # ✅ 这里传入的是 Category 实例
            **validated_data
        )
        return product  # ✅ 返回创建的商品

    def update(self, instance, validated_data):
        request = self.context['request']
        if instance.user != request.user:
            raise serializers.ValidationError("你没有权限修改此商品")

        # 处理 category 字段
        if 'category' in validated_data:
            instance.category = validated_data.pop('category')  # ✅ 赋值为 Category 实例

        # 更新其他字段
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance

    def to_representation(self, instance):
        """确保返回数据中包含 category_info"""
        data = super().to_representation(instance)
        data['category_info'] = self.get_category_info(instance)
        return data