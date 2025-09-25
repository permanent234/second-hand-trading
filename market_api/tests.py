# test_zhou_direct_login.py
import requests

# ✅ 你的 API 基础地址
BASE_URL = "http://127.0.0.1:8000"
HEADERS = {"Content-Type": "application/json"}

# 🎯 用户信息
username = "Zhou"
password = "666666"

# 1. 🔐 直接登录（跳过注册）
print("🔐 正在登录用户 Zhou...")
login_data = {
    "username": username,
    "password": password
}

resp = requests.post(f"{BASE_URL}/api/login/", json=login_data, headers=HEADERS)

if resp.status_code != 200:
    print(f"❌ 登录失败！HTTP {resp.status_code}")
    print(resp.text)
    exit()

result = resp.json()
if result.get('code') != '01':
    print(f"❌ 登录失败：{result.get('msg', '未知错误')}")
    exit()

# ✅ 修复：从 data.token 提取
data = result.get('data')
if not data:
    print("❌ 响应中缺少 'data' 字段！")
    print("实际返回：", result)
    exit()

token = data.get('token')  # ✅ 正确路径：data.token
if not token:
    print("❌ data 中没有 'token' 字段！")
    print("实际 data：", data)
    exit()

user_id = data.get('user_id')
print(f"✅ 登录成功！用户 ID: {user_id}, Token: {token[:10]}...")

# 2. 🛡️ 创建认证 Header
auth_headers = {
    "Authorization": f"Token {token}",
    "Content-Type": "application/json"
}

# 3. 🛍️ 创建商品
print("\n📦 正在创建商品...")
product_data = {
    "name": "笔记本",
    "description": "九成新",
    "price": "99.00",
    "image":None
}

resp = requests.post(f"{BASE_URL}/api/products/", json=product_data, headers=auth_headers)

if resp.status_code == 201:
    product = resp.json()
    # ✅ 根据你的 API 结构，可能也需要从 data 中取 id
    product_id = product.get('data', {}).get('id') or product.get('id')
    if not product_id:
        print("❌ 创建商品成功，但无法提取 product_id")
        print("响应内容：", product)
        exit()
    print(f"✅ 商品创建成功！ID: {product_id}")
else:
    print(f"❌ 创建商品失败：{resp.status_code}")
    print("响应内容：", resp.text)
    exit()

# 4. ✏️ 修改商品价格
print(f"\n✏️ 正在修改商品 ID={product_id} 的价格...")
update_data = {"price": "9.9"}
resp = requests.patch(
    f"{BASE_URL}/api/products/{product_id}/",
    json=update_data,
    headers=auth_headers
)

if resp.status_code == 200:
    print("✅ 价格修改成功！新价格：499.00")
else:
    print(f"❌ 修改失败：{resp.status_code}")
    print("响应内容：", resp.text)

# 🔍 获取“我的商品”
print("\n👀 正在获取‘我的商品’...")
resp = requests.get(f"{BASE_URL}/api/my-products/", headers=auth_headers)

if resp.status_code == 200:
    my_products = resp.json()

    # ✅ 安全提取：如果是 dict 就取 data，否则直接当 list 用
    data_list = my_products.get('data') if isinstance(my_products, dict) else my_products

    if not data_list:
        print("✅ ‘我的商品’列表为空")
    else:
        print(f"✅ ‘我的商品’列表：")
        for p in data_list:
            print(f"   {p['name']} | ￥{p['price']} | 已售: {p['is_sold']}")
else:
    print(f"❌ 获取‘我的商品’失败：{resp.status_code}")
    print("响应内容：", resp.text)