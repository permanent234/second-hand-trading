from rest_framework import viewsets, status
from rest_framework.response import Response


from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
from .utils import generate_verification_code, send_verification_email,replace_url_regex
from django.views.decorators.csrf import csrf_exempt
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from rest_framework.permissions import AllowAny
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token  # 确保正确导入
from rest_framework.permissions import IsAuthenticated


from rest_framework.parsers import MultiPartParser, FormParser
from PIL import Image
from django.core.files.base import ContentFile
import io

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
        XH = request.data.get('XH')

        phoneNumber = request.data.get('phoneNumber')
        grade = request.data.get('grade')
        ZY = request.data.get('ZY')
        QSH = request.data.get('QSH')
        
        # if not all([email, password, code, username, xh, phoneNumber, grade, ZY, QSH]):
        #     return Response({
        #         'msg': '参数不全',
        #         'code': '00'
        #     }, status=status.HTTP_200_OK)
        if not all([email, password, code, username, XH]):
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
            # user = User.objects.create_user(
            #     username=username,
            #     email=email,
            #     password=password,  # create_user 会自动处理密码加密
            #     is_active=True,
            #     is_staff=False,
            #     is_superuser=False,
            #     XH=xh
            # )
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,  # create_user 会自动处理密码加密
                is_active=True,
                is_staff=False,
                is_superuser=False,
                XH=XH,
                phoneNumber=phoneNumber,
                grade=grade,
                ZY=ZY,
                QSH=QSH
            )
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
                    'user':{
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'phoneNumber': user.phoneNumber if hasattr(user, 'phoneNumber') else '',
                        'grade': user.grade if hasattr(user, 'grade') else '',
                        'ZY': user.ZY if hasattr(user, 'ZY') else '',
                        'QSH': user.QSH if hasattr(user, 'QSH') else '',
                        'XH': user.XH if hasattr(user, 'XH') else '',
                        'avatar': replace_url_regex(user.avatar.url) if user.avatar else None,
                        # 'creat_at': user.XH if hasattr(user, 'XH') else ''
                        #
                    }
                }
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'msg': '用户名或密码错误',
                'code': '00'
            }, status=status.HTTP_200_OK)
        

