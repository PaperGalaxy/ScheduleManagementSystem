import os
import sys
from datetime import date, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from app.utils.database import db, init_db
from app.models import (
    User, UserRole, Class, ClassSchedule, Weekday,
    PersonalSchedule, Leave, LeaveStatus, LeaveType,
    Notification, NotificationType, PersonalSetting
)
from flask import Flask

load_dotenv()

def create_app():
    app = Flask(__name__)
    init_db(app)
    return app

def init_database():
    app = create_app()
    
    with app.app_context():
        # 清理旧表
        db.drop_all()
        print("🗑️  旧表已清理")
        
        # 创建所有表
        db.create_all()
        print("✅ 所有数据表创建完成")
        
        if User.query.first():
            print("ℹ️  数据库已有数据，跳过初始化")
            return
        
        # --------------------------
        # 1. 创建4角色测试账号
        # --------------------------
        test_users = [
            # 超级管理员
            User(
                username="admin",
                password=generate_password_hash("admin123"),
                real_name="系统管理员",
                role=UserRole.ADMIN,
                phone="13800000000",
                email="admin@school.com"
            ),
            # 老师（班主任）
            User(
                username="teacher01",
                password=generate_password_hash("teacher123"),
                real_name="张老师",
                role=UserRole.TEACHER,
                teacher_no="T2024001",
                school_name="上海市第一中学",
                phone="13800000001",
                email="zhang@school.com"
            ),
            # 家长
            User(
                username="parent01",
                password=generate_password_hash("parent123"),
                real_name="小明爸爸",
                role=UserRole.PARENT,
                child_relation="父亲",
                phone="13800000002",
                email="xiaoming_parent@school.com"
            ),
            # 学生
            User(
                username="student01",
                password=generate_password_hash("student123"),
                real_name="小明",
                role=UserRole.STUDENT,
                student_no="S2024001",
                phone="13800000003",
                email="xiaoming@school.com"
            )
        ]
        db.session.add_all(test_users)
        db.session.flush()
        print("✅ 4角色测试账号创建完成")
        
        # --------------------------
        # 2. 创建测试班级
        # --------------------------
        test_class = Class(
            class_name="高一(1)班",
            grade="高一",
            school_name="上海市第一中学",
            teacher_id=test_users[1].id
        )
        db.session.add(test_class)
        db.session.flush()
        print("✅ 测试班级创建完成")
        
        # 绑定学生到班级，绑定家长到学生
        test_users[3].class_id = test_class.id
        test_users[3].parent_id = test_users[2].id
        db.session.commit()
        
        # --------------------------
        # 3. 给所有用户创建个人设置
        # --------------------------
        for user in test_users:
            setting = PersonalSetting(user_id=user.id)
            db.session.add(setting)
        db.session.commit()
        print("✅ 个人设置创建完成")
        
        # --------------------------
        # 4. 创建班级公共课表
        # --------------------------
        class_courses = [
            ClassSchedule(
                class_id=test_class.id,
                course_name="语文",
                weekday=Weekday.MONDAY,
                start_time=time(8, 0),
                end_time=time(8, 45),
                classroom="教学楼101",
                teacher_name="李老师",
                start_date=date(2024, 9, 1),
                end_date=date(2025, 1, 15)
            ),
            ClassSchedule(
                class_id=test_class.id,
                course_name="数学",
                weekday=Weekday.MONDAY,
                start_time=time(9, 0),
                end_time=time(9, 45),
                classroom="教学楼101",
                teacher_name="张老师",
                start_date=date(2024, 9, 1),
                end_date=date(2025, 1, 15)
            )
        ]
        db.session.add_all(class_courses)
        db.session.commit()
        print("✅ 班级公共课表创建完成")
        
        # --------------------------
        # 5. 创建学生私人课表
        # --------------------------
        student_course = PersonalSchedule(
            user_id=test_users[3].id,
            title="钢琴课",
            weekday=Weekday.SATURDAY,
            start_time=time(14, 0),
            end_time=time(15, 30),
            location="青少年活动中心",
            remark="每周六钢琴课"
        )
        db.session.add(student_course)
        db.session.commit()
        print("✅ 学生私人课表创建完成")
        
        # --------------------------
        # 6. 创建测试请假申请
        # --------------------------
        test_leave = Leave(
            applicant_id=test_users[3].id,
            leave_type=LeaveType.SICK,
            start_date=date(2024, 9, 10),
            end_date=date(2024, 9, 11),
            reason="感冒发烧，需要请假休息"
        )
        db.session.add(test_leave)
        db.session.commit()
        print("✅ 测试请假申请创建完成")
        
        # --------------------------
        # 7. 创建欢迎通知
        # --------------------------
        for user in test_users:
            notification = Notification(
                receiver_id=user.id,
                title="欢迎使用校园作息管理系统",
                content=f"欢迎{user.real_name}！您的角色是{user.role.value}。",
                type=NotificationType.SYSTEM
            )
            db.session.add(notification)
        db.session.commit()
        print("✅ 欢迎通知创建完成")
        
        # --------------------------
        # 输出测试账号信息
        # --------------------------
        print("\n" + "="*60)
        print("🎉 数据库初始化完成！4角色权限体系搭建成功")
        print("="*60)
        print("📋 测试账号大全（账号/密码）：")
        print("   1. 超级管理员：admin / admin123")
        print("   2. 班主任老师：teacher01 / teacher123")
        print("   3. 学生家长：parent01 / parent123")
        print("   4. 学生：student01 / student123")
        print("="*60)

if __name__ == "__main__":
    init_database()
    print("\n✅ 所有操作完成！")