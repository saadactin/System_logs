from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
import logging
import atexit
from services.event_log_service import WindowsEventLogService
from database.operations import DatabaseOperations

logger = logging.getLogger(__name__)

class SchedulerService:
    """Background scheduler service for periodic event log collection"""
    
    def __init__(self, app=None):
        self.scheduler = None
        self.event_log_service = WindowsEventLogService()
        self.db_ops = DatabaseOperations()
        self.is_running = False
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize scheduler with Flask app"""
        self.app = app
        
        # Get fetch interval from config
        fetch_interval = app.config.get('FETCH_INTERVAL_MINUTES', 5)
        
        # Initialize scheduler
        self.scheduler = BackgroundScheduler(
            timezone='UTC',
            job_defaults={
                'coalesce': True,
                'max_instances': 1,
                'misfire_grace_time': 300  # 5 minutes
            }
        )
        
        # Add the periodic job
        self.scheduler.add_job(
            func=self._fetch_and_store_logs,
            trigger=IntervalTrigger(minutes=fetch_interval),
            id='fetch_event_logs',
            name='Fetch Windows Event Logs',
            replace_existing=True
        )
        
        # Ensure scheduler shuts down when app exits
        atexit.register(self.shutdown)
        
        logger.info(f"Scheduler initialized with {fetch_interval} minute interval")
    
    def start(self):
        """Start the scheduler"""
        if not self.scheduler:
            logger.error("Scheduler not initialized")
            return False
        
        try:
            if not self.scheduler.running:
                self.scheduler.start()
                self.is_running = True
                logger.info("Background scheduler started")
                
                # Run initial fetch
                self._fetch_and_store_logs()
                
                return True
            else:
                logger.warning("Scheduler is already running")
                return True
                
        except Exception as e:
            logger.error(f"Error starting scheduler: {str(e)}")
            return False
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler and self.scheduler.running:
            try:
                self.scheduler.shutdown(wait=False)
                self.is_running = False
                logger.info("Background scheduler stopped")
                return True
            except Exception as e:
                logger.error(f"Error stopping scheduler: {str(e)}")
                return False
        return True
    
    def shutdown(self):
        """Shutdown the scheduler gracefully"""
        self.stop()
    
    def get_status(self):
        """Get scheduler status and job information"""
        if not self.scheduler:
            return {
                'running': False,
                'jobs': [],
                'error': 'Scheduler not initialized'
            }
        
        try:
            jobs = []
            for job in self.scheduler.get_jobs():
                jobs.append({
                    'id': job.id,
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger)
                })
            
            return {
                'running': self.scheduler.running,
                'jobs': jobs,
                'job_count': len(jobs)
            }
            
        except Exception as e:
            logger.error(f"Error getting scheduler status: {str(e)}")
            return {
                'running': False,
                'jobs': [],
                'error': str(e)
            }
    
    def run_job_now(self, job_id='fetch_event_logs'):
        """Manually trigger a job to run now"""
        if not self.scheduler:
            return False, "Scheduler not initialized"
        
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.modify(next_run_time=datetime.now())
                logger.info(f"Job {job_id} scheduled to run immediately")
                return True, f"Job {job_id} scheduled to run immediately"
            else:
                return False, f"Job {job_id} not found"
                
        except Exception as e:
            logger.error(f"Error running job {job_id}: {str(e)}")
            return False, str(e)
    
    def _fetch_and_store_logs(self):
        """
        Fetch event logs and store them in the database
        This is the main job function that runs periodically
        """
        try:
            with self.app.app_context():
                logger.info("Starting scheduled event log fetch")
                
                # Get last processed record IDs for incremental reading
                last_record_ids = {}
                for log_type in self.event_log_service.log_types:
                    metadata = self.db_ops.get_log_metadata(log_type)
                    if metadata and metadata['last_record_id']:
                        last_record_ids[log_type] = metadata['last_record_id']
                
                # Fetch events from all log types
                all_events = self.event_log_service.read_all_log_types(last_record_ids)
                
                total_new_events = 0
                total_errors = 0
                
                # Process events for each log type
                for log_type, events in all_events.items():
                    if not events:
                        logger.info(f"No new events found in {log_type} log")
                        continue
                    
                    # Store events in database
                    success_count, error_count, errors = self.db_ops.insert_event_logs(events)
                    
                    total_new_events += success_count
                    total_errors += error_count
                    
                    # Update metadata
                    if events:
                        last_record = max(events, key=lambda x: x.get('record_id', 0))
                        last_record_id = last_record.get('record_id')
                        
                        # Get current total for this log type
                        current_metadata = self.db_ops.get_log_metadata(log_type)
                        current_total = current_metadata['total_records'] if current_metadata else 0
                        new_total = current_total + success_count
                        
                        error_message = '; '.join(errors) if errors else None
                        
                        self.db_ops.update_log_metadata(
                            log_type=log_type,
                            last_record_id=last_record_id,
                            total_records=new_total,
                            error_count=error_count,
                            error_message=error_message
                        )
                    
                    logger.info(f"Processed {log_type}: {success_count} new events, {error_count} errors")
                
                logger.info(f"Scheduled fetch completed: {total_new_events} new events, {total_errors} total errors")
                
                # Optionally clean up old logs (run weekly)
                if datetime.now().weekday() == 0 and datetime.now().hour == 2:  # Monday at 2 AM
                    deleted_count = self.db_ops.cleanup_old_logs(days_to_keep=30)
                    logger.info(f"Cleaned up {deleted_count} old log entries")
                
        except Exception as e:
            logger.error(f"Error in scheduled event log fetch: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
    
    def test_event_log_access(self):
        """Test access to Windows Event Logs"""
        try:
            access_status = self.event_log_service.test_log_access()
            logger.info(f"Event log access test results: {access_status}")
            return access_status
        except Exception as e:
            logger.error(f"Error testing event log access: {str(e)}")
            return {}
    
    def get_log_info(self):
        """Get information about all log types"""
        try:
            log_info = {}
            for log_type in self.event_log_service.log_types:
                log_info[log_type] = self.event_log_service.get_log_info(log_type)
            return log_info
        except Exception as e:
            logger.error(f"Error getting log info: {str(e)}")
            return {}