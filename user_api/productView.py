# Django 相关导入
from django.db.models import Q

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

class ProductPagination(PageNumberPagination):
    page_size = 10  # 每页默认显示条目数
    page_size_query_param = 'page_size'  # 允许客户端通过查询参数指定每页大小
    max_page_size = 100  # 每页最大条目数限制


class ProductFilterView(APIView):
    """商品筛选视图：处理搜索、分类、价格筛选和排序，返回JSON格式结果"""
    #queryset = Product.objects.filter(is_active=True)  # 只查询上架商品
    pagination_class = ProductPagination  # 使用自定义分页类

    def get(self, request):
        """处理GET请求，返回筛选后的商品JSON数据"""
        try:
            # # 1. 验证筛选参数（使用ProductFilterSerializer）
            # filter_serializer = ProductFilterSerializer(data=request.query_params)

            # print("filter_serializer",filter_serializer)
            # print("filter_serializer.data",filter_serializer.initial_data)
            # if not filter_serializer.is_valid():
            #     # 若参数无效，返回错误信息（统一格式）
            #     return Response(
            #         {
            #             'status': 'error',
            #             'code': '00',  # 400表示参数错误
            #             'msg': '参数验证失败',
            #             'errors': filter_serializer.errors  # 具体错误详情
            #         },
            #         status=status.HTTP_400_BAD_REQUEST
            #     )
            # filters = filter_serializer.validated_data  # 验证后的筛选参数

               # 初始化查询集（包含所有商品，不再限制上架状态）
            queryset = Product.objects.all()

            #3. 关键词搜索（q参数：匹配商品名或描述）
            query_params = request.query_params
            search_keyword = query_params.get("q")
            if search_keyword:
                queryset = queryset.filter(
                    Q(name__icontains=search_keyword) | 
                    Q(description__icontains=search_keyword)  
                )

            # 4. 分类筛选（category参数：按分类cid过滤）
            category_id = query_params.get("category")
            if category_id:
                queryset = queryset.filter(category__id=category_id)
            
            # # 5. 价格筛选（min_price/max_price参数）
            # min_price = query_params.get("min_price")
            # if min_price:
            #     queryset = queryset.filter(price__gte=min_price)  # 大于等于最低价格
            # max_price = query_params.get("max_price")
            # if max_price:
            #     queryset = queryset.filter(price__lte=max_price)  # 小于等于最高价格

            # 6. 应用分页
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)
            serializer = ProductSerializer(paginated_queryset, many=True)
        

            return Response(
                {
                    'status': 'success',
                    'code': '01',  # 200表示成功
                    'msg': '筛选成功',
                    'data': {
                        'count': paginator.page.paginator.count,
                        'next': paginator.get_next_link(),
                        'previous': paginator.get_previous_link(),
                        'results': serializer.data
                    }
                }
                , status=status.HTTP_200_OK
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