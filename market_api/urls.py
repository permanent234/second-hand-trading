# market_app/urls.py
from django.urls import path
from . import views,testviews

urlpatterns = [
    # 商品相关
    # 🔧 测试用接口（开发阶段保留）
    path('test/products/', testviews.TestProductView.as_view()),
    path('test/products/<int:pk>/', testviews.UpdateProductView.as_view()),
    # 正式商品接口
    path('products/', views.ProductListView.as_view(), name='product-list'),  # GET 列表 / POST 创建
    path('products/<int:pk>/', views.ProductDetailView.as_view(), name='product-detail'),  # GET/PUT/PATCH/DELETE 单个商品
    # 我的商品（可选）
    path('my-products/', views.MyProductsView.as_view(), name='my-products'),
]