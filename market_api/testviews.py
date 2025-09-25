from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import HttpResponse
from .models import TestProduct
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
#针对模型构建序列化器
class TestProductSerializers(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    #image = serializers.ImageField(allow_null=True, required=False)
    image = serializers.CharField(allow_null=True, required=False)#测试用字符型的

    description = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    is_sold = serializers.BooleanField(default=False)
    created_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        return TestProduct.objects.create(**validated_data)
    def update(self, instance, validated_data):
        # instance 是数据库中原来的数据对象
        instance.name = validated_data.get('name', instance.name)
        instance.price = validated_data.get('price', instance.price)
        instance.image = validated_data.get('image', instance.image)
        instance.description = validated_data.get('description', instance.description)
        instance.is_sold = validated_data.get('is_sold', instance.is_sold)
        # created_at 是 read_only，不更新
        instance.save()
        return instance
class TestProductView(APIView):
    #permission_classes = [IsAuthenticated]#只有登录才能发布商品
    def get(self,request):
        product_list=TestProduct.objects.all()
        #构建序列化对象
        serializer=TestProductSerializers(instance=product_list,many=True)
        return Response(serializer.data)

    # POST:
    def post(self, request):
        # 接收前端传来的数据
        serializer = TestProductSerializers(data=request.data)

        # 验证数据是否合法
        if serializer.is_valid():
            # 保存到数据库
            serializer.save()
            return Response(
            {

                 "message": "商品发布成功！",
                  "data": serializer.data
                  },
                status=status.HTTP_201_CREATED
                )
        else:
            # 返回验证错误信息
            return Response(

            {
                    "message": "数据验证失败",
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class UpdateProductView(APIView):
    # permission_classes = [IsAuthenticated]  # 可选：登录才能修改

    def get_object(self, pk):
        try:
            return TestProduct.objects.get(pk=pk)
        except TestProduct.DoesNotExist:
            return None

    # 获取商品详情（可选）
    def get(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response(
                {"message": "商品不存在"},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = TestProductSerializers(instance=product)
        return Response(serializer.data)

    # 完全更新（PUT）
    def put(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response(
                {"message": "商品不存在"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TestProductSerializers(instance=product, data=request.data)
        if serializer.is_valid():
            serializer.save()  # 内部调用 update()
            return Response({
                "message": "商品已更新",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "message": "数据验证失败",
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

    # 部分更新（PATCH）
    def patch(self, request, pk):
        product = self.get_object(pk)
        if not product:
            return Response(
                {"message": "商品不存在"},
                status=status.HTTP_404_NOT_FOUND
            )

        # partial=True 表示允许部分更新
        serializer = TestProductSerializers(instance=product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "商品已更新",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "message": "数据验证失败",
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
