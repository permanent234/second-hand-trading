# Second Hand 项目

## 环境要求
- Python 3.8+
- Django 5.2
- 其他依赖见 `requirements.txt`

## 快速开始

### 1. 克隆项目

```bash
git clone https://gitee.com/Tianana017/second-hand.git
cd second-hand
```

### 2. 创建虚拟环境
```bash
# Windows
python -m venv venv

# Linux/macOS
python3 -m venv venv
```
或者在IDE(PyCharm)中创建虚拟环境

### 3. 激活虚拟环境
```bash
# Windows (CMD)
venv\Scripts\activate

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Linux/macOS
source venv/bin/activate
```
激活成功后，命令行提示符前会显示 (venv) 标识。

### 4. 安装依赖包
```bash
pip install -r requirements.txt
```
### 5. 数据库迁移(非必须)
```bash
python manage.py migrate
```
### 7. 运行项目
```bash
python manage.py runserver
#用daphne带动asgi
daphne -p 8000 SecondHand.asgi:application
#服务器上
daphne -p 8888 -b 0.0.0.0 SecondHand.asgi:application

```
## 项目结构
``` text
SecondHand/
├── venv/                 # 虚拟环境（已忽略，需要自行创建）
├── SecondHand/           # 项目主目录
│   ├── __init__.py
│   ├── settings.py       # 项目设置
│   ├── urls.py          # 主路由配置
│   ├── asgi.py          # ASGI配置
│   └── wsgi.py          # WSGI配置
├── manage.py            # Django管理脚本
├── requirements.txt     # 项目依赖包列表
├── db.sqlite3          # 数据库文件（已忽略，运行后自动生成）
└── README.md           # 项目说明文件
```
## 常用命令
``` bash 
# 启动开发服务器
python manage.py runserver

# 启动开发服务器并指定端口
python manage.py runserver 8080

# 创建新的应用
python manage.py startapp app_name

# 创建数据库迁移文件
python manage.py makemigrations

# 执行数据库迁移
python manage.py migrate

# 进入Django shell
python manage.py shell

# 收集静态文件
python manage.py collectstatic

# 查看所有可用的管理命令
python manage.py help

```
## 注意事项
1. 虚拟环境：venv/ 文件夹已被 git 忽略，每个开发者需要自行创建虚拟环境
2. 数据库：db.sqlite3 文件已被忽略，首次运行时会自动生成空数据库
3. 环境配置：如需修改数据库配置或其他设置，请编辑 SecondHand/settings.py
4. 依赖管理：安装新的Python包后，请使用以下命令更新依赖列表：
```bash
pip freeze > requirements.txt
```

### 修改模型
```
#在修改模型后，需要运行迁移命令来更新数据库表结构：

python manage.py makemigrations

python manage.py migrate

```
## 故障排除



### 如果遇到数据库错误
``` bash
# 删除旧的数据库文件（针对数据库链接是本地的情况，远程数据库如有重要数据请先备份）
rm db.sqlite3

# 重新创建数据库
python manage.py migrate
```
#### 如果遇到包依赖错误
``` bash
# 重新安装所有依赖
pip install --force-reinstall -r requirements.txt
```
