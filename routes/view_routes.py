from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, timedelta
from database.operations import DatabaseOperations
import logging

logger = logging.getLogger(__name__)

# Create view blueprint
view_bp = Blueprint('views', __name__)

# Initialize database operations
db_ops = DatabaseOperations()

@view_bp.route('/')
def dashboard():
    """Dashboard with overview statistics"""
    try:
        # Get statistics for dashboard
        stats = db_ops.get_log_statistics()
        
        # Get recent logs for quick preview
        recent_logs = db_ops.get_recent_logs(limit=10)
        
        # Get log metadata
        metadata = db_ops.get_log_metadata()
        
        return render_template('index.html', 
                             stats=stats, 
                             recent_logs=recent_logs,
                             metadata=metadata)
    
    except Exception as e:
        logger.error(f"Error loading dashboard: {str(e)}")
        flash(f"Error loading dashboard: {str(e)}", 'error')
        return render_template('index.html', 
                             stats={}, 
                             recent_logs=[],
                             metadata=[])

@view_bp.route('/logs')
def logs():
    """Log viewer with filtering and pagination"""
    try:
        # Get filter parameters from URL
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 100)
        
        # Build filters
        filters = {}
        
        log_type = request.args.get('log_type')
        if log_type and log_type != 'all':
            filters['log_type'] = log_type
        
        level = request.args.get('level')
        if level and level != 'all':
            filters['level'] = level
        
        source = request.args.get('source')
        if source:
            filters['source'] = source
        
        event_id = request.args.get('event_id')
        if event_id:
            try:
                filters['event_id'] = int(event_id)
            except ValueError:
                pass
        
        search = request.args.get('search')
        if search:
            filters['search'] = search
        
        # Date filters
        start_date = request.args.get('start_date')
        if start_date:
            try:
                filters['start_date'] = datetime.fromisoformat(start_date)
            except ValueError:
                pass
        
        end_date = request.args.get('end_date')
        if end_date:
            try:
                filters['end_date'] = datetime.fromisoformat(end_date)
            except ValueError:
                pass
        
        # Get logs
        result = db_ops.get_logs_paginated(page=page, per_page=per_page, filters=filters)
        
        # Get unique sources for filter dropdown
        # Note: This is a simplified approach; in production, you might want to cache this
        try:
            # This would require a separate query to get unique sources
            unique_sources = []  # Placeholder
        except:
            unique_sources = []
        
        return render_template('logs.html', 
                             logs_data=result,
                             filters=filters,
                             unique_sources=unique_sources,
                             current_filters=request.args)
    
    except Exception as e:
        logger.error(f"Error loading logs page: {str(e)}")
        flash(f"Error loading logs: {str(e)}", 'error')
        return render_template('logs.html', 
                             logs_data={'logs': [], 'total': 0},
                             filters={},
                             unique_sources=[],
                             current_filters={})

@view_bp.route('/realtime')
def realtime():
    """Real-time log monitoring page"""
    try:
        return render_template('realtime.html')
    
    except Exception as e:
        logger.error(f"Error loading realtime page: {str(e)}")
        flash(f"Error loading realtime monitor: {str(e)}", 'error')
        return render_template('realtime.html')

@view_bp.route('/system/status')
def system_status():
    """System status page"""
    try:
        from flask import current_app
        
        # Get scheduler status
        try:
            scheduler = current_app.scheduler
            scheduler_status = scheduler.get_status()
            log_access = scheduler.test_event_log_access()
            log_info = scheduler.get_log_info()
        except Exception as e:
            scheduler_status = {'error': str(e)}
            log_access = {}
            log_info = {}
        
        # Get database status
        try:
            stats = db_ops.get_log_statistics()
            db_status = True
        except Exception as e:
            stats = {'error': str(e)}
            db_status = False
        
        # Get metadata
        try:
            metadata = db_ops.get_log_metadata()
        except Exception as e:
            metadata = []
        
        status_data = {
            'scheduler': scheduler_status,
            'database': {'status': db_status, 'stats': stats},
            'event_logs': {'access': log_access, 'info': log_info},
            'metadata': metadata
        }
        
        return render_template('status.html', status=status_data)
    
    except Exception as e:
        logger.error(f"Error loading status page: {str(e)}")
        flash(f"Error loading system status: {str(e)}", 'error')
        return render_template('status.html', status={})

@view_bp.route('/api/manual-fetch', methods=['POST'])
def manual_fetch():
    """Manually trigger log fetch"""
    try:
        from flask import current_app
        scheduler = current_app.scheduler
        
        success, message = scheduler.run_job_now()
        
        if success:
            flash('Manual fetch triggered successfully', 'success')
        else:
            flash(f'Error triggering fetch: {message}', 'error')
    
    except Exception as e:
        logger.error(f"Error in manual fetch: {str(e)}")
        flash(f'Error triggering manual fetch: {str(e)}', 'error')
    
    # Redirect back to the referring page or dashboard
    return redirect(request.referrer or url_for('views.dashboard'))

# Template filters and functions
@view_bp.app_template_filter('datetime')
def datetime_filter(value):
    """Format datetime for display"""
    if not value:
        return ''
    
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except:
            return value
    
    # Format as local time
    return value.strftime('%Y-%m-%d %H:%M:%S')

@view_bp.app_template_filter('timeago')
def timeago_filter(value):
    """Show time ago format"""
    if not value:
        return ''
    
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except:
            return value
    
    now = datetime.utcnow()
    diff = now - value
    
    if diff.days > 0:
        return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    else:
        return "Just now"

@view_bp.app_template_filter('truncate_message')
def truncate_message_filter(value, length=100):
    """Truncate long messages for display"""
    if not value:
        return ''
    
    if len(value) <= length:
        return value
    
    return value[:length] + '...'

@view_bp.app_template_global('get_level_class')
def get_level_class(level):
    """Get CSS class for log level"""
    level_classes = {
        'Critical': 'danger',
        'Error': 'danger',
        'Warning': 'warning',
        'Information': 'info',
        'Verbose': 'secondary'
    }
    return level_classes.get(level, 'secondary')

# Error handlers removed - handled at app level