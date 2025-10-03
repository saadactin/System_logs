from datetime import datetime, timedelta
from sqlalchemy import and_, or_, desc, func
from sqlalchemy.exc import SQLAlchemyError
from database import db
from database.models import EventLog, LogMetadata
import logging

logger = logging.getLogger(__name__)

class DatabaseOperations:
    """Database operations for Event Log management"""
    
    @staticmethod
    def create_tables():
        """Create all database tables"""
        try:
            db.create_all()
            logger.info("Database tables created successfully")
            return True
        except Exception as e:
            logger.error(f"Error creating database tables: {str(e)}")
            return False
    
    @staticmethod
    def insert_event_logs(event_logs):
        """
        Insert multiple event logs into the database
        
        Args:
            event_logs (list): List of event log dictionaries
            
        Returns:
            tuple: (success_count, error_count, errors)
        """
        success_count = 0
        error_count = 0
        errors = []
        
        try:
            for log_data in event_logs:
                try:
                    # Check if log already exists (prevent duplicates)
                    existing = EventLog.query.filter(
                        and_(
                            EventLog.log_type == log_data.get('log_type'),
                            EventLog.record_id == log_data.get('record_id'),
                            EventLog.timestamp == log_data.get('timestamp')
                        )
                    ).first()
                    
                    if existing:
                        continue  # Skip duplicate
                    
                    # Create new event log
                    event_log = EventLog(
                        log_type=log_data.get('log_type'),
                        event_id=log_data.get('event_id'),
                        level=log_data.get('level'),
                        source=log_data.get('source'),
                        message=log_data.get('message'),
                        timestamp=log_data.get('timestamp'),
                        computer_name=log_data.get('computer_name'),
                        record_id=log_data.get('record_id')
                    )
                    
                    db.session.add(event_log)
                    success_count += 1
                    
                except Exception as e:
                    error_count += 1
                    errors.append(f"Error inserting log: {str(e)}")
                    logger.error(f"Error inserting event log: {str(e)}")
            
            db.session.commit()
            logger.info(f"Successfully inserted {success_count} event logs")
            
        except Exception as e:
            db.session.rollback()
            error_count += len(event_logs)
            errors.append(f"Database commit error: {str(e)}")
            logger.error(f"Database commit error: {str(e)}")
        
        return success_count, error_count, errors
    
    @staticmethod
    def get_logs_paginated(page=1, per_page=50, filters=None):
        """
        Get paginated event logs with optional filters
        
        Args:
            page (int): Page number
            per_page (int): Items per page
            filters (dict): Optional filters
            
        Returns:
            dict: Paginated results with logs and metadata
        """
        try:
            query = EventLog.query
            
            # Apply filters
            if filters:
                if filters.get('log_type'):
                    query = query.filter(EventLog.log_type == filters['log_type'])
                
                if filters.get('level'):
                    query = query.filter(EventLog.level == filters['level'])
                
                if filters.get('source'):
                    query = query.filter(EventLog.source.ilike(f"%{filters['source']}%"))
                
                if filters.get('event_id'):
                    query = query.filter(EventLog.event_id == filters['event_id'])
                
                if filters.get('search'):
                    search_term = f"%{filters['search']}%"
                    query = query.filter(
                        or_(
                            EventLog.message.ilike(search_term),
                            EventLog.source.ilike(search_term)
                        )
                    )
                
                if filters.get('start_date'):
                    query = query.filter(EventLog.timestamp >= filters['start_date'])
                
                if filters.get('end_date'):
                    query = query.filter(EventLog.timestamp <= filters['end_date'])
            
            # Order by timestamp descending (newest first)
            query = query.order_by(desc(EventLog.timestamp))
            
            # Paginate
            pagination = query.paginate(
                page=page,
                per_page=per_page,
                error_out=False
            )
            
            return {
                'logs': [log.to_dict() for log in pagination.items],
                'total': pagination.total,
                'pages': pagination.pages,
                'current_page': page,
                'per_page': per_page,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev,
                'next_num': pagination.next_num,
                'prev_num': pagination.prev_num
            }
            
        except Exception as e:
            logger.error(f"Error getting paginated logs: {str(e)}")
            return {
                'logs': [],
                'total': 0,
                'pages': 0,
                'current_page': page,
                'per_page': per_page,
                'has_next': False,
                'has_prev': False,
                'next_num': None,
                'prev_num': None,
                'error': str(e)
            }
    
    @staticmethod
    def get_recent_logs(limit=100):
        """Get most recent logs for real-time display"""
        try:
            logs = EventLog.query.order_by(desc(EventLog.created_at)).limit(limit).all()
            return [log.to_dict() for log in logs]
        except Exception as e:
            logger.error(f"Error getting recent logs: {str(e)}")
            return []
    
    @staticmethod
    def get_log_statistics():
        """Get log statistics for dashboard"""
        try:
            # Total logs
            total_logs = EventLog.query.count()
            
            # Logs by type
            logs_by_type = db.session.query(
                EventLog.log_type,
                func.count(EventLog.id).label('count')
            ).group_by(EventLog.log_type).all()
            
            # Logs by level
            logs_by_level = db.session.query(
                EventLog.level,
                func.count(EventLog.id).label('count')
            ).group_by(EventLog.level).all()
            
            # Recent activity (last 24 hours)
            last_24h = datetime.utcnow() - timedelta(hours=24)
            recent_logs = EventLog.query.filter(EventLog.timestamp >= last_24h).count()
            
            # Error and warning counts (last 24 hours)
            error_warnings = EventLog.query.filter(
                and_(
                    EventLog.timestamp >= last_24h,
                    EventLog.level.in_(['Error', 'Critical', 'Warning'])
                )
            ).count()
            
            # Top sources (last 7 days)
            last_7d = datetime.utcnow() - timedelta(days=7)
            top_sources = db.session.query(
                EventLog.source,
                func.count(EventLog.id).label('count')
            ).filter(
                EventLog.timestamp >= last_7d
            ).group_by(EventLog.source).order_by(desc('count')).limit(10).all()
            
            return {
                'total_logs': total_logs,
                'logs_by_type': {log_type: count for log_type, count in logs_by_type},
                'logs_by_level': {level: count for level, count in logs_by_level},
                'recent_logs_24h': recent_logs,
                'error_warnings_24h': error_warnings,
                'top_sources': [{'source': source, 'count': count} for source, count in top_sources]
            }
            
        except Exception as e:
            logger.error(f"Error getting log statistics: {str(e)}")
            return {
                'total_logs': 0,
                'logs_by_type': {},
                'logs_by_level': {},
                'recent_logs_24h': 0,
                'error_warnings_24h': 0,
                'top_sources': [],
                'error': str(e)
            }
    
    @staticmethod
    def update_log_metadata(log_type, last_record_id, total_records, error_count=None, error_message=None):
        """Update metadata for log processing"""
        try:
            metadata = LogMetadata.query.filter_by(log_type=log_type).first()
            
            if not metadata:
                metadata = LogMetadata(log_type=log_type)
                db.session.add(metadata)
            
            metadata.last_record_id = last_record_id
            metadata.last_processed_at = datetime.utcnow()
            metadata.total_records = total_records
            
            if error_count is not None:
                metadata.error_count = error_count
            
            if error_message:
                metadata.last_error = error_message
            
            db.session.commit()
            logger.info(f"Updated metadata for {log_type}")
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating log metadata: {str(e)}")
    
    @staticmethod
    def get_log_metadata(log_type=None):
        """Get log processing metadata"""
        try:
            if log_type:
                metadata = LogMetadata.query.filter_by(log_type=log_type).first()
                return metadata.to_dict() if metadata else None
            else:
                metadata_list = LogMetadata.query.all()
                return [meta.to_dict() for meta in metadata_list]
                
        except Exception as e:
            logger.error(f"Error getting log metadata: {str(e)}")
            return None if log_type else []
    
    @staticmethod
    def cleanup_old_logs(days_to_keep=30):
        """Remove old logs to manage database size"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            deleted_count = EventLog.query.filter(EventLog.timestamp < cutoff_date).delete()
            db.session.commit()
            
            logger.info(f"Cleaned up {deleted_count} old logs (older than {days_to_keep} days)")
            return deleted_count
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error cleaning up old logs: {str(e)}")
            return 0