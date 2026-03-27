import streamlit as st
import json
import os

# --- 配置文件 ---
DATA_FILE = "inventory_data.json"
USERS = {
    "usernames": {
        "admin": {"password": "admin123", "name": "管理员", "role": "admin"},
        "staff": {"password": "123456", "name": "员工", "role": "viewer"}
    }
}

# --- 工具函数 ---
def load_data():
    if not os.path.exists(DATA_FILE):
        return {"products": {}}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# --- 界面逻辑 ---
st.set_page_config(page_title="库存管理系统", page_icon="📦")

# 简单登录（演示用）
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    st.title("📦 库存管理系统 - 登录")
    username = st.text_input("用户名")
    password = st.text_input("密码", type="password")
    
    if st.button("登录"):
        if username in USERS["usernames"] and USERS["usernames"][username]["password"] == password:
            st.session_state['logged_in'] = True
            st.session_state['username'] = username
            st.rerun()
        else:
            st.error("用户名或密码错误")
    st.stop()

# --- 主界面 ---
st.sidebar.title(f"欢迎, {st.session_state['username']}")
if st.sidebar.button("退出登录"):
    st.session_state['logged_in'] = False
    st.rerun()

menu = st.sidebar.selectbox("功能菜单", ["查看库存", "商品入库", "商品出库"])
data = load_data()

if menu == "查看库存":
    st.title("📊 当前库存")
    if data["products"]:
        st.table(data["products"])
    else:
        st.info("暂无商品")

elif menu == "商品入库":
    st.title("➕ 商品入库")
    pid = st.text_input("商品编号")
    name = st.text_input("商品名称")
    price = st.number_input("单价", min_value=0.0)
    count = st.number_input("入库数量", min_value=0, step=1)
    
    if st.button("确认入库"):
        if pid in data["products"]:
            data["products"][pid]["count"] += count
        else:
            data["products"][pid] = {"name": name, "price": price, "count": count}
        save_data(data)
        st.success("入库成功！")

elif menu == "商品出库":
    st.title("➖ 商品出库")
    pid = st.selectbox("选择商品", list(data["products"].keys()) if data["products"] else [])
    count = st.number_input("出库数量", min_value=0, step=1)
    
    if st.button("确认出库"):
        if pid and data["products"][pid]["count"] >= count:
            data["products"][pid]["count"] -= count
            save_data(data)
            st.success("出库成功！")
        else:
            st.error("库存不足")