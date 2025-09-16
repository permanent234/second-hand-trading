from django.db import models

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