from app.models.base import BaseModel
from app.utils.database import db
from enum import Enum

class LeaveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class LeaveType(str, Enum):
    SICK = "sick"
    PERSONAL = "personal"
    OTHER = "other"

class Leave(BaseModel):
    __tablename__ = "leaves"
    
    applicant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    leave_type = db.Column(db.Enum(LeaveType), nullable=False, default=LeaveType.OTHER)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(LeaveStatus), nullable=False, default=LeaveStatus.PENDING, index=True)
    approver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    approve_time = db.Column(db.DateTime, nullable=True)
    approve_remark = db.Column(db.Text, nullable=True)
    
    # 双向绑定
    applicant = db.relationship("User", foreign_keys=[applicant_id], back_populates="my_leaves")
    approver = db.relationship("User", foreign_keys=[approver_id], back_populates="approved_leaves")