from rest_framework import viewsets, status
from rest_framework.response import Response


from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from .utils import generate_verification_code, send_verification_email
from django.views.decorators.csrf import csrf_exempt
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from rest_framework.permissions import AllowAny
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token  # 确保正确导入

User = get_user_model()  # 获取用户模型
@csrf_exempt
@require_http_methods(["POST"])
def send_verification_code(request):
    print(request)
    email = request.POST.get('email')

    if not email:
        return JsonResponse({ 'msg': '邮箱地址不能为空', 'code': '00'})

    code = generate_verification_code()

    if send_verification_email(email, code):
        cache.set(f'email_code_{email}', code, 300)  # 5分钟过期
        return JsonResponse({
            # 'status': 'success',
            'msg': '验证码已发送',
            'code': '01'
        })
    else:
        return JsonResponse({
            # 'status': 'error',
            'msg': '验证码发送失败',
            'code': '00'
        })


@csrf_exempt
@require_http_methods(["POST"])
def verify_code(request):
    email = request.POST.get('email')
    code = request.POST.get('code')

    if not all([email, code]):
        return JsonResponse({
            # 'status': 'error',
            'msg': '邮箱和验证码不能为空',
            'code': '00'
        })

    cached_code = cache.get(f'email_code_{email}')

    if not cached_code:
        return JsonResponse({
            # 'status': 'error',
            'msg': '验证码已过期',
            'code':'00'
        })

    if code == cached_code:
        cache.delete(f'email_code_{email}')
        return JsonResponse({
            # 'status': 'success',
            'msg': '验证成功',
            'code':'01'
        })
    else:
        return JsonResponse({
            # 'status': 'error',
            'msg': '验证码错误',
            'code':'00'
        })





class EmailRegisterView(APIView):
    """邮箱注册视图"""

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        code = request.data.get('code')
        username = request.data.get('username')  # 添加用户名字段
        xh = request.data.get('xh')

        # phoneNumber = request.data.get('phoneNumber')
        # grade = request.data.get('grade')
        # ZY = request.data.get('ZY')
        # QSH = request.data.get('QSH')
        
        # if not all([email, password, code, username, xh, phoneNumber, grade, ZY, QSH]):
        #     return Response({
        #         'msg': '参数不全',
        #         'code': '00'
        #     }, status=status.HTTP_200_OK)
        if not all([email, password, code, username, xh]):
            return Response({
                # 'status': 'error',
                'msg': '邮箱、用户名、密码和验证码不能为空',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 验证验证码
        cached_code = cache.get(f'email_code_{email}')
        if not cached_code or cached_code != code:
            return Response({
                'msg': '验证码错误或已过期',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 检查邮箱是否已注册
        if User.objects.filter(email=email).exists():
            return Response({
                'msg': '该邮箱已注册',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 检查用户名是否已存在
        if User.objects.filter(username=username).exists():
            return Response({
                'msg': '该用户名已被使用',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 创建新用户
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,  # create_user 会自动处理密码加密
                is_active=True,
                is_staff=False,
                is_superuser=False,
                XH=xh
            )
            # user = User.objects.create_user(
            #     username=username,
            #     email=email,
            #     password=password,  # create_user 会自动处理密码加密
            #     is_active=True,
            #     is_staff=False,
            #     is_superuser=False,
            #     XH=xh,
            #     phoneNumber=phoneNumber,
            #     grade=grade,
            #     ZY=ZY,
            #     QSH=QSH
            # )
            cache.delete(f'email_code_{email}')  # 清除验证码
            return Response({
                'msg': '注册成功',
                'code': '01'
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'msg': f'注册失败: {str(e)}',
                'code': '00'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ResetPasswordView(APIView):
    """重置密码视图"""

    def post(self, request):
        email = request.data.get('email')
        new_password = request.data.get('new_password')
        code = request.data.get('code')

        if not all([email, new_password, code]):
            return Response({
                'msg': '邮箱、新密码和验证码不能为空',
                'code': '00'

            }, status=status.HTTP_200_OK)

        # 验证验证码
        cached_code = cache.get(f'email_code_{email}')
        if not cached_code or cached_code != code:
            return Response({
                'msg': '验证码错误或已过期',
                'code': '00'

            }, status=status.HTTP_200_OK)

        # 查找并更新用户密码
        try:
            user = User.objects.get(email=email)
            user.set_password(new_password)  # 使用 set_password 来正确加密密码
            user.save()
            cache.delete(f'email_code_{email}')  # 清除验证码
            return Response({
                'msg': '密码重置成功',
                'code': '01'

            })
        except User.DoesNotExist:
            return Response({
                'msg': '该邮箱未注册',
                'code': '00',

            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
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
                'msg': '用户名和密码不能为空',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 用户认证
        user = authenticate(username=username, password=password)

        if user is not None:
            # 认证成功，获取或创建token
            token, created = Token.objects.get_or_create(user=user)

            return Response({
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
                'msg': '用户名或密码错误',
                'code': '00'
            }, status=status.HTTP_200_OK)