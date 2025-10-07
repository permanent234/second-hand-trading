# Django 相关导入
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger


# DRF 相关导入
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

# 添加分页相关的导入
from rest_framework.pagination import PageNumberPagination

# 本地导入
from market_api.models import Product
from market_api.serializers import ProductSerializer
import logging

# 初始化日志记录器
logger = logging.getLogger(__name__)

class ProductFilterView(APIView):
    def get(self, request):
        """处理GET请求，返回筛选后的商品JSON数据"""
        try:
              # 获取页码参数
            current_page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 2))  # 默认每页2条

               # 初始化查询集（包含所有商品，不再限制上架状态）
            # queryset = Product.objects.all()
            queryset = Product.objects.filter(is_sold=0)  # 只显示未售罄的商品

            #3. 关键词搜索（q参数：匹配商品名或描述）
            query_params = request.query_params
            search_keyword = query_params.get("q")
            if search_keyword:
                queryset = queryset.filter(
                    Q(name__icontains=search_keyword) | 
                    Q(description__icontains=search_keyword)  
                )

            # 4. 分类筛选（category参数：支持多个分类Cid过滤）
            category_ids = query_params.get("category")
            if category_ids:
                # 将逗号分隔的字符串转换为ID列表
                category_id_list = category_ids.split(',')
                # 转换为整数并过滤空值
                category_id_list = [int(cid.strip()) for cid in category_id_list if cid.strip().isdigit()]
                if category_id_list:
                    queryset = queryset.filter(category__Cid__in=category_id_list)
            

            # 6. 应用分页
            # 使用 Django 内置分页器
            paginator = Paginator(queryset, page_size)
            
            try:
                # 获取当前页数据
                page_obj = paginator.page(current_page)
            except PageNotAnInteger:
                # 如果页码不是整数，返回第一页
                page_obj = paginator.page(1)
                current_page = 1
            except EmptyPage:
                # 如果页码超出范围，返回最后一页
                page_obj = paginator.page(paginator.num_pages)
                current_page = paginator.num_pages

            # 序列化当前页数据
            serializer = ProductSerializer(page_obj.object_list, many=True)
            
            # 构造页码范围（用于前端显示页码导航）
            if paginator.num_pages > 11:
                if current_page - 5 < 1:
                    page_range = range(1, 12)
                elif current_page + 5 > paginator.num_pages:
                    page_range = range(paginator.num_pages - 10, paginator.num_pages + 1)
                else:
                    page_range = range(current_page - 5, current_page + 5)
            else:
                page_range = paginator.page_range

    
            return Response(
                {
                    'status': 'success',
                    'code': '01',  # 200表示成功
                    'msg': '筛选成功',
                    'data': {
                        'count': paginator.count,#总条数
                        'num_pages': paginator.num_pages,#总页数
                        'current_page': current_page,#当前页
                        'page_size': page_size,#每页条数
                        'page_range': list(page_range),#页码范围
                        'next': page_obj.has_next(),#下一页
                        'previous': page_obj.has_previous(),#上一页
                        'next_page_number': page_obj.next_page_number() if page_obj.has_next() else None,#下一页页码
                        'previous_page_number': page_obj.previous_page_number() if page_obj.has_previous() else None,#上一页页码
                        'results': serializer.data
                        }
                }, status=status.HTTP_200_OK
            )
            
        
        except Exception as e:
            # 记录异常日志
            logger.error(f"筛选过程中发生错误: {str(e)}", exc_info=True)
            # 捕获所有未预料到的异常（如数据库错误）
            return Response(
                {
                    'status': 'error',
                    'code': '00',  # 500表示服务器内部错误
                    'msg': f'筛选失败: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )