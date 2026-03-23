from app.models.base import BaseModel
from app.utils.database import db

class PersonalSetting(BaseModel):
    __tablename__ = "personal_settings"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    notify_enabled = db.Column(db.Boolean, default=True)
    notify_before_class = db.Column(db.Integer, default=15)
    email_notify = db.Column(db.Boolean, default=False)
    theme = db.Column(db.String(20), default="light")
    
    # 双向绑定
    user = db.relationship("User", foreign_keys=[user_id], back_populates="personal_settings")