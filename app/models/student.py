from app.models.base import BaseModel
from app.utils.database import db

class Student(BaseModel):
    __tablename__ = "students"
    
    student_no = db.Column(db.String(20), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False)
    birthday = db.Column(db.Date)
    gender = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    
    user = db.relationship("User", back_populates="student_profile", foreign_keys=[user_id])
    class_info = db.relationship("Class", back_populates="students", foreign_keys=[class_id])
    settings = db.relationship("PersonalSetting", back_populates="student", uselist=False, cascade="all, delete-orphan")