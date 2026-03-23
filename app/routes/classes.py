from flask import Blueprint, request, jsonify
from app.models.class_info import Class
from app.models.user import UserRole
from app.utils.database import get_db
from app.routes.auth import login_required, role_required, is_class_teacher, is_admin

bp = Blueprint("class", __name__)

# --------------------------
# 通用查询接口
# --------------------------
@bp.route("", methods=["GET"])
@login_required
def get_class_list():
    """获取班级列表"""
    db = get_db()
    user = request.current_user  # type: ignore
    
    # 转成list解决Pylance类型报错
    if is_admin(user):
        classes = db.query(Class).all()
    elif user.role == UserRole.TEACHER:
        classes = list(user.managed_classes)
    elif user.role == UserRole.STUDENT:
        classes = [user.class_info] if user.class_info else []
    else:
        classes = []
        children = list(user.children)
        for child in children:
            if child.class_info and child.class_info not in classes:
                classes.append(child.class_info)
    
    result = []
    for c in classes:
        if not c:
            continue
        students = list(c.students)
        result.append({
            "id": c.id,
            "class_name": c.class_name,
            "grade": c.grade,
            "school_name": c.school_name,
            "head_teacher_name": c.head_teacher.real_name if c.head_teacher else "未分配",
            "student_count": len(students)
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200

@bp.route("/<int:class_id>", methods=["GET"])
@login_required
def get_class_detail(class_id):
    """获取班级详情"""
    db = get_db()
    user = request.current_user  # type: ignore
    c = db.query(Class).filter(Class.id == class_id).first()
    
    if not c:
        return jsonify({"code": 404, "msg": "班级不存在"}), 404
    
    # 权限校验
    if not is_admin(user) and not is_class_teacher(user, class_id):
        if user.role == UserRole.STUDENT and user.class_id != class_id:
            return jsonify({"code": 403, "msg": "权限不足"}), 403
        if user.role == UserRole.PARENT:
            children = list(user.children)
            if not any(child.class_id == class_id for child in children):
                return jsonify({"code": 403, "msg": "权限不足"}), 403
    
    students = list(c.students)
    return jsonify({
        "code": 200,
        "msg": "获取成功",
        "data": {
            "id": c.id,
            "class_name": c.class_name,
            "grade": c.grade,
            "school_name": c.school_name,
            "teacher_id": c.teacher_id,
            "head_teacher_name": c.head_teacher.real_name if c.head_teacher else "未分配",
            "student_count": len(students),
            "students": [
                {"id": s.id, "real_name": s.real_name, "student_no": s.student_no}
                for s in students
            ]
        }
    }), 200

# --------------------------
# 管理员/老师专属接口
# --------------------------
@bp.route("", methods=["POST"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def create_class():
    """创建班级"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["class_name", "grade"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    db = get_db()
    new_class = Class(
        class_name=data.get("class_name"),
        grade=data.get("grade"),
        school_name=data.get("school_name", user.school_name if user.role == UserRole.TEACHER else ""),
        teacher_id=data.get("teacher_id", user.id if user.role == UserRole.TEACHER else None)
    )
    db.add(new_class)
    db.commit()
    
    return jsonify({"code": 200, "msg": "班级创建成功", "data": {"class_id": new_class.id}}), 200

@bp.route("/<int:class_id>", methods=["PUT"])
@login_required
def update_class(class_id):
    """修改班级信息"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    user = request.current_user  # type: ignore
    db = get_db()
    c = db.query(Class).filter(Class.id == class_id).first()
    
    if not c:
        return jsonify({"code": 404, "msg": "班级不存在"}), 404
    
    if not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只有管理员和该班班主任可以修改班级信息"}), 403
    
    data = request.get_json()
    if data.get("class_name"):
        c.class_name = data.get("class_name")
    if data.get("grade"):
        c.grade = data.get("grade")
    if data.get("school_name"):
        c.school_name = data.get("school_name")
    if "teacher_id" in data:
        c.teacher_id = data.get("teacher_id")
    
    db.commit()
    return jsonify({"code": 200, "msg": "班级信息修改成功"}), 200

@bp.route("/<int:class_id>", methods=["DELETE"])
@role_required([UserRole.ADMIN])
def delete_class(class_id):
    """删除班级"""
    db = get_db()
    c = db.query(Class).filter(Class.id == class_id).first()
    
    if not c:
        return jsonify({"code": 404, "msg": "班级不存在"}), 404
    
    students = list(c.students)
    if len(students) > 0:
        return jsonify({"code": 400, "msg": "该班级下有学生，无法删除"}), 400
    
    db.delete(c)
    db.commit()
    return jsonify({"code": 200, "msg": "班级删除成功"}), 200