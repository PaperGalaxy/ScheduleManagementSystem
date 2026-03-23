from flask import Blueprint, request, jsonify
from datetime import datetime
from app.models.leave import Leave, LeaveStatus, LeaveType
from app.models.user import UserRole
from app.utils.database import get_db
from app.routes.auth import login_required, role_required, is_class_teacher, is_admin, is_child_parent

bp = Blueprint("leave", __name__)

# --------------------------
# 通用查询接口
# --------------------------
@bp.route("", methods=["GET"])
@login_required
def get_leave_list():
    """获取请假列表（根据不同角色过滤）"""
    db = get_db()
    user = request.current_user  # type: ignore
    query = db.query(Leave)

    # 权限过滤
    if user.role == UserRole.STUDENT:
        query = query.filter(Leave.applicant_id == user.id)
    elif user.role == UserRole.PARENT:
        children = list(user.children)
        child_ids = [child.id for child in children]
        query = query.filter(Leave.applicant_id.in_(child_ids))
    elif user.role == UserRole.TEACHER:
        # 获取所管理班级的所有学生ID
        managed_classes = list(user.managed_classes)
        student_ids = [s.id for c in managed_classes for s in c.students]
        # 只显示学生的请假，并确保不包含老师自己（增强安全）
        query = query.filter(
            Leave.applicant_id.in_(student_ids),
            Leave.applicant_id != user.id
        )
    # 管理员默认看到所有请假（包括自己的，但管理员不应有请假）

    # 状态筛选
    status_filter = request.args.get("status")
    if status_filter:
        try:
            query = query.filter(Leave.status == LeaveStatus(status_filter))
        except:
            return jsonify({"code": 400, "msg": "无效的状态格式"}), 400

    leaves = query.order_by(Leave.created_at.desc()).all()
    result = []
    for l in leaves:
        result.append({
            "id": l.id,
            "applicant_name": l.applicant.real_name,
            "student_no": l.applicant.student_no,
            "class_name": l.applicant.class_info.class_name if l.applicant.class_info else None,
            "leave_type": l.leave_type.value,
            "start_date": l.start_date.strftime("%Y-%m-%d"),
            "end_date": l.end_date.strftime("%Y-%m-%d"),
            "reason": l.reason,
            "status": l.status.value,
            "approver_name": l.approver.real_name if l.approver else None,
            "approve_remark": l.approve_remark,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })

    return jsonify({"code": 200, "msg": "获取成功", "data": result}), 200


