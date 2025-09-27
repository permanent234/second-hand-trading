import random
from django.core.mail import send_mail
from django.conf import settings
import re


def generate_verification_code():
    """生成6位数字验证码"""
    return ''.join(random.choices('0123456789', k=6))

def send_verification_email(email, code):
    """发送验证码邮件"""
    subject = '验证码 - Second Hand'
    message = f'您的验证码是：{code}，有效期为5分钟。请勿将验证码泄露给他人。'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [email]
    
    try:
        send_mail(subject, message, from_email, recipient_list)
        return True
    except Exception as e:
        print(f"发送邮件失败: {e}")
        return False


def replace_url_regex(original_url, pattern=None, replacement=None):
    """
    使用正则表达式替换URL

    Args:
        original_url: 原始URL
        pattern: 正则表达式模式
        replacement: 替换内容

    Returns:
        str: 替换后的URL
    """
    # 默认模式：匹配任意域名下的/oss/路径
    default_pattern = r'https://[^/]+/oss/'
    default_replacement = 'https://eo-oss.roy22.xyz/'
    print('original_url',original_url)
    pattern = pattern or default_pattern
    replacement = replacement or default_replacement

    return re.sub(pattern, replacement, original_url)


# # 使用示例
# original_url = 'https://eafff1a65f59215e08b2d2c91c845d77.r2.cloudflarestorage.com/oss/secondHand/avatars/avatar_2_8kLEpxJ.jpg'
# new_url = replace_url_regex(original_url)
# print(new_url)