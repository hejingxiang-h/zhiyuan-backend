"""
数据库初始化脚本 - 创建数据库和测试数据
"""
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def create_database():
    """创建数据库"""
    try:
        # 连接MySQL（不指定数据库）
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", "")
        )
        cursor = connection.cursor()
        
        # 创建数据库
        db_name = os.getenv("DB_NAME", "zhiyuan_db")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        print(f"[OK] 数据库 '{db_name}' 创建成功")
        
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"❌ 创建数据库失败: {e}")
        print("\n请确保：")
        print("1. MySQL已安装并正在运行")
        print("2. .env文件中的数据库配置正确")
        print("3. 数据库用户有创建数据库的权限")
        return False

def test_connection():
    """测试数据库连接"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "zhiyuan_db")
        )
        cursor = connection.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        print(f"[OK] 数据库连接成功！MySQL版本: {version[0]}")
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"❌ 数据库连接失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("智愿App - 数据库初始化")
    print("=" * 60)
    
    # 创建数据库
    if create_database():
        # 测试连接
        test_connection()
    
    print("=" * 60)
