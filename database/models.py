from datetime import datetime
from database import db
from sqlalchemy import Index

class EventLog(db.Model):
    """Event Log model for storing Windows Event Log entries"""
    
    __tablename__ = 'event_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    log_type = db.Column(db.String(50), nullable=False, index=True)  # System, Application, Security
    event_id = db.Column(db.Integer, nullable=False, index=True)      # Windows Event ID
    level = db.Column(db.String(20), nullable=False, index=True)      # Information, Warning, Error, Critical
    source = db.Column(db.String(255), nullable=False, index=True)    # Event source
    message = db.Column(db.Text, nullable=False)                      # Full event message
    timestamp = db.Column(db.DateTime, nullable=False, index=True)    # Event timestamp
    computer_name = db.Column(db.String(255), nullable=False)         # Computer name
    record_id = db.Column(db.BigInteger, nullable=True, index=True)   # Windows record ID
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    # Composite indexes for better query performance
    __table_args__ = (
        Index('idx_log_type_timestamp', 'log_type', 'timestamp'),
        Index('idx_level_timestamp', 'level', 'timestamp'),
        Index('idx_source_timestamp', 'source', 'timestamp'),
        Index('idx_event_id_timestamp', 'event_id', 'timestamp'),
        Index('idx_log_type_record_id', 'log_type', 'record_id'),
    )
    
    def __repr__(self):
        return f'<EventLog {self.id}: {self.log_type} - {self.level} - {self.event_id}>'
    
    def to_dict(self):
        """Convert EventLog instance to dictionary"""
        return {
            'id': self.id,
            'log_type': self.log_type,
            'event_id': self.event_id,
            'level': self.level,
            'source': self.source,
            'message': self.message,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'computer_name': self.computer_name,
            'record_id': self.record_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @staticmethod
    def get_level_priority(level):
        """Get priority order for log levels"""
        priority_map = {
            'Critical': 4,
            'Error': 3,
            'Warning': 2,
            'Information': 1,
            'Verbose': 0
        }
        return priority_map.get(level, 0)

class LogMetadata(db.Model):
    """Metadata for tracking log processing state"""
    
    __tablename__ = 'log_metadata'
    
    id = db.Column(db.Integer, primary_key=True)
    log_type = db.Column(db.String(50), unique=True, nullable=False)  # System, Application, Security
    last_record_id = db.Column(db.BigInteger, nullable=True)          # Last processed record ID
    last_processed_at = db.Column(db.DateTime, nullable=True)         # Last processing timestamp
    total_records = db.Column(db.Integer, default=0)                  # Total records processed
    error_count = db.Column(db.Integer, default=0)                    # Error count
    last_error = db.Column(db.Text, nullable=True)                    # Last error message
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<LogMetadata {self.log_type}: {self.total_records} records>'
    
    def to_dict(self):
        """Convert LogMetadata instance to dictionary"""
        return {
            'id': self.id,
            'log_type': self.log_type,
            'last_record_id': self.last_record_id,
            'last_processed_at': self.last_processed_at.isoformat() if self.last_processed_at else None,
            'total_records': self.total_records,
            'error_count': self.error_count,
            'last_error': self.last_error,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }