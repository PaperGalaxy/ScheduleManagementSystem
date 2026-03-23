from app.models.base import BaseModel
from app.utils.database import db
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    TEACHER = "teacher"
    PARENT = "parent"
    STUDENT = "student"

class User(BaseModel):
    __tablename__ = "users"
    
    # 基础信息
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    real_name = db.Column(db.String(50), nullable=False)
    role = db.Column(db.Enum(UserRole), nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True)
    
    # 通用联系
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    
    # 学生专属
    student_no = db.Column(db.String(50), index=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id", use_alter=True), nullable=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("users.id", use_alter=True), nullable=True)
    
    # 老师专属
    teacher_no = db.Column(db.String(50), index=True)
    school_name = db.Column(db.String(100))
    
    # 家长专属
    child_relation = db.Column(db.String(20))
    
    # --------------------------
    # 关系定义（统一用back_populates，彻底解决冲突）
    # --------------------------
    # 学生-班级
    class_info = db.relationship("Class", foreign_keys=[class_id], back_populates="students")
    # 学生-家长（自引用）
    parent = db.relationship("User", remote_side="User.id", foreign_keys=[parent_id], back_populates="children")
    children = db.relationship("User", back_populates="parent", foreign_keys="User.parent_id")
    # 老师-班级
    managed_classes = db.relationship("Class", back_populates="head_teacher", foreign_keys="Class.teacher_id")
    # 个人设置
    personal_settings = db.relationship("PersonalSetting", back_populates="user", uselist=False, cascade="all, delete-orphan")
    # 通知
    notifications = db.relationship("Notification", back_populates="receiver", cascade="all, delete-orphan")
    # 请假
    my_leaves = db.relationship("Leave", back_populates="applicant", foreign_keys="Leave.applicant_id", cascade="all, delete-orphan")
    approved_leaves = db.relationship("Leave", back_populates="approver", foreign_keys="Leave.approver_id", cascade="all, delete-orphan")