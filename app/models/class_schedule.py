from app.models.base import BaseModel
from app.utils.database import db
from enum import Enum

class Weekday(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

class ClassSchedule(BaseModel):
    __tablename__ = "class_schedules"
    
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    course_name = db.Column(db.String(100), nullable=False)
    weekday = db.Column(db.Enum(Weekday), nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    classroom = db.Column(db.String(100))
    teacher_name = db.Column(db.String(50))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    
    # 双向绑定
    class_info = db.relationship("Class", foreign_keys=[class_id], back_populates="class_schedules")