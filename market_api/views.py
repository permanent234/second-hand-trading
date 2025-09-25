# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Product  # 注意：这里建议用正式的 Product 模型（不是 TestProduct）
from .serializers import ProductSerializer  # 建议也单独建一个 serializers.py

class MyProductsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        #products = Product.objects.all()#商品是否对所有人开放
        products = request.user.products.all()  # 利用 related_name='products'
        serializer = ProductSerializer(products, many=True, context={'request': request})
        return Response(serializer.data)

class ProductListView(APIView):
    permission_classes = [IsAuthenticated]  # 登录才能访问

    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        serializer = ProductSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "商品发布成功！", "data": serializer.data},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {"message": "数据验证失败", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        return get_object_or_404(Product, pk=pk)

    def get(self, request, pk):
        product = self.get_object(pk)
        serializer = ProductSerializer(instance=product, context={'request': request})
        return Response(serializer.data)

    def put(self, request, pk):
        product = self.get_object(pk)
        serializer = ProductSerializer(instance=product, data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "商品已更新", "data": serializer.data})
        return Response({"message": "更新失败", "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        product = self.get_object(pk)
        serializer = ProductSerializer(
            instance=product,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "商品已更新", "data": serializer.data})
        return Response({"message": "更新失败", "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        product = self.get_object(pk)
        if product.user != request.user:
            return Response(
                {"message": "你没有权限删除此商品"},
                status=status.HTTP_403_FORBIDDEN
            )
        product.delete()
        return Response(
            {"message": "商品已删除"},
            status=status.HTTP_200_OK
        )