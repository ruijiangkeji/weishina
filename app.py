import streamlit as st
import pandas as pd
import sqlite3
import datetime
import os

# 数据库初始化
def init_db():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()

    # 商品表
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (pid TEXT PRIMARY KEY,
                  name TEXT,
                  category TEXT,
                  price REAL,
                  stock INTEGER,
                  warn_stock INTEGER DEFAULT 0)''')

    # 入库表
    c.execute('''CREATE TABLE IF NOT EXISTS in_records
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  pid TEXT,
                  name TEXT,
                  num INTEGER,
                  operator TEXT,
                  time TEXT,
                  remark TEXT)''')

    # 出库表
    c.execute('''CREATE TABLE IF NOT EXISTS out_records
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  pid TEXT,
                  name TEXT,
                  num INTEGER,
                  operator TEXT,
                  customer TEXT,
                  time TEXT,
                  remark TEXT)''')

    # 日志
    c.execute('''CREATE TABLE IF NOT EXISTS logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user TEXT,
                  action TEXT,
                  time TEXT)''')

    conn.commit()
    conn.close()

# 日志记录
def add_log(user, action):
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO logs (user, action, time) VALUES (?,?,?)",
              (user, action, now))
    conn.commit()
    conn.close()

# 初始化
init_db()

# 登录状态
if 'login' not in st.session_state:
    st.session_state.login = False
if 'user' not in st.session_state:
    st.session_state.user = ''

# 登录
def login():
    st.title("🔐 库存管理系统登录")
    user = st.text_input("账号")
    pwd = st.text_input("密码", type="password")
    if st.button("登录"):
        # 管理员
        if user == "admin" and pwd == "admin888":
            st.session_state.login = True
            st.session_state.user = "admin"
            add_log(user, "登录系统")
            st.rerun()
        # 员工
        elif user == "staff" and pwd == "staff123":
            st.session_state.login = True
            st.session_state.user = "staff"
            add_log(user, "登录系统")
            st.rerun()
        else:
            st.error("账号或密码错误")

# 数据库操作工具
def get_products():
    conn = sqlite3.connect('inventory.db')
    df = pd.read_sql("SELECT * FROM products", conn)
    conn.close()
    return df

def get_in_records():
    conn = sqlite3.connect('inventory.db')
    df = pd.read_sql("SELECT * FROM in_records", conn)
    conn.close()
    return df

def get_out_records():
    conn = sqlite3.connect('inventory.db')
    df = pd.read_sql("SELECT * FROM out_records", conn)
    conn.close()
    return df

def get_logs():
    conn = sqlite3.connect('inventory.db')
    df = pd.read_sql("SELECT * FROM logs ORDER BY id DESC", conn)
    conn.close()
    return df

# 主程序
if not st.session_state.login:
    login()
else:
    st.sidebar.title(f"欢迎，{st.session_state.user}")
    if st.sidebar.button("退出登录"):
        st.session_state.login = False
        st.rerun()

    menu = st.sidebar.selectbox("菜单",
                                ["商品管理",
                                 "商品入库",
                                 "商品出库",
                                 "库存查询",
                                 "入库记录",
                                 "出库记录",
                                 "库存预警",
                                 "操作日志"])

    # ----------------------
    # 商品管理
    # ----------------------
    if menu == "商品管理":
        st.title("📦 商品管理")
        df = get_products()
        st.dataframe(df, use_container_width=True)

        if st.session_state.user == "admin":
            st.subheader("新增商品")
            pid = st.text_input("商品编号")
            name = st.text_input("商品名称")
            cate = st.text_input("分类")
            price = st.number_input("单价", min_value=0.0)
            stock = st.number_input("初始库存", min_value=0)
            warn = st.number_input("预警库存", min_value=0)

            if st.button("添加商品"):
                try:
                    conn = sqlite3.connect('inventory.db')
                    c = conn.cursor()
                    c.execute("INSERT INTO products VALUES (?,?,?,?,?,?)",
                              (pid, name, cate, price, stock, warn))
                    conn.commit()
                    conn.close()
                    add_log(st.session_state.user, f"添加商品 {pid}")
                    st.success("添加成功")
                    st.rerun()
                except:
                    st.error("编号重复")

            st.subheader("删除商品")
            del_pid = st.selectbox("选择要删除的商品", df['pid'].tolist() if not df.empty else [])
            if st.button("删除"):
                conn = sqlite3.connect('inventory.db')
                c = conn.cursor()
                c.execute("DELETE FROM products WHERE pid=?", (del_pid,))
                conn.commit()
                conn.close()
                add_log(st.session_state.user, f"删除商品 {del_pid}")
                st.success("已删除")
                st.rerun()

    # ----------------------
    # 入库
    # ----------------------
    elif menu == "商品入库":
        st.title("📥 商品入库")
        df = get_products()
        if df.empty:
            st.warning("请先添加商品")
        else:
            pid = st.selectbox("选择商品", df['pid'].tolist())
            name = df[df['pid'] == pid].iloc[0]['name']
            num = st.number_input("入库数量", min_value=1)
            remark = st.text_input("备注")
            if st.button("确认入库"):
                now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn = sqlite3.connect('inventory.db')
                c = conn.cursor()
                c.execute("UPDATE products SET stock = stock + ? WHERE pid=?", (num, pid))
                c.execute("INSERT INTO in_records (pid,name,num,operator,time,remark) VALUES (?,?,?,?,?,?)",
                          (pid, name, num, st.session_state.user, now, remark))
                conn.commit()
                conn.close()
                add_log(st.session_state.user, f"商品{pid}入库{num}件")
                st.success("入库成功")

    # ----------------------
    # 出库
    # ----------------------
    elif menu == "商品出库":
        st.title("📤 商品出库")
        df = get_products()
        if df.empty:
            st.warning("暂无商品")
        else:
            pid = st.selectbox("选择商品", df['pid'].tolist())
            row = df[df['pid'] == pid].iloc[0]
            name = row['name']
            stock = row['stock']
            st.info(f"当前库存：{stock}")

            num = st.number_input("出库数量", min_value=1, max_value=stock)
            customer = st.text_input("客户/用途")
            remark = st.text_input("备注")
            if st.button("确认出库"):
                now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn = sqlite3.connect('inventory.db')
                c = conn.cursor()
                c.execute("UPDATE products SET stock = stock - ? WHERE pid=?", (num, pid))
                c.execute("INSERT INTO out_records (pid,name,num,customer,operator,time,remark) VALUES (?,?,?,?,?,?,?)",
                          (pid, name, num, customer, st.session_state.user, now, remark))
                conn.commit()
                conn.close()
                add_log(st.session_state.user, f"商品{pid}出库{num}件")
                st.success("出库成功")

    # ----------------------
    # 库存查询
    # ----------------------
    elif menu == "库存查询":
        st.title("📊 库存查询")
        df = get_products()
        search = st.text_input("搜索商品编号/名称")
        if search:
            df = df[df['pid'].str.contains(search) | df['name'].str.contains(search)]
        st.dataframe(df, use_container_width=True)

    # ----------------------
    # 记录
    # ----------------------
    elif menu == "入库记录":
        st.title("📥 入库记录")
        st.dataframe(get_in_records(), use_container_width=True)

    elif menu == "出库记录":
        st.title("📤 出库记录")
        st.dataframe(get_out_records(), use_container_width=True)

    # ----------------------
    # 预警
    # ----------------------
    elif menu == "库存预警":
        st.title("⚠️ 库存预警")
        df = get_products()
        warn_df = df[df['stock'] <= df['warn_stock']]
        if warn_df.empty:
            st.success("所有商品库存正常")
        else:
            st.dataframe(warn_df, use_container_width=True)

    # ----------------------
    # 日志
    # ----------------------
    elif menu == "操作日志":
        st.title("📝 操作日志")
        st.dataframe(get_logs(), use_container_width=True)