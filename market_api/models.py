from django.db import models
from django.conf import settings
from user_api.models import Category

class Product(models.Model):
    #user作为外键，必须知道商品由谁发布
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # 推荐写法，兼容自定义用户模型
        on_delete=models.CASCADE,  # 用户删除，商品也删除
        related_name='product'  # 便于反向查询：user.products.all()
    )
    # 外键：商品分类（关联 Category 的 Cid 字段）
    category = models.ForeignKey(
        Category,  # 关联模型
        on_delete=models.SET_NULL,  # 可选：分类删除后，商品保留但 category 设为 NULL
        null=True,  # 允许为空
        blank=True,  # 表单中可为空
        related_name='products'  # 反向查询：category.products.all()
    )

    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='products/',null=True,blank=True)
    description = models.TextField(blank=True, null=True)
    is_sold = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

#不包含外键
class TestProduct(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='test_products/')  # 单独目录，不混乱
    description = models.TextField(blank=True, null=True)
    is_sold = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name