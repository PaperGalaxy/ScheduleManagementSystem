from flask import Blueprint, request, jsonify
from app.models.notification import Notification, NotificationType
from app.models.user import UserRole
from app.utils.database import get_db
from app.routes.auth import login_required, role_required, is_class_teacher, is_admin

bp = Blueprint("notification", __name__)

# --------------------------
# 通用接口
# --------------------------
@bp.route("", methods=["GET"])
@login_required
def get_notification_list():
    """获取我的通知列表"""
    user = request.current_user  # type: ignore
    db = get_db()
    
    # 筛选
    is_read_filter = request.args.get("is_read")
    query = db.query(Notification).filter(Notification.receiver_id == user.id)
    
    if is_read_filter is not None:
        query = query.filter(Notification.is_read == (is_read_filter == "true"))
    
    notifications = query.order_by(Notification.send_time.desc()).all()
    result = []
    for n in notifications:
        result.append({
            "id": n.id,
            "title": n.title,
            "content": n.content,
            "type": n.type.value,
            "is_read": n.is_read,
            "send_time": n.send_time.strftime("%Y-%m-%d %H:%M:%S")
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200

@bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    """标记通知为已读"""
    user = request.current_user  # type: ignore
    db = get_db()
    n = db.query(Notification).filter(Notification.id == notification_id).first()
    
    if not n:
        return jsonify({"code": 404, "msg": "通知不存在"}), 404
    if n.receiver_id != user.id:
        return jsonify({"code": 403, "msg": "只能操作自己的通知"}), 403
    
    n.is_read = True
    db.commit()
    return jsonify({"code": 200, "msg": "已标记为已读"}), 200

@bp.route("/read-all", methods=["POST"])
@login_required
def mark_all_notification_read():
    """一键标记所有通知为已读"""
    user = request.current_user  # type: ignore
    db = get_db()
    
    db.query(Notification).filter(
        Notification.receiver_id == user.id,
        Notification.is_read == False
    ).update({"is_read": True})
    db.commit()
    
    return jsonify({"code": 200, "msg": "所有通知已标记为已读"}), 200

# --------------------------
# 管理员/老师专属：发送通知
# --------------------------
@bp.route("/send", methods=["POST"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def send_notification():
    """发送通知（管理员/老师可用）"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["title", "content", "receiver_ids"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    db = get_db()
    receiver_ids = data.get("receiver_ids")
    notification_type = NotificationType(data.get("type", "system"))
    
    # 批量创建通知
    notifications = []
    for receiver_id in receiver_ids:
        notifications.append(Notification(
            receiver_id=receiver_id,
            title=data.get("title"),
            content=data.get("content"),
            type=notification_type
        ))
    
    db.add_all(notifications)
    db.commit()
    
    return jsonify({"code": 200, "msg": f"通知发送成功，共发送给{len(receiver_ids)}人"}), 200

@bp.route("/send-class", methods=["POST"])
@role_required([UserRole.TEACHER, UserRole.ADMIN])
def send_class_notification():
    """给整个班级发通知（班主任/管理员可用）"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["class_id", "title", "content"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    class_id = data.get("class_id")
    # 权限校验
    if not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只有该班班主任和管理员可以给班级发通知"}), 403
    
    db = get_db()
    # 获取班级所有学生
    from app.models.class_info import Class
    c = db.query(Class).filter(Class.id == class_id).first()
    if not c:
        return jsonify({"code": 404, "msg": "班级不存在"}), 404
    
    # 批量创建通知
    notifications = []
    for student in c.students:
        notifications.append(Notification(
            receiver_id=student.id,
            title=data.get("title"),
            content=data.get("content"),
            type=NotificationType.CLASS
        ))
    
    db.add_all(notifications)
    db.commit()
    
    return jsonify({"code": 200, "msg": f"班级通知发送成功，共发送给{len(c.students)}名学生"}), 200