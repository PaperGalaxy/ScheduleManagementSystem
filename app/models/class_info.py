from app.models.base import BaseModel
from app.utils.database import db

class Class(BaseModel):
    __tablename__ = "classes"
    
    class_name = db.Column(db.String(50), nullable=False)
    grade = db.Column(db.String(20), nullable=False, index=True)
    school_name = db.Column(db.String(100))
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id", use_alter=True), nullable=True)
    
    # 双向绑定，和User模型对应
    head_teacher = db.relationship("User", foreign_keys=[teacher_id], back_populates="managed_classes")
    students = db.relationship("User", back_populates="class_info", foreign_keys="User.class_id")
    class_schedules = db.relationship("ClassSchedule", back_populates="class_info", cascade="all, delete-orphan")