from flask import Blueprint, request, jsonify
from app.utils.database import get_db
from app.models.user import User, UserRole
from app.models.class_info import Class  # 补全Class模型导入
from app.models.leave import Leave, LeaveStatus
from app.models.class_schedule import ClassSchedule
from app.routes.auth import login_required, role_required, is_admin, is_class_teacher

bp = Blueprint("stats", __name__)

@bp.route("/overview", methods=["GET"])
@login_required
def get_overview_stats():
    """
    获取概览统计数据
    权限：所有登录用户
    """
    db = get_db()
    user = request.current_user  # type: ignore
    
    stats = {}
    
    if is_admin(user):
        # 管理员统计全校数据
        stats["total_students"] = db.query(User).filter(User.role == UserRole.STUDENT).count()
        stats["total_teachers"] = db.query(User).filter(User.role == UserRole.TEACHER).count()
        stats["total_classes"] = db.query(Class).count()
        stats["pending_leaves"] = db.query(Leave).filter(Leave.status == LeaveStatus.PENDING).count()
    elif user.role == UserRole.TEACHER:
        # 老师统计自己管理的班级数据
        managed_classes = list(user.managed_classes)
        class_ids = [c.id for c in managed_classes]
        # 统计班级学生总数
        total_students = 0
        for c in managed_classes:
            total_students += len(list(c.students))
        stats["total_students"] = total_students
        stats["my_classes"] = len(managed_classes)
        # 统计待审批请假
        stats["pending_leaves"] = db.query(Leave).filter(
            Leave.status == LeaveStatus.PENDING,
            Leave.applicant.has(User.class_id.in_(class_ids))
        ).count()
    elif user.role == UserRole.STUDENT:
        # 学生统计自己的数据
        stats["my_leaves_total"] = db.query(Leave).filter(Leave.applicant_id == user.id).count()
        stats["my_leaves_approved"] = db.query(Leave).filter(
            Leave.applicant_id == user.id,
            Leave.status == LeaveStatus.APPROVED
        ).count()
    elif user.role == UserRole.PARENT:
        # 家长统计孩子的数据
        children = list(user.children)
        stats["my_children"] = len(children)
        stats["children_leaves"] = db.query(Leave).filter(
            Leave.applicant_id.in_([child.id for child in children])
        ).count()
    
    return jsonify({"code": 200, "msg": "获取成功", "data": stats}), 200

@bp.route("/leaves-by-status", methods=["GET"])
@login_required
def get_leaves_by_status():
    """
    按状态统计请假数据（用于图表）
    权限：管理员/老师
    """
    db = get_db()
    user = request.current_user  # type: ignore
    
    # 权限校验
    if user.role != UserRole.ADMIN and user.role != UserRole.TEACHER:
        return jsonify({"code": 403, "msg": "权限不足"}), 403
    
    query = db.query(Leave)
    if user.role == UserRole.TEACHER:
        class_ids = [c.id for c in list(user.managed_classes)]
        student_ids = [s.id for c in list(user.managed_classes) for s in c.students]
        query = query.filter(Leave.applicant_id.in_(student_ids))
    
    # 统计
    pending = query.filter(Leave.status == LeaveStatus.PENDING).count()
    approved = query.filter(Leave.status == LeaveStatus.APPROVED).count()
    rejected = query.filter(Leave.status == LeaveStatus.REJECTED).count()
    
    return jsonify({
        "code": 200,
        "msg": "获取成功",
        "data": {
            "pending": pending,
            "approved": approved,
            "rejected": rejected
        }
    }), 200

@bp.route("/students-by-class", methods=["GET"])
@role_required([UserRole.ADMIN])
def get_students_by_class():
    """
    按班级统计学生人数（用于图表）
    权限：仅管理员
    """
    db = get_db()
    classes = db.query(Class).all()
    data = []
    for c in classes:
        students = list(c.students)
        data.append({
            "class_name": c.class_name,
            "student_count": len(students)
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": data}), 200