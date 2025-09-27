from django.contrib.auth.models import AbstractUser
from django.db import models
from storages.backends.s3boto3 import S3Boto3Storage

class R2Storage(S3Boto3Storage):
    location = 'secondHand/avatars'  # 在 R2 中创建 avatars 文件夹
    file_overwrite = False

    # # 明确设置 SSL 相关配置
    # use_ssl = True
    # verify = False

    # def __init__(self, *args, **kwargs):
    #     super().__init__(*args, **kwargs)
    #     # 确保 SSL 验证被禁用
    #     self.verify = False
    #
    # def get_session_params(self):
    #     params = super().get_session_params()
    #     params['verify'] = False
    #     return params


    # bucket_name = 'oss'  # 添加bucket名称
    # endpoint_url = 'https://esffffa65559215e08b2d2c91c645df7.r2.cloudflarestorage.com'  # 必填：R2特定的endpoint
    # default_acl = 'public-read'


class User(AbstractUser):
    """
    用户模型
    继承自 AbstractUser，保留了用户名、密码、邮箱等基本字段
    """
    # 扩展字段
    first_name = None
    last_name = None

    phoneNumber = models.CharField(max_length=11, blank=True, null=True, verbose_name='手机号')
    avatar = models.ImageField(
        upload_to='',  # 因为 R2Storage 已经指定了 location，这里可以留空
        storage=R2Storage(),  # 使用自定义的 R2 存储
        blank=True,
        null=True,
        verbose_name='头像'
    )
    QSH = models.CharField(max_length=20, blank=True, null=True, verbose_name='宿舍号')
    grade = models.CharField(max_length=20, blank=True, null=True, verbose_name='年级')
    ZY = models.CharField(max_length=20, blank=True, null=True, verbose_name='专业')
    XH = models.CharField(max_length=20, blank=True, null=True, verbose_name='学号')

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = '用户'
        managed = False  # 关键设置：告诉Django不要管理表结构


    def __str__(self):
        return self.username

class Test(models.Model):
    xh = models.CharField(max_length=20, primary_key=True, verbose_name='学号')
    mm = models.CharField(max_length=100, verbose_name='密码')
    age = models.IntegerField(verbose_name='年龄')
    # created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    # updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'test'  # 指定表名
        managed = False  # 关键设置：告诉Django不要管理表结构
        verbose_name = '测试表'
        verbose_name_plural = '测试表'

    def __str__(self):
        return f"{self.xh} - {self.age}岁"
    
    '''product'''
class Category(models.Model):
    """商品分类表：如「电子产品」「服装」「图书」"""
    Cname = models.CharField(max_length=100, verbose_name="分类名称", unique=True)
    Cid = models.IntegerField(verbose_name="分类id",primary_key=True)



    
    class Meta:
        db_table = 'spfl'  # 指定表名
        verbose_name = "商品分类"
        managed = False  # 关键设置：告诉Django不要管理表结构

        verbose_name_plural = "商品分类"
        ordering = ["Cname"]  # 按分类名称排序

    def __str__(self):
        return f"{self.Cname} (cid: {self.Cid})"

'''
class Product(models.Model):
    """商品表：存储商品核心信息，关联分类表"""
    Pname = models.CharField(max_length=200, verbose_name="商品名称")  # 搜索核心字段1

    cid = models.ForeignKey(
        Category,
        to_field="Cid",  # 明确关联Category表的cid字段
        on_delete=models.CASCADE,  # 当关联的Category记录被删除时的处理方式
        related_name="locations",  # 反向查询名称：通过category.locations获取关联的位置
        verbose_name="关联的分类ID"
    )

    description = models.TextField(blank=True, verbose_name="商品描述")  # 搜索核心字段2（支持模糊匹配）
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="商品价格")  # 价格筛选字段
    stock = models.PositiveIntegerField(default=0, verbose_name="库存数量")
    is_active = models.BooleanField(default=True, verbose_name="是否上架")  # 仅搜索上架商品
    image = models.ImageField(upload_to="products/", blank=True, null=True, verbose_name="商品图片")
    is_sold = models.BooleanField(default=False, verbose_name="是否售出")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    class Meta:
        db_table = "my_custom_product_table"
        verbose_name = "商品"
        verbose_name_plural = "商品"
        ordering = ["id"]  

    def __str__(self):
        return f"{self.Pname} (lid: {self.id}, cid: {self.cid.Cid})"
        '''