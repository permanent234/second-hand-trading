from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Avg, Max, Min
from .models import Test
from .serializers import TestSerializer, TestCreateSerializer, TestUpdateSerializer
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from .utils import generate_verification_code, send_verification_email
from django.views.decorators.csrf import csrf_exempt
from rest_framework.views import APIView
from django.contrib.auth import get_user_model


from rest_framework.permissions import AllowAny
from django.utils.decorators import method_decorator
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token  # 确保正确导入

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
            'msg': '数据统计获取成功'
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
                status=status.HTTP_200_OK
            )

        instance.mm = new_password
        instance.save()

        return Response({
            'msg': '密码更新成功',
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
                'msg': f'成功创建 {len(serializer.data)} 条数据',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_200_OK)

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
                status=status.HTTP_200_OK
            )

        xh_list = [xh.strip() for xh in xhs.split(',')]
        deleted_count, _ = Test.objects.filter(xh__in=xh_list).delete()

        return Response({
            'msg': f'成功删除 {deleted_count} 条数据',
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

@csrf_exempt
@require_http_methods(["POST"])
def send_verification_code(request):
    print(request)
    email = request.POST.get('email')
    
    if not email:
        return JsonResponse({'status': 'error', 'msg': '邮箱地址不能为空','code':'00'})
    
    code = generate_verification_code()
    
    if send_verification_email(email, code):
        cache.set(f'email_code_{email}', code, 300)  # 5分钟过期
        return JsonResponse({'status': 'success', 'msg': '验证码已发送','code':'01'})
    else:
        return JsonResponse({'status': 'error', 'msg': '验证码发送失败','code':'00'})
@csrf_exempt
@require_http_methods(["POST"])
def verify_code(request):
    email = request.POST.get('email')
    code = request.POST.get('code')
    
    if not all([email, code]):
        return JsonResponse({'status': 'error', 'msg': '邮箱和验证码不能为空'})
    
    cached_code = cache.get(f'email_code_{email}')
    
    if not cached_code:
        return JsonResponse({'status': 'error', 'msg': '验证码已过期'})
    
    if code == cached_code:
        cache.delete(f'email_code_{email}')
        return JsonResponse({'status': 'success', 'msg': '验证成功'})
    else:
        return JsonResponse({'status': 'error', 'msg': '验证码错误'})


# 在 TestViewSet 类后添加以下类

User = get_user_model()  # 获取用户模型

class EmailRegisterView(APIView):
    """邮箱注册视图"""
    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        code = request.data.get('code')
        username = request.data.get('username')  # 添加用户名字段
        
        if not all([email, password, code, username]):
            return Response({
                'status': 'error',
                'msg': '邮箱、用户名、密码和验证码不能为空',
                'code':'00'
            }, status=status.HTTP_200_OK)
        
        # 验证验证码
        cached_code = cache.get(f'email_code_{email}')
        if not cached_code or cached_code != code:
            return Response({
                'status': 'error',
                'msg': '验证码错误或已过期',
                'code':'00'
            }, status=status.HTTP_200_OK)
        
        # 检查邮箱是否已注册
        if User.objects.filter(email=email).exists():
            return Response({
                'status': 'error',
                'msg': '该邮箱已注册',
                'code':'00'
            }, status=status.HTTP_200_OK)
        
        # 检查用户名是否已存在
        if User.objects.filter(username=username).exists():
            return Response({
                'status': 'error',
                'msg': '该用户名已被使用',
                'code':'00'
            }, status=status.HTTP_200_OK)
        
        # 创建新用户
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,  # create_user 会自动处理密码加密
                is_active=True,
                is_staff=False,
                is_superuser=False
            )
            cache.delete(f'email_code_{email}')  # 清除验证码
            return Response({
                'status': 'success',
                'msg': '注册成功',
                'code':'01'
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': 'error',
                'msg': f'注册失败: {str(e)}',
                'code':'00'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ResetPasswordView(APIView):
    """重置密码视图"""
    def post(self, request):
        email = request.data.get('email')
        new_password = request.data.get('new_password')
        code = request.data.get('code')
        
        if not all([email, new_password, code]):
            return Response({
                'status': 'error',
                'msg': '邮箱、新密码和验证码不能为空',
                'code':'00'
                
            }, status=status.HTTP_200_OK)
        
        # 验证验证码
        cached_code = cache.get(f'email_code_{email}')
        if not cached_code or cached_code != code:
            return Response({
                'status': 'error',
                'msg': '验证码错误或已过期',
                'code':'00'

            }, status=status.HTTP_200_OK)
        
        # 查找并更新用户密码
        try:
            user = User.objects.get(email=email)
            user.set_password(new_password)  # 使用 set_password 来正确加密密码
            user.save()
            cache.delete(f'email_code_{email}')  # 清除验证码
            return Response({
                'status': 'success',
                'msg': '密码重置成功',
                'code':'01'

            })
        except User.DoesNotExist:
            return Response({
                'status': 'error',
                'msg': '该邮箱未注册',
                'code':'00',

            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'error',
                'code': '00',
                'msg': f'密码重置失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class LoginView(APIView):
    permission_classes = [AllowAny]  # 允许任何用户访问

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        print(username, password)
        if not all([username, password]):
            return Response({
                'status': 'error',
                'msg': '用户名和密码不能为空',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 用户认证
        user = authenticate(username=username, password=password)

        if user is not None:
            # 认证成功，获取或创建token
            token, created = Token.objects.get_or_create(user=user)

            return Response({
                'status': 'success',
                'msg': '登录成功',
                'code': '01',
                'data': {
                    'token': token.key,
                    'user_id': user.id,
                    'username': user.username,
                    'email': user.email
                }
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'msg': '用户名或密码错误',
                'code': '00'
            }, status=status.HTTP_200_OK)