from flask import Blueprint, request, jsonify, send_file
from app.utils.excel import (
    import_students_from_excel,
    import_class_schedule_from_excel,
    export_students_to_excel,
    export_leaves_to_excel
)
from app.routes.auth import login_required, role_required, is_admin, is_class_teacher
from app.models.user import UserRole
from datetime import datetime

bp = Blueprint("excel", __name__)

@bp.route("/import/students", methods=["POST"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def import_students():
    """
    批量导入学生
    权限：管理员/老师
    """
    if 'file' not in request.files:
        return jsonify({"code": 400, "msg": "请上传Excel文件"}), 400
    
    file = request.files['file']
    class_id = request.form.get('class_id', type=int)
    
    if not class_id:
        return jsonify({"code": 400, "msg": "请选择班级"}), 400
    
    # 权限校验
    user = request.current_user  # type: ignore
    if not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只能导入自己班级的学生"}), 403
    
    result = import_students_from_excel(file, class_id)
    
    if result["success"]:
        return jsonify({
            "code": 200,
            "msg": f"导入成功！共导入 {result['count']} 名学生",
            "data": {"count": result["count"]}
        }), 200
    else:
        return jsonify({"code": 400, "msg": f"导入失败：{result['error']}"}), 400

@bp.route("/import/schedule", methods=["POST"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def import_schedule():
    """
    批量导入班级课表
    权限：管理员/老师
    """
    if 'file' not in request.files:
        return jsonify({"code": 400, "msg": "请上传Excel文件"}), 400
    
    file = request.files['file']
    class_id = request.form.get('class_id', type=int)
    
    if not class_id:
        return jsonify({"code": 400, "msg": "请选择班级"}), 400
    
    # 权限校验
    user = request.current_user  # type: ignore
    if not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只能导入自己班级的课表"}), 403
    
    result = import_class_schedule_from_excel(file, class_id)
    
    if result["success"]:
        return jsonify({
            "code": 200,
            "msg": f"导入成功！共导入 {result['count']} 条课表",
            "data": {"count": result["count"]}
        }), 200
    else:
        return jsonify({"code": 400, "msg": f"导入失败：{result['error']}"}), 400

@bp.route("/export/students", methods=["GET"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def export_students():
    """
    导出学生列表
    权限：管理员/老师
    """
    class_id = request.args.get('class_id', type=int)
    
    # 权限校验
    user = request.current_user  # type: ignore
    if class_id and not is_admin(user) and not is_class_teacher(user, class_id):
        return jsonify({"code": 403, "msg": "只能导出自己班级的学生"}), 403
    
    result = export_students_to_excel(class_id)
    
    if result["success"]:
        filename = f"学生列表_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return send_file(
            result["data"],
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=filename
        )
    else:
        return jsonify({"code": 400, "msg": f"导出失败：{result['error']}"}), 400

@bp.route("/export/leaves", methods=["GET"])
@role_required([UserRole.ADMIN, UserRole.TEACHER])
def export_leaves():
    """
    导出请假记录
    权限：管理员/老师
    """
    result = export_leaves_to_excel()
    
    if result["success"]:
        filename = f"请假记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return send_file(
            result["data"],
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=filename
        )
    else:
        return jsonify({"code": 400, "msg": f"导出失败：{result['error']}"}), 400