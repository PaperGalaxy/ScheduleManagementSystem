import pandas as pd
from io import BytesIO
from app.utils.database import get_db
from app.models.user import User, UserRole
from app.models.class_schedule import ClassSchedule, Weekday
from app.models.leave import Leave
from datetime import datetime
from werkzeug.security import generate_password_hash

def import_students_from_excel(file, class_id):
    """
    批量导入学生
    :param file: Excel文件对象
    :param class_id: 班级ID
    :return: 导入结果
    """
    try:
        df = pd.read_excel(file)
        db = get_db()
        imported_count = 0
        
        for _, row in df.iterrows():
            # 检查必填字段
            if pd.isna(row.get('username')) or pd.isna(row.get('password')) or pd.isna(row.get('real_name')):
                continue
            
            # 检查是否已存在
            existing = db.query(User).filter(User.username == str(row['username'])).first()
            if existing:
                continue
            
            # 创建学生用户
            student = User(
                username=str(row['username']),
                password=generate_password_hash(str(row['password'])),  # 加密密码
                real_name=str(row['real_name']),
                role=UserRole.STUDENT,
                student_no=str(row.get('student_no', '')) if not pd.isna(row.get('student_no')) else '',
                class_id=class_id,
                phone=str(row.get('phone', '')) if not pd.isna(row.get('phone')) else '',
                email=str(row.get('email', '')) if not pd.isna(row.get('email')) else ''
            )
            db.add(student)
            imported_count += 1
        
        db.commit()
        return {"success": True, "count": imported_count}
    except Exception as e:
        return {"success": False, "error": str(e)}

def import_class_schedule_from_excel(file, class_id):
    """
    批量导入班级课表
    :param file: Excel文件对象
    :param class_id: 班级ID
    :return: 导入结果
    """
    try:
        df = pd.read_excel(file)
        db = get_db()
        imported_count = 0
        
        # 星期映射
        weekday_map = {
            '周一': Weekday.MONDAY, '星期二': Weekday.MONDAY, 'Monday': Weekday.MONDAY,
            '周二': Weekday.TUESDAY, '星期三': Weekday.TUESDAY, 'Tuesday': Weekday.TUESDAY,
            '周三': Weekday.WEDNESDAY, '星期三': Weekday.WEDNESDAY, 'Wednesday': Weekday.WEDNESDAY,
            '周四': Weekday.THURSDAY, '星期四': Weekday.THURSDAY, 'Thursday': Weekday.THURSDAY,
            '周五': Weekday.FRIDAY, '星期五': Weekday.FRIDAY, 'Friday': Weekday.FRIDAY,
            '周六': Weekday.SATURDAY, '星期六': Weekday.SATURDAY, 'Saturday': Weekday.SATURDAY,
            '周日': Weekday.SUNDAY, '星期日': Weekday.SUNDAY, 'Sunday': Weekday.SUNDAY
        }
        
        for _, row in df.iterrows():
            # 检查必填字段
            if pd.isna(row.get('course_name')) or pd.isna(row.get('weekday')) or pd.isna(row.get('start_time')) or pd.isna(row.get('end_time')):
                continue
            
            # 解析星期
            weekday_str = str(row['weekday'])
            if weekday_str not in weekday_map:
                continue
            
            # 解析时间
            try:
                start_time = datetime.strptime(str(row['start_time']), '%H:%M').time()
                end_time = datetime.strptime(str(row['end_time']), '%H:%M').time()
            except:
                continue
            
            # 创建课表
            schedule = ClassSchedule(
                class_id=class_id,
                course_name=str(row['course_name']),
                weekday=weekday_map[weekday_str],
                start_time=start_time,
                end_time=end_time,
                classroom=str(row.get('classroom', '')) if not pd.isna(row.get('classroom')) else '',
                teacher_name=str(row.get('teacher_name', '')) if not pd.isna(row.get('teacher_name')) else ''
            )
            db.add(schedule)
            imported_count += 1
        
        db.commit()
        return {"success": True, "count": imported_count}
    except Exception as e:
        return {"success": False, "error": str(e)}

def export_students_to_excel(class_id):
    """
    导出学生列表到Excel
    :param class_id: 班级ID
    :return: Excel文件字节流
    """
    try:
        db = get_db()
        query = db.query(User).filter(User.role == UserRole.STUDENT)
        if class_id:
            query = query.filter(User.class_id == class_id)
        
        students = query.all()
        
        # 转换为DataFrame
        data = []
        for s in students:
            data.append({
                '账号': s.username,
                '姓名': s.real_name,
                '学号': s.student_no,
                '手机号': s.phone,
                '邮箱': s.email
            })
        
        df = pd.DataFrame(data)
        
        # 导出到Excel
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='学生列表')
        
        output.seek(0)
        return {"success": True, "data": output}
    except Exception as e:
        return {"success": False, "error": str(e)}

def export_leaves_to_excel():
    """
    导出请假记录到Excel
    :return: Excel文件字节流
    """
    try:
        db = get_db()
        leaves = db.query(Leave).all()
        
        # 转换为DataFrame
        data = []
        for l in leaves:
            status_map = {'pending': '待审批', 'approved': '已通过', 'rejected': '已驳回'}
            type_map = {'sick': '病假', 'personal': '事假', 'other': '其他'}
            data.append({
                '申请人': l.applicant.real_name,
                '请假类型': type_map.get(l.leave_type.value, l.leave_type.value),
                '开始日期': l.start_date.strftime('%Y-%m-%d'),
                '结束日期': l.end_date.strftime('%Y-%m-%d'),
                '请假原因': l.reason,
                '审批状态': status_map.get(l.status.value, l.status.value),
                '审批人': l.approver.real_name if l.approver else '',
                '申请时间': l.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        df = pd.DataFrame(data)
        
        # 导出到Excel
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='请假记录')
        
        output.seek(0)
        return {"success": True, "data": output}
    except Exception as e:
        return {"success": False, "error": str(e)}