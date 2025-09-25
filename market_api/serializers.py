from rest_framework import serializers
from .models import Product

class ProductSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)  # 主键，只读
    user = serializers.SerializerMethodField()  # 返回用户信息，如学号、宿舍
    name = serializers.CharField(max_length=100)
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    image = serializers.CharField(allow_null=True, required=False)  # 后续可改为 ImageField
    description = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    is_sold = serializers.BooleanField(default=False)
    created_at = serializers.DateTimeField(read_only=True)

    def get_user(self, obj):
        user = obj.user
        return {
            "id": user.id,
            "username": user.username,
            "XH": user.XH,
            "QSH": user.QSH,
            "grade": user.grade,
            "avatar": user.avatar.url if user.avatar else None,
        }

    def create(self, validated_data):
        return Product.objects.create(
            user=self.context['request'].user,
            **validated_data
        )

    def update(self, instance, validated_data):
        request = self.context['request']
        if instance.user != request.user:
            raise serializers.ValidationError("你没有权限修改此商品")

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

