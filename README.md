# 校园二手交易平台

> **基于 Django + Channels 的校园闲置物品交易 Web 应用**
>
> 支持实时聊天 | 商品发布 | 分类搜索 | 个人中心

## 项目简介

本项目是一个面向高校学生的**校园二手交易平台**，采用 Django 后端 + Vue 前端架构，支持用户注册登录、商品发布与管理、实时在线聊天、分类搜索、个人主页等核心功能。

平台旨在解决校园内闲置物品流转问题，让学生可以便捷地发布、浏览和交易二手商品，同时通过实时聊天功能实现买卖双方的即时沟通。

## 在线预览

- **项目地址**：http://8.148.24.79:2222

## 项目截图

### 首页 - 商品浏览与搜索

![首页](assets/screenshot1-home.png)

### 消息中心 - 实时聊天

![聊天](assets/screenshot2-chat.png)

### 个人中心 - 用户信息与管理

![个人中心](assets/screenshot3-profile.png)

## 核心功能

| 模块 | 功能描述 |
|------|----------|
| 🔐 用户系统 | 注册、登录、JWT Token 认证、个人资料管理 |
| 📦 商品管理 | 发布商品、上传图片、编辑信息、删除商品 |
| 🔍 商品搜索 | 关键词搜索、分类筛选（学习用品/生活用品/电子产品/美妆护肤/服装鞋包/食品饮料/其他） |
| 💬 实时聊天 | WebSocket 双向通信、消息已读未读、会话列表、消息历史 |
| 👤 个人主页 | 个人信息展示、我的商品列表、编辑资料 |

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **后端框架** | Django 5.2 + Django REST Framework | RESTful API 开发 |
| **实时通信** | Django Channels + Daphne + WebSocket | 实时聊天功能 |
| **数据库** | MySQL 8.0 | 关系型数据库 |
| **文件存储** | 阿里云 OSS | 商品图片云存储 |
| **前端** | Vue 3 + Element Plus | 响应式单页面应用 |
| **认证** | JWT (JSON Web Token) | 无状态用户认证 |
| **部署** | Daphne ASGI 服务器 | 支持 WebSocket 的生产部署 |

## 系统架构

```mermaid
graph TD
    A[用户] -->|HTTP/WebSocket| B[Nginx]
    B -->|HTTP| C[Daphne ASGI Server]
    B -->|WebSocket| C
    C -->|WSGI| D[Django HTTP Handler]
    C -->|ASGI| E[Django Channels Consumer]
    D --> F[DRF Views]
    E --> G[Chat Consumer]
    F --> H[Models]
    G --> H
    H --> I[MySQL Database]
    F --> J[Aliyun OSS]
```

## 实时聊天设计

### 技术方案

采用 **Django Channels + WebSocket** 实现全双工实时通信：

```mermaid
sequenceDiagram
    participant A as 买家
    participant B as WebSocket Server
    participant C as 卖家

    A->>B: 建立 WebSocket 连接
    C->>B: 建立 WebSocket 连接
    A->>B: 发送消息
    B->>B: 保存消息到数据库
    B->>C: 实时推送消息
    C->>B: 发送回复
    B->>B: 保存消息到数据库
    B->>A: 实时推送消息
```

### 核心功能

- **会话管理**：自动创建买卖双方的聊天会话，支持会话列表展示
- **消息状态**：已读/未读状态标记，未读消息数量实时显示
- **消息历史**：支持查看历史聊天记录，按时间倒序排列
- **权限控制**：仅会话参与者可查看和发送消息

### 数据库模型

```python
class Conversation(models.Model):
    participant1 = models.ForeignKey(User, related_name='conversations_as_p1')
    participant2 = models.ForeignKey(User, related_name='conversations_as_p2')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Message(models.Model):
    conversation = models.ForeignKey(Conversation, related_name='messages')
    sender = models.ForeignKey(User)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
```

## 项目结构

```
SecondHand/
├── SecondHand/               # Django 项目配置
│   ├── settings.py           # 项目设置（MySQL、OSS、Channels）
│   ├── urls.py               # 主路由配置
│   ├── asgi.py               # ASGI 配置（Channels）
│   └── wsgi.py               # WSGI 配置
├── user_api/                 # 用户模块
│   ├── models.py             # User 模型（自定义用户）
│   ├── views.py              # 登录、注册、JWT 认证
│   └── serializers.py        # 序列化器
├── market_api/               # 商品市场模块
│   ├── models.py             # Product 模型（商品信息）
│   ├── views.py              # 商品 CRUD、搜索、分类
│   └── serializers.py        # 序列化器
├── chats/                    # 实时聊天模块
│   ├── models.py             # Conversation + Message 模型
│   ├── views.py              # 会话管理、消息接口
│   ├── consumers.py          # WebSocket Consumer
│   ├── routing.py            # WebSocket 路由
│   └── serializers.py        # 序列化器
├── manage.py                 # Django 管理脚本
├── requirements.txt          # 依赖包列表
└── README.md                 # 项目说明
```

