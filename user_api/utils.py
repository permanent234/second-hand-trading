import random
from django.core.mail import send_mail
from django.conf import settings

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