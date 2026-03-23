from flask import Blueprint, request, jsonify
from app.models.setting import PersonalSetting
from app.utils.database import get_db
from app.routes.auth import login_required

bp = Blueprint("setting", __name__)

@bp.route("", methods=["GET"])
@login_required
def get_my_setting():
    """获取我的个人设置"""
    user = request.current_user  # type: ignore
    db = get_db()
    
    setting = db.query(PersonalSetting).filter(PersonalSetting.user_id == user.id).first()
    if not setting:
        setting = PersonalSetting(user_id=user.id)
        db.add(setting)
        db.commit()
    
    return jsonify({
        "code": 200,
        "msg": "获取成功",
        "data": {
            "notify_enabled": setting.notify_enabled,
            "notify_before_class": setting.notify_before_class,
            "email_notify": setting.email_notify,
            "theme": setting.theme
        }
    }), 200

@bp.route("", methods=["PUT"])
@login_required
def update_my_setting():
    """修改我的个人设置"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    db = get_db()
    
    setting = db.query(PersonalSetting).filter(PersonalSetting.user_id == user.id).first()
    if not setting:
        setting = PersonalSetting(user_id=user.id)
        db.add(setting)
    
    # 更新字段
    if "notify_enabled" in data:
        setting.notify_enabled = data.get("notify_enabled")
    if "notify_before_class" in data:
        setting.notify_before_class = data.get("notify_before_class")
    if "email_notify" in data:
        setting.email_notify = data.get("email_notify")
    if "theme" in data:
        setting.theme = data.get("theme")
    
    db.commit()
    return jsonify({"code": 200, "msg": "设置修改成功"}), 200