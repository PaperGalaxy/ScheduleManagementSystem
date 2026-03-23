from app.models.base import BaseModel
from app.utils.database import db
from enum import Enum

class NotificationType(str, Enum):
    SYSTEM = "system"
    CLASS = "class"
    LEAVE = "leave"
    PARENT = "parent"

class Notification(BaseModel):
    __tablename__ = "notifications"
    
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    type = db.Column(db.Enum(NotificationType), nullable=False, default=NotificationType.SYSTEM)
    send_time = db.Column(db.DateTime, default=db.func.now())
    is_read = db.Column(db.Boolean, default=False, index=True)
    
    # 双向绑定
    receiver = db.relationship("User", foreign_keys=[receiver_id], back_populates="notifications")