from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import userView
from . import productView


router = DefaultRouter()
router.register(r'tests', views.TestViewSet, basename='test')

urlpatterns = [
    path('', include(router.urls)),
    path('send-code/', userView.send_verification_code, name='send_code'),
    path('verify-code/', userView.verify_code, name='verify_code'),
    path('register/', userView.EmailRegisterView.as_view(), name='register'),  # 添加注册接口
    path('reset-password/', userView.ResetPasswordView.as_view(), name='reset_password'),  # 添加重置密码接口
    path('login/', userView.LoginView.as_view(), name='login'),
    path('uploadavatar/', userView.UploadAvatarView.as_view(), name='uploadavatar'),
    path('ModifyInfoMessage/', userView.ModifyPersonalInfoView.as_view(), name='ModifyInfoMessage'),
    path('personal_info/', userView.GetPersonalInfoView.as_view(), name='get_personal_info'),
    # 新增的注销账号路由
    path('delete_account/', userView.DeleteAccountView.as_view(), name='delete_account'),
    #product
    path('product/', productView.ProductFilterView.as_view(), name='product'),
]