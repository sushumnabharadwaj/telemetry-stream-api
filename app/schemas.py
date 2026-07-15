import html
import re
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

def sanitize_string(value: str) -> str:
    """
    Sanitize input string by escaping HTML characters and trimming whitespace.
    Prevents HTML/JS injection attacks, including javascript: protocols.
    """
    if not isinstance(value, str):
        raise ValueError("Field must be a string value")
    
    # Strip whitespace
    stripped = value.strip()
    
    # Sanitize case-insensitive javascript: urls to prevent javascript URI execution
    sanitized = re.sub(r"(?i)javascript\s*:", "javascript_blocked:", stripped)
    
    # Escape HTML tags and special chars to prevent script execution
    return html.escape(sanitized)

def sanitize_metadata(data: Any) -> Any:
    """
    Recursively sanitizes all keys and values in telemetry metadata.
    """
    if isinstance(data, str):
        return sanitize_string(data)
    elif isinstance(data, dict):
        return {sanitize_string(k): sanitize_metadata(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_metadata(item) for item in data]
    return data

class TelemetryCreate(BaseModel):
    """
    Strict validation schema for incoming telemetry logs.
    """
    timestamp: datetime = Field(
        ..., 
        description="ISO 8601 formatted datetime when the log event occurred."
    )
    service_name: str = Field(
        ..., 
        min_length=1, 
        max_length=100, 
        description="Identifier of the service emitting telemetry."
    )
    log_level: LogLevel = Field(
        ..., 
        description="Standard syslog levels: DEBUG, INFO, WARNING, ERROR, CRITICAL."
    )
    message: str = Field(
        ..., 
        min_length=1, 
        max_length=1000, 
        description="Main text body of the log."
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, 
        description="Structured key-value context supporting nested payloads."
    )

    @field_validator("service_name", "message", mode="before")
    @classmethod
    def sanitize_input_strings(cls, v: Any) -> Any:
        sanitized = sanitize_string(v)
        if not sanitized:
            raise ValueError("Value cannot be blank")
        return sanitized

    @field_validator("metadata", mode="before")
    @classmethod
    def sanitize_input_metadata(cls, v: Any) -> Any:
        if v is None:
            return {}
        if not isinstance(v, dict):
            raise ValueError("Metadata must be a JSON object (dictionary)")
        return sanitize_metadata(v)

class TelemetryResponse(BaseModel):
    """
    Schema for serialized database records returned to clients.
    """
    id: int
    timestamp: datetime
    service_name: str
    log_level: LogLevel
    message: str
    metadata_dict: Optional[Dict[str, Any]] = Field(alias="metadata_dict")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True
    }
