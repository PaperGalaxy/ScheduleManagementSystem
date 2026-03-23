def register_routes(app):
    """
    注册所有API路由
    """
    from app.routes.auth import bp as auth_bp
    from app.routes.classes import bp as classes_bp
    from app.routes.schedules import bp as schedules_bp
    from app.routes.leaves import bp as leaves_bp
    from app.routes.notifications import bp as notifications_bp
    from app.routes.settings import bp as settings_bp
    from app.routes.stats import bp as stats_bp
    from app.routes.excel import bp as excel_bp
    
    # 注册所有蓝图，统一接口前缀
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(classes_bp, url_prefix="/api/classes")
    app.register_blueprint(schedules_bp, url_prefix="/api/schedules")
    app.register_blueprint(leaves_bp, url_prefix="/api/leaves")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(settings_bp, url_prefix="/api/settings")
    app.register_blueprint(stats_bp, url_prefix="/api/stats")
    app.register_blueprint(excel_bp, url_prefix="/api/excel")