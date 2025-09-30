# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Product  # 注意：这里建议用正式的 Product 模型（不是 TestProduct）
from .serializers import ProductSerializer  # 建议也单独建一个 serializers.py
from rest_framework.parsers import MultiPartParser, FormParser


import io
from PIL import Image
from django.core.files.base import ContentFile

class MyProductsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        #products = Product.objects.all()#商品是否对所有人开放
        products = request.user.product.all()  # 利用 related_name='products'
        total_count = products.count()
        serializer = ProductSerializer(products, many=True, context={'request': request})
        return Response({
            "code": "01",
            "message": "获取商品列表成功",
            "data": {
                "total": total_count,
                "items": serializer.data
            }
        })

# class ProductListView(APIView):
#     permission_classes = [IsAuthenticated]  # 登录才能访问
#
#     def get(self, request):
#         products = Product.objects.all()
#         serializer = ProductSerializer(products, many=True, context={'request': request})
#         return Response(serializer.data)
#
#     def post(self, request):
#         serializer = ProductSerializer(data=request.data, context={'request': request})
#         if serializer.is_valid():
#             serializer.save()
#             return Response(
#                 {"message": "商品发布成功！", "data": serializer.data},
#                 status=status.HTTP_201_CREATED
#             )
#         return Response(
#             {"message": "数据验证失败", "errors": serializer.errors},
#             status=status.HTTP_400_BAD_REQUEST
#         )

class ProductListView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)  # 添加文件解析器

    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        # 获取上传的图片文件
        image_file = request.FILES.get('image')

        # 如果有图片，先处理图片
        if image_file:
            try:
                # 处理图片（类似头像处理方式）
                processed_image = self.process_product_image(image_file)
                # 创建新的数据字典，用处理后的图片替换原始图片
                data = request.data.copy()
                data['image'] = processed_image
            except Exception as e:
                return Response(
                    {"message": f"图片处理失败: {str(e)}", "code": "00"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            data = request.data

        # 使用处理后的数据进行序列化
        serializer = ProductSerializer(data=data, context={'request': request})
        if serializer.is_valid():
            product = serializer.save()
            return Response(
                {"message": "商品发布成功！", "data": serializer.data, "code": "01"},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {"message": "数据验证失败", "errors": serializer.errors, "code": "00"},
            status=status.HTTP_400_BAD_REQUEST
        )

    def process_product_image(self, image_file):
        """处理商品图片（类似头像处理方式）"""
        # 使用 Pillow 打开图像
        image = Image.open(image_file)

        # 验证图像格式
        if image.format not in ['JPEG', 'PNG', 'GIF', 'WEBP']:
            raise ValueError('只支持 JPEG, PNG, GIF, WEBP 格式的图片')

        # 调整图像大小（商品图片可以比头像大一些）
        max_size = (800, 800)  # 商品图片最大尺寸
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # 转换为 RGB
        if image.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
            image = background

        # 保存处理后的图像到内存
        img_io = io.BytesIO()
        image.save(img_io, format='JPEG', quality=85)
        img_io.seek(0)

        # 生成唯一文件名
        import uuid
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"product_{timestamp}_{uuid.uuid4().hex[:8]}.jpg"

        # 创建 ContentFile
        return ContentFile(img_io.read(), name=filename)


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)  # 添加文件解析器

    def get_object(self, pk):
        return get_object_or_404(Product, pk=pk)

    def get(self, request, pk):
        product = self.get_object(pk)
        serializer = ProductSerializer(instance=product, context={'request': request})
        return Response(serializer.data)

    def put(self, request, pk):
        product = self.get_object(pk)

        # 处理图片上传（如果存在）
        data = self.process_request_data(request)
        if isinstance(data, Response):
            return data  # 返回错误响应

        # PUT 需要完整更新，所以不需要 partial=True
        serializer = ProductSerializer(
            instance=product,
            data=data,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "商品已更新", "data": serializer.data, "code": "01"})
        return Response({"message": "更新失败", "errors": serializer.errors, "code": "00"},
                        status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        product = self.get_object(pk)

        # 处理图片上传（如果存在）
        data = self.process_request_data(request)
        if isinstance(data, Response):
            return data  # 返回错误响应

        # 处理 category 字段，确保是整数（如果存在）
        if 'category' in data and data['category']:
            try:
                data['category'] = int(data['category'])
            except (ValueError, TypeError):
                return Response(
                    {"message": "分类ID必须是有效的整数", "code": "00"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = ProductSerializer(
            instance=product,
            data=data,
            partial=True,  # PATCH 需要部分更新
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "商品已更新", "data": serializer.data, "code": "01"})
        return Response({"message": "更新失败", "errors": serializer.errors, "code": "00"},
                        status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        product = self.get_object(pk)
        if product.user != request.user:
            return Response(
                {"message": "你没有权限删除此商品", "code": "00"},
                status=status.HTTP_403_FORBIDDEN
            )
        product.delete()
        return Response(
            {"message": "商品已删除", "code": "01"},
            status=status.HTTP_200_OK
        )

    def process_request_data(self, request):
        """处理请求数据，包括图片上传"""
        # 获取上传的图片文件
        image_file = request.FILES.get('image')

        # 如果有图片，先处理图片
        if image_file:
            try:
                # 处理图片
                processed_image = self.process_product_image(image_file)
                # 创建新的数据字典，用处理后的图片替换原始图片
                data = request.data.copy()
                data['image'] = processed_image
                return data
            except Exception as e:
                return Response(
                    {"message": f"图片处理失败: {str(e)}", "code": "00"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # 如果没有图片，直接返回原始数据
            return request.data.copy() if hasattr(request.data, 'copy') else request.data

    def process_product_image(self, image_file):
        """处理商品图片（与ProductListView中相同）"""
        # 使用 Pillow 打开图像
        image = Image.open(image_file)

        # 验证图像格式
        if image.format not in ['JPEG', 'PNG', 'GIF', 'WEBP']:
            raise ValueError('只支持 JPEG, PNG, GIF, WEBP 格式的图片')

        # 调整图像大小
        max_size = (800, 800)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # 转换为 RGB
        if image.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
            image = background

        # 保存处理后的图像到内存
        img_io = io.BytesIO()
        image.save(img_io, format='JPEG', quality=85)
        img_io.seek(0)

        # 生成唯一文件名
        import uuid
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"product_{timestamp}_{uuid.uuid4().hex[:8]}.jpg"

        # 创建 ContentFile
        return ContentFile(img_io.read(), name=filename)