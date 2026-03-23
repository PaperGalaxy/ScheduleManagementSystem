import os
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from app.utils.database import init_db

# 加载环境变量
load_dotenv()

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    
    # 核心配置
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URI", "sqlite:///data/app.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JSON_AS_ASCII"] = False  # 强制解决中文乱码
    app.config["JSON_SORT_KEYS"] = False
    
    # 初始化数据库
    init_db(app)
    
    # 解决跨域
    CORS(app, supports_credentials=True)
    
    # 注册路由（放到函数内部，彻底解决循环导入）
    from app.routes import register_routes
    register_routes(app)
    
    return app

if __name__ == "__main__":
    app = create_app()
    
    # 启动提示
    print("="*60)
    print("🚀 校园作息管理系统后端启动成功！")
    print("📡 本地访问地址: http://127.0.0.1:5001")
    print("🧪 测试接口地址: http://127.0.0.1:5001/api/auth/test")
    print("="*60)
    
    # 启动服务（关闭自动重载，避免多进程报错）
    app.run(host="0.0.0.0", port=5001, debug=False, use_reloader=False)