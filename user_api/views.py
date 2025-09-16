from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Avg, Max, Min
from .models import Test
from .serializers import TestSerializer, TestCreateSerializer, TestUpdateSerializer


class TestViewSet(viewsets.ModelViewSet):
    """
    test表API接口 - 包含默认CRUD和自定义方法
    """
    # queryset = Test.objects.all().order_by('-created_at')
    queryset = Test.objects.all()


    def get_serializer_class(self):
        """根据动作选择不同的序列化器"""
        if self.action == 'create':
            return TestCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TestUpdateSerializer
        return TestSerializer

    # ========== DRF自动提供的默认CRUD方法 ==========
    # GET    /api/tests/        - 获取所有数据 (list)
    # POST   /api/tests/        - 创建新数据 (create)
    # GET    /api/tests/{xh}/   - 获取单个数据 (retrieve)
    # PUT    /api/tests/{xh}/   - 更新数据 (update)
    # PATCH  /api/tests/{xh}/   - 部分更新数据 (partial_update)
    # DELETE /api/tests/{xh}/   - 删除数据 (destroy)

    # ========== 自定义接口方法 ==========

    @action(detail=False, methods=['get'])
    def search(self, request):
        """
        搜索数据 - 按学号搜索
        GET /api/tests/search/?q=123
        """
        query = request.query_params.get('q', '')
        queryset = self.get_queryset()

        if query:
            queryset = queryset.filter(Q(xh__icontains=query))

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """
        数据统计信息
        GET /api/tests/statistics/
        """
        stats = Test.objects.aggregate(
            total_count=Count('xh'),
            avg_age=Avg('age'),
            max_age=Max('age'),
            min_age=Min('age'),
            age_range=Max('age') - Min('age')
        )

        return Response({
            'statistics': stats,
            'message': '数据统计获取成功'
        })

    @action(detail=True, methods=['post'])
    def update_password(self, request, pk=None):
        """
        更新密码
        POST /api/tests/{xh}/update_password/
        {
            "new_password": "newpass123"
        }
        """
        instance = self.get_object()
        new_password = request.data.get('new_password')

        if not new_password:
            return Response(
                {'error': '新密码不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        instance.mm = new_password
        instance.save()

        return Response({
            'message': '密码更新成功',
            'xh': instance.xh,
            'new_password': new_password
        })

    @action(detail=False, methods=['get'])
    def by_age_range(self, request):
        """
        按年龄范围筛选
        GET /api/tests/by_age_range/?min_age=10&max_age=30
        """
        min_age = request.query_params.get('min_age')
        max_age = request.query_params.get('max_age')

        queryset = self.get_queryset()

        if min_age:
            queryset = queryset.filter(age__gte=int(min_age))
        if max_age:
            queryset = queryset.filter(age__lte=int(max_age))

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })

    @action(detail=False, methods=['get'])
    def age_groups(self, request):
        """
        年龄分组统计
        GET /api/tests/age_groups/
        """
        # 定义年龄分组
        groups = {
            '青少年(0-17岁)': Test.objects.filter(age__range=(0, 17)).count(),
            '青年(18-35岁)': Test.objects.filter(age__range=(18, 35)).count(),
            '中年(36-60岁)': Test.objects.filter(age__range=(36, 60)).count(),
            '老年(61岁以上)': Test.objects.filter(age__gt=60).count()
        }

        return Response({
            'age_groups': groups,
            'total': sum(groups.values())
        })

    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """
        批量创建数据
        POST /api/tests/bulk_create/
        [
            {"xh": "1001", "mm": "pass1", "age": 20},
            {"xh": "1002", "mm": "pass2", "age": 22}
        ]
        """
        serializer = TestCreateSerializer(data=request.data, many=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': f'成功创建 {len(serializer.data)} 条数据',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['delete'])
    def bulk_delete(self, request):
        """
        批量删除数据
        DELETE /api/tests/bulk_delete/?xhs=1001,1002,1003
        """
        xhs = request.query_params.get('xhs', '')
        if not xhs:
            return Response(
                {'error': '请提供要删除的学号列表，用逗号分隔'},
                status=status.HTTP_400_BAD_REQUEST
            )

        xh_list = [xh.strip() for xh in xhs.split(',')]
        deleted_count, _ = Test.objects.filter(xh__in=xh_list).delete()

        return Response({
            'message': f'成功删除 {deleted_count} 条数据',
            'deleted_xhs': xh_list
        })

    # 重写retrieve方法，使用xh作为查找字段
    def get_object(self):
        if hasattr(self, 'object'):
            return self.object

        xh = self.kwargs.get('pk')
        try:
            self.object = Test.objects.get(xh=xh)
        except Test.DoesNotExist:
            from rest_framework.exceptions import NotFound
            raise NotFound('未找到对应的数据')

        return self.object