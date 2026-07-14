from sqlalchemy import create_engine, text
from getpass import getpass
import secrets
import string
import csv
from pathlib import Path
from urllib.parse import quote_plus


print("""
========================================================

他山2026 PostgreSQL Platform 初始化脚本 v1.00

作者:
    beihe2
  
========================================================
用途:
    本脚本用于初始化 PostgreSQL 数据平台基础结构，包括：

    1. 创建/重建 prod 生产数据库
    2. 创建 dev13 测试数据库（已有则保留）
    3. 创建业务 schema:
        sch1 ~ sch9
        schx
    4. 创建管理员账号:
        sdev
    5. 创建业务岗位账号:
        schXs(schema高权)
        schXa/(common)
        schXreader(只让看不让动的)
    6. 配置数据库权限体系


========================================================

风险说明:

1. 本脚本会删除已有的 prod 数据库。
   prod 内全部数据将永久丢失。

2. 本脚本会创建大量数据库用户和权限。

3. 本脚本应仅用于数据库初始化阶段。
   不建议在正式生产环境重复执行。

4. 执行前请确认已经完成必要的数据备份。

========================================================
""")


confirm = input('请输入"Olen teadlik ülaltoodud riskidest"以继续:\n')

normalized = (
    confirm.lower()
    .replace("ü", "u")
    .replace(" ", "")
)

if normalized != "olenteadlikulaltoodudriskidest":
    print("未确认风险，程序退出。")
    raise SystemExit(0)


def fail_stop(e):
    print("\n初始化失败，程序终止:")
    print(e)
    raise SystemExit(1)


admin_user = input("请输入已有 PostgreSQL 超级管理员账号:")

admin_password = getpass("请输入密码:")

host = input(
    "请输入 PostgreSQL 地址(默认 localhost): "
).strip() or "localhost"

port = input(
    "请输入 PostgreSQL 端口(默认 8700): "
).strip() or "8700"


admin_url = (
    f"postgresql://{quote_plus(admin_user)}:"
    f"{quote_plus(admin_password)}"
    f"@{host}:{port}/postgres"
)


try:
    engine = create_engine(
        admin_url,
        isolation_level="AUTOCOMMIT"
    )
except Exception as e:
    fail_stop(e)


def execute(sql):
    try:
        with engine.connect() as conn:
            conn.execute(text(sql))
    except Exception as e:
        fail_stop(e)


def db_exists(name):
    with engine.connect() as conn:
        return conn.execute(
            text("""
            SELECT 1
            FROM pg_database
            WHERE datname=:name
            """),
            {"name": name}
        ).fetchone() is not None


def generate_password():
    letters = ''.join(
        secrets.choice(string.ascii_uppercase)
        for _ in range(8)
    )

    numbers = ''.join(
        secrets.choice(string.digits)
        for _ in range(8)
    )

    pwd = list(letters + numbers)

    secrets.SystemRandom().shuffle(pwd)

    return ''.join(pwd)


accounts = []


print("[1/7] 删除旧 prod")

execute("""
DROP DATABASE IF EXISTS prod
WITH (FORCE);
""")


print("[2/7] 检查 dev13")

if not db_exists("dev13"):
    execute("CREATE DATABASE dev13;")


execute("""
CREATE DATABASE prod;
""")

print("[3/7] prod 创建完成")


prod_url = (
    f"postgresql://{quote_plus(admin_user)}:"
    f"{quote_plus(admin_password)}"
    f"@{host}:{port}/prod"
)

try:
    prod_engine = create_engine(
        prod_url,
        isolation_level="AUTOCOMMIT"
    )
except Exception as e:
    fail_stop(e)


def prod_execute(sql):
    try:
        with prod_engine.connect() as conn:
            conn.execute(text(sql))
    except Exception as e:
        fail_stop(e)


print("[4/7] 创建账号")


managed_users = ["sdev"]

for i in range(1, 10):
    managed_users.extend([
        f"sch{i}s",
        f"sch{i}a",
        f"sch{i}b",
        f"sch{i}reader"
    ])


for username in managed_users:
    execute(
        f"DROP ROLE IF EXISTS {username};"
    )


sdev_password = generate_password()

execute(
f"""
CREATE ROLE sdev
WITH LOGIN
PASSWORD '{sdev_password}'
CREATEDB
CREATEROLE
NOSUPERUSER;
"""
)

accounts.append(
    ["sdev", sdev_password, "ADMIN"]
)


for i in range(1, 10):

    for role, typ in [
        ("s", "OWNER"),
        ("a", "READWRITE"),
        ("b", "READWRITE"),
        ("reader", "READONLY")
    ]:

        username = f"sch{i}{role}"
        password = generate_password()

        execute(
        f"""
        CREATE ROLE {username}
        WITH LOGIN
        PASSWORD '{password}';
        """
        )

        accounts.append(
            [username, password, typ]
        )


print("[5/7] 创建 schema")


for i in range(1, 10):

    schema = f"sch{i}"
    owner = f"sch{i}s"

    prod_execute(
    f"""
    CREATE SCHEMA {schema}
    AUTHORIZATION {owner};

    REVOKE CREATE
    ON SCHEMA {schema}
    FROM PUBLIC;
    """
    )


prod_execute(
f"""
CREATE SCHEMA schx
AUTHORIZATION {admin_user};

REVOKE CREATE
ON SCHEMA schx
FROM PUBLIC;
"""
)


print("[6/7] 配置权限")


for i in range(1, 10):

    schema = f"sch{i}"

    prod_execute(
    f"""
    GRANT USAGE
    ON SCHEMA {schema}
    TO sch{i}a, sch{i}b, sch{i}reader;


    GRANT SELECT,INSERT,UPDATE
    ON ALL TABLES
    IN SCHEMA {schema}
    TO sch{i}a, sch{i}b;


    GRANT SELECT
    ON ALL TABLES
    IN SCHEMA {schema}
    TO sch{i}reader;


    ALTER DEFAULT PRIVILEGES
    FOR ROLE sch{i}s
    IN SCHEMA {schema}
    GRANT SELECT,INSERT,UPDATE
    ON TABLES
    TO sch{i}a, sch{i}b;


    ALTER DEFAULT PRIVILEGES
    FOR ROLE sch{i}s
    IN SCHEMA {schema}
    GRANT SELECT
    ON TABLES
    TO sch{i}reader;


    ALTER DEFAULT PRIVILEGES
    FOR ROLE sch{i}s
    IN SCHEMA {schema}
    GRANT USAGE,SELECT
    ON SEQUENCES
    TO sch{i}a, sch{i}b, sch{i}reader;
    """
    )


print("[7/7] 输出账号")

output = Path("tashan2026_accounts.csv")

with open(
    output,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.writer(f)

    writer.writerow(
        [
            "username",
            "password",
            "type"
        ]
    )

    writer.writerows(accounts)


print("""
================================================

TASHAN 2026 PostgreSQL 初始化完成

账号:
tashan2026_accounts.csv

================================================
""")
