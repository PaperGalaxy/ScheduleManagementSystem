from flask import Blueprint, request, jsonify
from datetime import datetime
from app.models.class_schedule import ClassSchedule, Weekday
from app.models.schedule import PersonalSchedule
from app.models.user import UserRole
from app.utils.database import get_db
# 导入工具函数
from app.routes.auth import login_required, role_required, is_class_teacher, is_admin, is_child_parent

bp = Blueprint("schedule", __name__)

# --------------------------
# 班级公共课表接口
# --------------------------
@bp.route("/class/<int:class_id>", methods=["GET"])
@login_required
def get_class_schedule(class_id):
    """获取班级公共课表"""
    db = get_db()
    user = request.current_user  # type: ignore
    
    # 权限校验
    if not is_admin(user) and not is_class_teacher(user, class_id):
        if user.role == UserRole.STUDENT and user.class_id != class_id:
            return jsonify({"code": 403, "msg": "权限不足"}), 403
        if user.role == UserRole.PARENT:
            children = list(user.children)
            if not any(child.class_id == class_id for child in children):
                return jsonify({"code": 403, "msg": "权限不足"}), 403
    
    # 按星期筛选
    weekday_filter = request.args.get("weekday")
    query = db.query(ClassSchedule).filter(ClassSchedule.class_id == class_id, ClassSchedule.is_active == True)
    
    if weekday_filter:
        try:
            query = query.filter(ClassSchedule.weekday == Weekday(weekday_filter))
        except:
            return jsonify({"code": 400, "msg": "无效的星期格式"}), 400
    
    schedules = query.order_by(ClassSchedule.weekday, ClassSchedule.start_time).all()
    result = []
    for s in schedules:
        result.append({
            "id": s.id,
            "course_name": s.course_name,
            "weekday": s.weekday.value,
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "classroom": s.classroom,
            "teacher_name": s.teacher_name,
            "start_date": s.start_date.strftime("%Y-%m-%d") if s.start_date else None,
            "end_date": s.end_date.strftime("%Y-%m-%d") if s.end_date else None
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200

@bp.route("/class", methods=["POST"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def add_class_schedule():
    """添加班级公共课表"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["class_id", "course_name", "weekday", "start_time", "end_time"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    # 权限校验
    class_id = data.get("class_id")
    if not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只有管理员和该班班主任可以添加课表"}), 403
    
    # 校验格式
    try:
        weekday = Weekday(data.get("weekday"))
        start_time = datetime.strptime(data.get("start_time"), "%H:%M").time()
        end_time = datetime.strptime(data.get("end_time"), "%H:%M").time()
    except Exception as e:
        return jsonify({"code": 400, "msg": "参数格式错误：星期请用monday/tuesday...，时间请用HH:MM格式"}), 400
    
    db = get_db()
    new_schedule = ClassSchedule(
        class_id=class_id,
        course_name=data.get("course_name"),
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
        classroom=data.get("classroom"),
        teacher_name=data.get("teacher_name")
    )
    
    if data.get("start_date"):
        new_schedule.start_date = datetime.strptime(data.get("start_date"), "%Y-%m-%d").date()
    if data.get("end_date"):
        new_schedule.end_date = datetime.strptime(data.get("end_date"), "%Y-%m-%d").date()
    
    db.add(new_schedule)
    db.commit()
    
    return jsonify({"code": 200, "msg": "班级课表添加成功", "data": {"schedule_id": new_schedule.id}}), 200

@bp.route("/class/<int:schedule_id>", methods=["PUT"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def update_class_schedule(schedule_id):
    """修改班级课表"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    db = get_db()
    s = db.query(ClassSchedule).filter(ClassSchedule.id == schedule_id).first()
    
    if not s:
        return jsonify({"code": 404, "msg": "课表不存在"}), 404
    
    if not is_admin(user) and not is_class_teacher(user, s.class_id):
        return jsonify({"code": 403, "msg": "只有管理员和该班班主任可以修改课表"}), 403
    
    data = request.get_json()
    if data.get("course_name"):
        s.course_name = data.get("course_name")
    if data.get("weekday"):
        try:
            s.weekday = Weekday(data.get("weekday"))
        except:
            return jsonify({"code": 400, "msg": "无效的星期格式"}), 400
    if data.get("start_time"):
        s.start_time = datetime.strptime(data.get("start_time"), "%H:%M").time()
    if data.get("end_time"):
        s.end_time = datetime.strptime(data.get("end_time"), "%H:%M").time()
    if "classroom" in data:
        s.classroom = data.get("classroom")
    if "teacher_name" in data:
        s.teacher_name = data.get("teacher_name")
    if data.get("start_date"):
        s.start_date = datetime.strptime(data.get("start_date"), "%Y-%m-%d").date()
    if data.get("end_date"):
        s.end_date = datetime.strptime(data.get("end_date"), "%Y-%m-%d").date()
    
    db.commit()
    return jsonify({"code": 200, "msg": "课表修改成功"}), 200

@bp.route("/class/<int:schedule_id>", methods=["DELETE"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def delete_class_schedule(schedule_id):
    """删除班级课表"""
    db = get_db()
    s = db.query(ClassSchedule).filter(ClassSchedule.id == schedule_id).first()
    
    if not s:
        return jsonify({"code": 404, "msg": "课表不存在"}), 404
    
    if not is_admin(request.current_user) and not is_class_teacher(request.current_user, s.class_id):
        return jsonify({"code": 403, "msg": "只有管理员和该班班主任可以删除课表"}), 403
    
    db.delete(s)
    db.commit()
    return jsonify({"code": 200, "msg": "课表删除成功"}), 200

# --------------------------
# 学生个人课表接口
# --------------------------
@bp.route("/personal", methods=["GET"])
@login_required
def get_personal_schedule():
    """获取个人课表"""
    user = request.current_user  # type: ignore
    db = get_db()
    
    if user.role == UserRole.STUDENT:
        user_ids = [user.id]
    elif user.role == UserRole.PARENT:
        children = list(user.children)
        user_ids = [child.id for child in children]
    else:
        return jsonify({"code": 403, "msg": "只有学生和家长可以查看个人课表"}), 403
    
    # 筛选
    weekday_filter = request.args.get("weekday")
    query = db.query(PersonalSchedule).filter(PersonalSchedule.user_id.in_(user_ids), PersonalSchedule.is_active == True)
    
    if weekday_filter:
        try:
            query = query.filter(PersonalSchedule.weekday == Weekday(weekday_filter))
        except:
            return jsonify({"code": 400, "msg": "无效的星期格式"}), 400
    
    schedules = query.order_by(PersonalSchedule.weekday, PersonalSchedule.start_time).all()
    result = []
    for s in schedules:
        result.append({
            "id": s.id,
            "user_id": s.user_id,
            "student_name": s.user.real_name,
            "title": s.title,
            "weekday": s.weekday.value,
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "location": s.location,
            "remark": s.remark
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200

@bp.route("/personal", methods=["POST"])
@role_required([UserRole.STUDENT])
def add_personal_schedule():
    """添加个人课表/日程"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["title", "weekday", "start_time", "end_time"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    # 格式校验
    try:
        weekday = Weekday(data.get("weekday"))
        start_time = datetime.strptime(data.get("start_time"), "%H:%M").time()
        end_time = datetime.strptime(data.get("end_time"), "%H:%M").time()
    except:
        return jsonify({"code": 400, "msg": "参数格式错误：星期请用monday/tuesday...，时间请用HH:MM格式"}), 400
    
    db = get_db()
    new_schedule = PersonalSchedule(
        user_id=user.id,
        title=data.get("title"),
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
        location=data.get("location"),
        remark=data.get("remark")
    )
    db.add(new_schedule)
    db.commit()
    
    return jsonify({"code": 200, "msg": "个人日程添加成功", "data": {"schedule_id": new_schedule.id}}), 200

@bp.route("/personal/<int:schedule_id>", methods=["PUT"])
@role_required([UserRole.STUDENT])
def update_personal_schedule(schedule_id):
    """修改个人日程"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    db = get_db()
    s = db.query(PersonalSchedule).filter(PersonalSchedule.id == schedule_id).first()
    
    if not s:
        return jsonify({"code": 404, "msg": "日程不存在"}), 404
    if s.user_id != user.id:
        return jsonify({"code": 403, "msg": "只能修改自己的日程"}), 403
    
    data = request.get_json()
    if data.get("title"):
        s.title = data.get("title")
    if data.get("weekday"):
        try:
            s.weekday = Weekday(data.get("weekday"))
        except:
            return jsonify({"code": 400, "msg": "无效的星期格式"}), 400
    if data.get("start_time"):
        s.start_time = datetime.strptime(data.get("start_time"), "%H:%M").time()
    if data.get("end_time"):
        s.end_time = datetime.strptime(data.get("end_time"), "%H:%M").time()
    if "location" in data:
        s.location = data.get("location")
    if "remark" in data:
        s.remark = data.get("remark")
    
    db.commit()
    return jsonify({"code": 200, "msg": "日程修改成功"}), 200

@bp.route("/personal/<int:schedule_id>", methods=["DELETE"])
@role_required([UserRole.STUDENT])
def delete_personal_schedule(schedule_id):
    """删除个人日程"""
    db = get_db()
    s = db.query(PersonalSchedule).filter(PersonalSchedule.id == schedule_id).first()
    
    if not s:
        return jsonify({"code": 404, "msg": "日程不存在"}), 404
    if s.user_id != request.current_user.id:
        return jsonify({"code": 403, "msg": "只能删除自己的日程"}), 403
    
    db.delete(s)
    db.commit()
    return jsonify({"code": 200, "msg": "日程删除成功"}), 200