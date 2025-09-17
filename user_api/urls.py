from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'tests', views.TestViewSet, basename='test')

urlpatterns = [
    path('', include(router.urls)),
    path('send-code/', views.send_verification_code, name='send_code'),
    path('verify-code/', views.verify_code, name='verify_code'),
    path('register/', views.EmailRegisterView.as_view(), name='register'),  # 添加注册接口
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset_password'),  # 添加重置密码接口
    path('login/', views.LoginView.as_view(), name='login')
]