from django.db import models
from django.conf import settings


class Product(models.Model):
    #user作为外键，必须知道商品由谁发布
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # 推荐写法，兼容自定义用户模型
        on_delete=models.CASCADE,  # 用户删除，商品也删除
        related_name='products'  # 便于反向查询：user.products.all()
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