@bp.route("/<int:leave_id>", methods=["GET"])
@login_required
def get_leave_detail(leave_id):
    """获取请假详情"""
    db = get_db()
    l = db.query(Leave).filter(Leave.id == leave_id).first()

    if not l:
        return jsonify({"code": 404, "msg": "请假记录不存在"}), 404

    # 权限校验
    user = request.current_user  # type: ignore
    if not is_admin(user):
        if user.role == UserRole.STUDENT and l.applicant_id != user.id:
            return jsonify({"code": 403, "msg": "权限不足"}), 403
        if user.role == UserRole.PARENT and not is_child_parent(user, l.applicant_id):
            return jsonify({"code": 403, "msg": "权限不足"}), 403
        if user.role == UserRole.TEACHER and not is_class_teacher(user, l.applicant.class_id):
            return jsonify({"code": 403, "msg": "权限不足"}), 403

    return jsonify({
        "code": 200,
        "msg": "获取成功",
        "data": {
            "id": l.id,
            "applicant_id": l.applicant_id,
            "applicant_name": l.applicant.real_name,
            "student_no": l.applicant.student_no,
            "class_name": l.applicant.class_info.class_name if l.applicant.class_info else None,
            "leave_type": l.leave_type.value,
            "start_date": l.start_date.strftime("%Y-%m-%d"),
            "end_date": l.end_date.strftime("%Y-%m-%d"),
            "reason": l.reason,
            "status": l.status.value,
            "approver_id": l.approver_id,
            "approver_name": l.approver.real_name if l.approver else None,
            "approve_remark": l.approve_remark,
            "approve_time": l.approve_time.strftime("%Y-%m-%d %H:%M:%S") if l.approve_time else None,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    }), 200


# --------------------------
# 学生专属：请假申请
# --------------------------
@bp.route("", methods=["POST"])
@role_required([UserRole.STUDENT])
def create_leave_apply():
    """学生提交请假申请"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400

    user = request.current_user  # type: ignore
    data = request.get_json()
    required_fields = ["leave_type", "start_date", "end_date", "reason"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"code": 400, "msg": f"{field}为必填项"}), 400

    # 格式校验
    try:
        leave_type = LeaveType(data.get("leave_type"))
        start_date = datetime.strptime(data.get("start_date"), "%Y-%m-%d").date()
        end_date = datetime.strptime(data.get("end_date"), "%Y-%m-%d").date()
    except:
        return jsonify({"code": 400, "msg": "参数格式错误：日期请用YYYY-MM-DD格式"}), 400

    if start_date > end_date:
        return jsonify({"code": 400, "msg": "开始日期不能晚于结束日期"}), 400

    db = get_db()
    new_leave = Leave(
        applicant_id=user.id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        reason=data.get("reason")
    )
    db.add(new_leave)
    db.commit()

    return jsonify({"code": 200, "msg": "请假申请提交成功", "data": {"leave_id": new_leave.id}}), 200


# --------------------------
# 老师/管理员专属：请假审批
# --------------------------
@bp.route("/<int:leave_id>/approve", methods=["POST"])
@role_required([UserRole.TEACHER, UserRole.ADMIN])
def approve_leave(leave_id):
    """审批请假申请"""
    if not request.is_json:
        return jsonify({"code": 400, "msg": "请传入JSON格式的参数"}), 400

    user = request.current_user  # type: ignore
    data = request.get_json()
    status = data.get("status")
    approve_remark = data.get("approve_remark", "")

    if status not in ["approved", "rejected"]:
        return jsonify({"code": 400, "msg": "审批状态只能是approved（通过）或rejected（驳回）"}), 400

    db = get_db()
    l = db.query(Leave).filter(Leave.id == leave_id).first()

    if not l:
        return jsonify({"code": 404, "msg": "请假记录不存在"}), 404
    if l.status != LeaveStatus.PENDING:
        return jsonify({"code": 400, "msg": "该请假申请已审批，无法重复操作"}), 400

    # 权限校验
    if not is_admin(user) and not is_class_teacher(user, l.applicant.class_id):
        return jsonify({"code": 403, "msg": "只有该学生的班主任和管理员可以审批"}), 403

    # 更新审批信息
    l.status = LeaveStatus(status)
    l.approver_id = user.id
    l.approve_time = datetime.now()
    l.approve_remark = approve_remark
    db.commit()

    return jsonify({"code": 200, "msg": f"请假申请已{status == 'approved' and '通过' or '驳回'}"}), 200


# --------------------------
# 学生专属：撤销申请
# --------------------------
@bp.route("/<int:leave_id>/cancel", methods=["POST"])
@role_required([UserRole.STUDENT])
def cancel_leave_apply(leave_id):
    """撤销待审批的请假申请"""
    db = get_db()
    l = db.query(Leave).filter(Leave.id == leave_id).first()

    if not l:
        return jsonify({"code": 404, "msg": "请假记录不存在"}), 404
    if l.applicant_id != request.current_user.id:
        return jsonify({"code": 403, "msg": "只能撤销自己的申请"}), 403
    if l.status != LeaveStatus.PENDING:
        return jsonify({"code": 400, "msg": "只能撤销待审批的申请"}), 400

    db.delete(l)
    db.commit()
    return jsonify({"code": 200, "msg": "请假申请已撤销"}), 200