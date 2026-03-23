import os
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy

load_dotenv()

# 初始化SQLAlchemy实例
db = SQLAlchemy()

def init_db(app):
    """初始化数据库连接"""
    db_type = os.getenv("DB_TYPE", "sqlite")
    
    if db_type == "sqlite":
        # 处理SQLite路径，确保不会出现None类型报错
        db_path = os.getenv("SQLITE_DB_PATH", "./data/app.db")
        # 确保data文件夹存在
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        # 拼接SQLite连接串
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.abspath(db_path)}"
    else:
        # MySQL备用配置，暂时不用
        pass
    
    # 关闭修改追踪，避免警告
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # 绑定app到db实例
    db.init_app(app)

def get_db():
    """获取数据库会话"""
    return db.session