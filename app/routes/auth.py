from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app.models.user import User, UserRole
from app.models.setting import PersonalSetting
from app.utils.database import get_db
from functools import wraps

# 给Flask Request添加类型提示，解决current_user未知的问题
from flask import Request
from typing import Optional
setattr(Request, "current_user", Optional[User])

bp = Blueprint("auth", __name__)

# --------------------------
# 登录校验装饰器
# --------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return jsonify({"code": 401, "msg": "请先登录"}), 401
        
        try:
            token_type, username = auth_header.split(" ")
            if token_type != "Bearer":
                raise Exception()
        except:
            return jsonify({"code": 401, "msg": "无效的认证信息"}), 401
        
        db = get_db()
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return jsonify({"code": 401, "msg": "用户不存在"}), 401
        if not user.is_active:
            return jsonify({"code": 403, "msg": "账号已被禁用"}), 403
        
        # 给request动态添加当前用户
        request.current_user = user  # type: ignore
        return f(*args, **kwargs)
    return decorated_function

# --------------------------
# 角色权限装饰器
# --------------------------
def role_required(allowed_roles: list):
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if request.current_user.role not in allowed_roles:  # type: ignore
                return jsonify({"code": 403, "msg": "权限不足，无法访问"}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --------------------------
# 工具函数：权限校验（导出给其他路由用）
# --------------------------
def is_admin(user):
    """判断是否是管理员"""
    return user.role == UserRole.ADMIN

def is_class_teacher(user, class_id):
    """判断是否是该班级的班主任"""
    managed_classes = list(user.managed_classes)
    return user.role == UserRole.TEACHER and any(c.id == class_id for c in managed_classes)

def is_child_parent(user, student_id):
    """判断是否是该学生的家长"""
    db = get_db()
    student = db.query(User).filter(User.id == student_id).first()
    return user.role == UserRole.PARENT and student and student.parent_id == user.id

# --------------------------
# 通用接口
# --------------------------
@bp.route("/test", methods=["GET"])
def test():
    """测试接口"""
    response = jsonify({
        "code": 200,
        "msg": "校园作息管理系统后端运行正常！",
        "data": None
    })
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    return response

@bp.route("/login", methods=["POST"])
def login():
    """通用登录接口"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")
    
    if not username or not password:
        return jsonify({"code": 400, "msg": "账号和密码不能为空"}), 400
    
    db = get_db()
    user = db.query(User).filter(User.username == username).first()
    
    if not user:
        return jsonify({"code": 401, "msg": "账号不存在"}), 401
    if not check_password_hash(user.password, password):
        return jsonify({"code": 401, "msg": "密码错误"}), 401
    
    return jsonify({
        "code": 200,
        "msg": f"登录成功，欢迎{user.real_name}",
        "data": {
            "token": user.username,
            "role": user.role.value,
            "user_info": {
                "id": user.id,
                "username": user.username,
                "real_name": user.real_name,
                "role": user.role.value
            }
        }
    }), 200

@bp.route("/info", methods=["GET"])
@login_required
def get_user_info():
    """获取当前登录用户的信息"""
    user = request.current_user  # type: ignore
    data = {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "role": user.role.value,
        "phone": user.phone,
        "email": user.email
    }
    
    # 不同角色返回专属信息
    if user.role == UserRole.STUDENT:
        data.update({
            "student_no": user.student_no,
            "class_id": user.class_id,
            "class_name": user.class_info.class_name if user.class_info else None,
            "grade": user.class_info.grade if user.class_info else None
        })
    elif user.role == UserRole.TEACHER:
        managed_classes = list(user.managed_classes)
        data.update({
            "teacher_no": user.teacher_no,
            "school_name": user.school_name,
            "managed_classes": [{"id": c.id, "class_name": c.class_name} for c in managed_classes]
        })
    elif user.role == UserRole.PARENT:
        children = list(user.children)
        data.update({
            "child_relation": user.child_relation,
            "children": [{"id": c.id, "real_name": c.real_name, "student_no": c.student_no} for c in children]
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": data}), 200

# --------------------------
# 管理员专属接口
# --------------------------
@bp.route("/admin/user/list", methods=["GET"])
@role_required([UserRole.ADMIN])
def admin_get_user_list():
    """管理员：获取所有用户列表"""
    db = get_db()
    role_filter = request.args.get("role")
    query = db.query(User)
    
    if role_filter:
        query = query.filter(User.role == role_filter)
    
    users = query.all()
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role.value,
            "is_active": user.is_active,
            "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    
    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200

@bp.route("/admin/user/create", methods=["POST"])
@role_required([UserRole.ADMIN])
def admin_create_user():
    """管理员：创建新用户"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400
    
    data = request.get_json()
    required_fields = ["username", "password", "real_name", "role"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400
    
    try:
        role = UserRole(data.get("role"))
    except:
        return jsonify({"code": 400, "msg": "无效的角色类型"}), 400
    
    db = get_db()
    if db.query(User).filter(User.username == data.get("username")).first():
        return jsonify({"code": 400, "msg": "该账号已存在"}), 400
    
    # 创建用户
    new_user = User(
        username=data.get("username"),
        password=generate_password_hash(data.get("password")),
        real_name=data.get("real_name"),
        role=role,
        phone=data.get("phone"),
        email=data.get("email")
    )
    
    # 角色专属字段
    if role == UserRole.STUDENT:
        new_user.student_no = data.get("student_no")
        new_user.class_id = data.get("class_id")
        new_user.parent_id = data.get("parent_id")
    elif role == UserRole.TEACHER:
        new_user.teacher_no = data.get("teacher_no")
        new_user.school_name = data.get("school_name")
    elif role == UserRole.PARENT:
        new_user.child_relation = data.get("child_relation")
    
    db.add(new_user)
    db.flush()
    
    # 自动创建个人设置
    new_setting = PersonalSetting(user_id=new_user.id)
    db.add(new_setting)
    db.commit()
    
    return jsonify({"code": 200, "msg": "用户创建成功", "data": {"user_id": new_user.id}}), 200