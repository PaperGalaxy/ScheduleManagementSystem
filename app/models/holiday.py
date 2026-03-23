from app.models.base import BaseModel
from app.utils.database import db

class Holiday(BaseModel):
    __tablename__ = "holidays"
    
    holiday_name = db.Column(db.String(50), nullable=False)
    holiday_date = db.Column(db.Date, unique=True, nullable=False, index=True)
    is_holiday = db.Column(db.Boolean, default=True)
    description = db.Column(db.String(255))