from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class TelemetryLog(Base):
    """
    SQLAlchemy model representing a telemetry log entry in the database.
    """
    __tablename__ = "telemetry_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    service_name = Column(String(100), nullable=False, index=True)
    log_level = Column(String(20), nullable=False)
    message = Column(String(1000), nullable=False)
    metadata_dict = Column(JSON, nullable=True)

    def __repr__(self) -> str:
        return f"<TelemetryLog(id={self.id}, service_name={self.service_name}, log_level={self.log_level})>"
