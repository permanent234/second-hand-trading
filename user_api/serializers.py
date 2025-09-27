from rest_framework import serializers
from .models import Test
from market_api.models import Product

class TestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

class TestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = ('xh', 'mm', 'age')

class TestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = ('mm', 'age')


# # '''product'''
class ProductSerializer(serializers.ModelSerializer):
    cid_id = serializers.IntegerField(read_only=True, source='cid.cid')  # 显示 Category 的 cid 字段
    cid_name = serializers.CharField(read_only=True, source='cid.Cname')  # 显示 Category 的 Cname 字段

    class Meta:
        model = Product
        fields = ('id', 'Pname', 'cid_id', 'cid_name', 'description', 'price', 'stock', 'is_active', 'image')
        # read_only_fields = ('created_at', 'updated_at')  # 时间字段仅可读

# class ProductFilterSerializer(serializers.Serializer):
#     # 搜索关键词（可选，用于模糊搜索商品名/描述）
#     q = serializers.CharField(required=False, allow_blank=True)
#     # 分类ID（可选，按分类筛选）
#     category = serializers.IntegerField(required=False, min_value=1)
#     # 最低价格（可选）
#     min_price = serializers.DecimalField(
#         required=False, max_digits=10, decimal_places=2, min_value=0
#     )
#     # 最高价格（可选）
#     max_price = serializers.DecimalField(
#         required=False, max_digits=10, decimal_places=2, min_value=0
#     )