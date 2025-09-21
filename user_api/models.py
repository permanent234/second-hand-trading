from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    用户模型
    继承自 AbstractUser，保留了用户名、密码、邮箱等基本字段
    """
    # 扩展字段
    first_name = None
    last_name = None

    phoneNumber = models.CharField(max_length=11, blank=True, null=True, verbose_name='手机号')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='头像')
    dormitory_number = models.CharField(max_length=20, blank=True, null=True, verbose_name='宿舍号')
    grade = models.CharField(max_length=20, blank=True, null=True, verbose_name='年级')
    ZY = models.CharField(max_length=20, blank=True, null=True, verbose_name='专业')
    XH = models.CharField(max_length=20, blank=True, null=True, verbose_name='学号')

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = '用户'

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