class ModifyPersonalInfoView(APIView):
    """修改个人信息视图"""
    # permission_classes = [IsAuthenticated]
    permission_classes = [AllowAny]  # 临时允许所有访问

    # @csrf_exempt
    def post(self, request):
        user = request.user
        
        # 获取请求参数（这些参数都是可选的）
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        phoneNumber = request.data.get('phone')
        grade = request.data.get('grade')
        ZY = request.data.get('ZY')
        QSH = request.data.get('QSH')
        XH = request.data.get('XH')

        # 验证用户名是否已被其他用户使用
        if username and username != '' and User.objects.exclude(id=user.id).filter(username=username).exists():
            return Response({
                'msg': '该用户名已被使用',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 验证邮箱是否已被其他用户使用
        if email and email != '' and User.objects.exclude(id=user.id).filter(email=email).exists():
            return Response({
                'msg': '该邮箱已被使用',
                'code': '00'
            }, status=status.HTTP_200_OK)

        # 只更新提供了的字段
        try:
            if username is not None and username != '':
                user.username = username
            if email is not None and email != '':
                user.email = email
            if password is not None and password != '':
                user.set_password(password)  # 正确处理密码加密
            if phoneNumber is not None  and phoneNumber != '':
                user.phoneNumber = phoneNumber
            if grade is not None  and grade != '':
                user.grade = grade
            if ZY is not None  and ZY != '':
                user.ZY = ZY
            if QSH is not None  and QSH != '':
                user.QSH = QSH
            if XH is not None  and XH != '':
                user.XH = XH

            user.save()

            return Response({
                'msg': '个人信息更新成功',
                'code': '01'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'msg': f'更新失败: {str(e)}',
                'code': '00'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UploadAvatarView(APIView):
    """上传头像视图"""
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        user = request.user
        avatar = request.FILES.get('avatar')

        if not avatar:
            return Response({
                'msg': '请选择要上传的头像文件',
                'code': '00'
            }, status=status.HTTP_200_OK)

        try:
            # 使用 Pillow 打开图像
            image = Image.open(avatar)

            # 验证图像格式
            if image.format not in ['JPEG', 'PNG', 'GIF', 'WEBP']:
                return Response({
                    'msg': '只支持 JPEG, PNG, GIF, WEBP 格式的图片',
                    'code': '00'
                }, status=status.HTTP_200_OK)

            # 调整图像大小
            max_size = (300, 300)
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

            # 使用固定文件名
            filename = f"avatar_{user.id}.jpg"

            # 先删除旧的头像文件（如果存在）
            if user.avatar:
                # 获取存储后端
                storage = user.avatar.storage
                # 获取文件名
                old_filename = user.avatar.name
                # 删除旧文件
                if storage.exists(old_filename):
                    storage.delete(old_filename)

            # 保存到用户模型
            user.avatar.save(
                filename,
                ContentFile(img_io.read()),
                save=True
            )

            # 获取头像 URL
            avatar_url = user.avatar.url

            return Response({
                'msg': '头像上传成功',
                'code': '01',
                'data': {
                    'avatar_url': replace_url_regex(avatar_url)
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'msg': f'头像上传失败: {str(e)}',
                'code': '00'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
# class UploadAvatarView(APIView):
#     """上传头像视图"""
#     permission_classes = [IsAuthenticated]
#     parser_classes = (MultiPartParser, FormParser)
#
#     def post(self, request):
#         user = request.user
#         avatar = request.FILES.get('avatar')
#
#         if not avatar:
#             return Response({
#                 'msg': '请选择要上传的头像文件',
#                 'code': '00'
#             }, status=status.HTTP_200_OK)
#
#         try:
#             # 使用 Pillow 打开图像
#             image = Image.open(avatar)
#
#             # 验证图像格式
#             if image.format not in ['JPEG', 'PNG', 'GIF', 'WEBP']:
#                 return Response({
#                     'msg': '只支持 JPEG, PNG, GIF, WEBP 格式的图片',
#                     'code': '00'
#                 }, status=status.HTTP_200_OK)
#
#             # 调整图像大小
#             max_size = (300, 300)
#             image.thumbnail(max_size, Image.Resampling.LANCZOS)
#
#             # 转换为 RGB
#             if image.mode in ('RGBA', 'LA', 'P'):
#                 background = Image.new('RGB', image.size, (255, 255, 255))
#                 if image.mode == 'P':
#                     image = image.convert('RGBA')
#                 background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
#                 image = background
#
#             # 保存处理后的图像到内存
#             img_io = io.BytesIO()
#             image.save(img_io, format='JPEG', quality=85)
#             img_io.seek(0)
#
#             # 生成唯一文件名（添加时间戳避免重复）
#             import uuid
#             from datetime import datetime
#             timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#             filename = f"{user.id}_{timestamp}_{uuid.uuid4().hex[:8]}.jpg"
#
#             # 保存到用户模型
#             user.avatar.save(
#                 filename,
#                 ContentFile(img_io.read()),
#                 save=True
#             )
#
#             # 获取头像 URL
#             avatar_url = user.avatar.url
#
#             return Response({
#                 'msg': '头像上传成功',
#                 'code': '01',
#                 'data': {
#                     'avatar_url': avatar_url
#                 }
#             }, status=status.HTTP_200_OK)
#
#         except Exception as e:
#             return Response({
#                 'msg': f'头像上传失败: {str(e)}',
#                 'code': '00'
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetPersonalInfoView(APIView):
    """获取个人信息视图"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            'msg': '获取成功',
            'code': '01',
            'data': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'phoneNumber': user.phoneNumber if hasattr(user, 'phoneNumber') else '',
                'grade': user.grade if hasattr(user, 'grade') else '',
                'ZY': user.ZY if hasattr(user, 'ZY') else '',
                'QSH': user.QSH if hasattr(user, 'QSH') else '',
                'XH': user.XH if hasattr(user, 'XH') else '',
                'avatar': replace_url_regex(user.avatar.url) if user.avatar else None,
                # 'date_joined': user.date_joined,
                # 'last_login': user.last_login
            }
        }, status=status.HTTP_200_OK)

class DeleteAccountView(APIView):
        """注销账号视图"""
        permission_classes = [IsAuthenticated]

        def post(self, request):
            user = request.user
            password = request.data.get('password')

            # 验证密码
            if not password:
                return Response({
                    'msg': '请输入密码确认注销',
                    'code': '00'
                }, status=status.HTTP_200_OK)

            # 验证密码是否正确
            if not user.check_password(password):
                return Response({
                    'msg': '密码错误，请重新输入',
                    'code': '00'
                }, status=status.HTTP_200_OK)

            try:
                # 删除用户的认证token（如果存在）
                Token.objects.filter(user=user).delete()

                # 删除用户头像文件（如果存在）
                if user.avatar:
                    storage = user.avatar.storage
                    if storage.exists(user.avatar.name):
                        storage.delete(user.avatar.name)

                # # 记录用户名和邮箱用于日志（可选）
                # username = user.username
                # email = user.email

                # 删除用户账号
                user.delete()

                return Response({
                    'msg': '账号注销成功',
                    'code': '01'
                }, status=status.HTTP_200_OK)

            except Exception as e:
                return Response({
                    'msg': f'账号注销失败: {str(e)}',
                    'code': '00'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)