## API 接口

### 用户接口

```
POST /api/users/register/          → 用户注册
POST /api/users/login/             → 用户登录（返回 JWT）
GET  /api/users/profile/           → 获取个人资料
PUT  /api/users/profile/           → 更新个人资料
```

### 商品接口

```
GET    /api/products/              → 商品列表（支持搜索、分类筛选）
POST   /api/products/              → 发布商品
GET    /api/products/{id}/         → 商品详情
PUT    /api/products/{id}/         → 更新商品
DELETE /api/products/{id}/         → 删除商品
GET    /api/products/my/           → 我的商品列表
```

### 聊天接口

```
GET    /api/conversations/         → 会话列表（含未读数）
POST   /api/conversations/start/   → 创建/获取会话
GET    /api/conversations/{id}/messages/ → 消息历史
POST   /api/messages/              → 发送消息（HTTP 备用）
WS     /ws/chat/{conversation_id}/ → WebSocket 实时通信
```

## 快速启动

```bash
# 1. 克隆项目
git clone https://github.com/permanent234/second-hand-trading.git
cd second-hand-trading

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 数据库迁移
python manage.py migrate

# 5. 启动开发服务器
python manage.py runserver

# 6. 启动 WebSocket 服务器（新终端）
daphne -p 8000 SecondHand.asgi:application
```

## 环境配置

### 数据库（MySQL）

```python
# SecondHand/settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'second_hand',
        'USER': 'your_username',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 阿里云 OSS（图片存储）

```python
# SecondHand/settings.py
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_ACCESS_KEY_ID = 'your_access_key'
AWS_SECRET_ACCESS_KEY = 'your_secret_key'
AWS_STORAGE_BUCKET_NAME = 'your_bucket_name'
AWS_S3_ENDPOINT_URL = 'https://oss-cn-hangzhou.aliyuncs.com'
```

## 个人贡献

本人主要负责**实时聊天模块**的开发：

- **技术选型**：与 AI 协作调研并确定 Django Channels + WebSocket 技术方案
- **模型设计**：设计 Conversation（会话）和 Message（消息）数据模型，支持未读消息计数和会话排序
- **WebSocket 实现**：编写 ChatConsumer，处理连接建立、消息接收、实时推送、连接断开等生命周期
- **REST API 开发**：实现会话创建、消息历史查询、未读消息标记等 HTTP 接口
- **权限控制**：实现 IsParticipant 权限类，确保只有会话参与者可访问聊天内容
- **前端对接**：与前端团队协作，完成 WebSocket 连接管理和消息实时渲染

## 技术亮点

1. **WebSocket 实时通信**：基于 Django Channels 实现全双工通信，消息延迟 < 100ms
2. **未读消息计数**：使用 Django ORM 的 annotate + Count 实现高效的未读数统计
3. **阿里云 OSS 存储**：商品图片直接上传至云端，减轻服务器压力
4. **JWT 无状态认证**：RESTful API 使用 JWT Token，WebSocket 通过 URL 参数传递 Token
5. **会话自动创建**：买家点击"联系卖家"时自动创建或复用已有会话，无需手动添加好友

## 未来优化方向

- [ ] **消息加密**：端到端加密，保护用户隐私
- [ ] **消息撤回**：支持 2 分钟内撤回消息
- [ ] **图片/文件消息**：支持发送图片和文件
- [ ] **消息搜索**：支持按关键词搜索历史消息
- [ ] **在线状态**：显示用户在线/离线状态
- [ ] **消息提醒**：浏览器推送通知 + 邮件提醒
- [ ] **交易状态**：聊天中集成"确认交易"、"评价"等功能
- [ ] **举报系统**：支持举报违规商品和聊天内容

## 参考信息

- **原 Gitee 仓库**：[https://gitee.com/Tianana017/second-hand](https://gitee.com/Tianana017/second-hand)
- **Django Channels 文档**：[https://channels.readthedocs.io/](https://channels.readthedocs.io/)
- **Django REST Framework**：[https://www.django-rest-framework.org/](https://www.django-rest-framework.org/)

## 许可证

本项目为课程实训作品，仅供学习交流使用。

---

> 📌 **GitHub**: https://github.com/permanent234/second-hand-trading
> 🌐 **在线体验**: http://8.148.24.79:2222
