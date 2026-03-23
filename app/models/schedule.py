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

class PersonalSchedule(BaseModel):
    __tablename__ = "personal_schedules"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    weekday = db.Column(db.Enum(Weekday), nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    location = db.Column(db.String(255))
    remark = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    
    # 双向绑定
    user = db.relationship("User", foreign_keys=[user_id], backref="personal_schedules")