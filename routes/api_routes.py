from flask import Blueprint, jsonify, request, Response
from datetime import datetime, timedelta
import json
import time
from database.operations import DatabaseOperations
from services.scheduler_service import SchedulerService
import logging

logger = logging.getLogger(__name__)

# Create API blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Initialize database operations
db_ops = DatabaseOperations()

@api_bp.route('/logs', methods=['GET'])
def get_logs():
    """Get paginated logs with optional filters"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 1000)  # Max 1000 per page
        
        # Get filter parameters
        filters = {}
        
        if request.args.get('log_type'):
            filters['log_type'] = request.args.get('log_type')
        
        if request.args.get('level'):
            filters['level'] = request.args.get('level')
        
        if request.args.get('source'):
            filters['source'] = request.args.get('source')
        
        if request.args.get('event_id'):
            try:
                filters['event_id'] = int(request.args.get('event_id'))
            except ValueError:
                pass
        
        if request.args.get('search'):
            filters['search'] = request.args.get('search')
        
        # Date filters
        if request.args.get('start_date'):
            try:
                filters['start_date'] = datetime.fromisoformat(request.args.get('start_date'))
            except ValueError:
                pass
        
        if request.args.get('end_date'):
            try:
                filters['end_date'] = datetime.fromisoformat(request.args.get('end_date'))
            except ValueError:
                pass
        
        # Get logs
        result = db_ops.get_logs_paginated(page=page, per_page=per_page, filters=filters)
        
        return jsonify({
            'status': 'success',
            'data': result
        })
        
    except Exception as e:
        logger.error(f"Error getting logs: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/recent', methods=['GET'])
def get_recent_logs():
    """Get recent logs for real-time display"""
    try:
        limit = min(request.args.get('limit', 100, type=int), 1000)
        logs = db_ops.get_recent_logs(limit=limit)
        
        return jsonify({
            'status': 'success',
            'data': {
                'logs': logs,
                'count': len(logs),
                'timestamp': datetime.utcnow().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting recent logs: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/realtime', methods=['GET'])
def realtime_logs():
    """Server-Sent Events endpoint for real-time log updates"""
    def generate():
        """Generate SSE data"""
        while True:
            try:
                # Get recent logs
                logs = db_ops.get_recent_logs(limit=10)
                
                # Format as SSE
                data = {
                    'logs': logs,
                    'timestamp': datetime.utcnow().isoformat(),
                    'count': len(logs)
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                
                # Wait before next update
                time.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in realtime logs: {str(e)}")
                error_data = {
                    'error': str(e),
                    'timestamp': datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                time.sleep(60)  # Wait longer on error
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*'
        }
    )

@api_bp.route('/stats', methods=['GET'])
def get_statistics():
    """Get log statistics for dashboard"""
    try:
        stats = db_ops.get_log_statistics()
        
        return jsonify({
            'status': 'success',
            'data': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/scheduler/status', methods=['GET'])
def get_scheduler_status():
    """Get scheduler status"""
    try:
        from flask import current_app
        scheduler = current_app.scheduler
        status = scheduler.get_status()
        
        return jsonify({
            'status': 'success',
            'data': status
        })
        
    except Exception as e:
        logger.error(f"Error getting scheduler status: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/scheduler/run', methods=['POST'])
def run_scheduler_job():
    """Manually trigger scheduler job"""
    try:
        from flask import current_app
        scheduler = current_app.scheduler
        
        job_id = request.json.get('job_id', 'fetch_event_logs') if request.is_json else 'fetch_event_logs'
        success, message = scheduler.run_job_now(job_id)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': message
            })
        else:
            return jsonify({
                'status': 'error',
                'message': message
            }), 400
            
    except Exception as e:
        logger.error(f"Error running scheduler job: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/metadata', methods=['GET'])
def get_log_metadata():
    """Get log processing metadata"""
    try:
        log_type = request.args.get('log_type')
        metadata = db_ops.get_log_metadata(log_type)
        
        return jsonify({
            'status': 'success',
            'data': metadata
        })
        
    except Exception as e:
        logger.error(f"Error getting log metadata: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/system/test', methods=['GET'])
def test_system():
    """Test system functionality"""
    try:
        from flask import current_app
        scheduler = current_app.scheduler
        
        # Test event log access
        access_status = scheduler.test_event_log_access()
        
        # Test database connection
        try:
            stats = db_ops.get_log_statistics()
            db_status = True
        except:
            db_status = False
        
        # Get log info
        log_info = scheduler.get_log_info()
        
        return jsonify({
            'status': 'success',
            'data': {
                'event_log_access': access_status,
                'database_connection': db_status,
                'log_info': log_info,
                'scheduler_status': scheduler.get_status()
            }
        })
        
    except Exception as e:
        logger.error(f"Error testing system: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/search', methods=['POST'])
def search_logs():
    """Advanced log search"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'No search data provided'
            }), 400
        
        # Get pagination parameters
        page = data.get('page', 1)
        per_page = min(data.get('per_page', 50), 1000)
        
        # Build filters from search data
        filters = {}
        
        if data.get('log_types'):
            # For multiple log types, we'll need to modify the database operation
            # For now, use the first one
            if isinstance(data['log_types'], list) and data['log_types']:
                filters['log_type'] = data['log_types'][0]
        
        if data.get('levels'):
            # For multiple levels, use the first one (would need OR query for multiple)
            if isinstance(data['levels'], list) and data['levels']:
                filters['level'] = data['levels'][0]
        
        if data.get('sources'):
            if isinstance(data['sources'], list) and data['sources']:
                filters['source'] = data['sources'][0]
        
        if data.get('search_text'):
            filters['search'] = data['search_text']
        
        if data.get('date_range'):
            date_range = data['date_range']
            if date_range.get('start'):
                try:
                    filters['start_date'] = datetime.fromisoformat(date_range['start'])
                except ValueError:
                    pass
            
            if date_range.get('end'):
                try:
                    filters['end_date'] = datetime.fromisoformat(date_range['end'])
                except ValueError:
                    pass
        
        # Perform search
        result = db_ops.get_logs_paginated(page=page, per_page=per_page, filters=filters)
        
        return jsonify({
            'status': 'success',
            'data': result
        })
        
    except Exception as e:
        logger.error(f"Error searching logs: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/<int:log_id>', methods=['GET'])
def get_log_detail(log_id):
    """Get detailed information for a specific log entry"""
    try:
        from database.models import EventLog
        
        log = EventLog.query.get_or_404(log_id)
        
        return jsonify({
            'status': 'success',
            'data': log.to_dict()
        })
        
    except Exception as e:
        logger.error(f"Error getting log detail: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@api_bp.route('/logs/export', methods=['GET'])
def export_logs():
    """Export logs in CSV format"""
    try:
        import csv
        import io
        from flask import Response
        
        # Get filter parameters (same as get_logs)
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 1000, type=int), 10000)  # Max 10k for export
        
        filters = {}
        if request.args.get('log_type'):
            filters['log_type'] = request.args.get('log_type')
        if request.args.get('level'):
            filters['level'] = request.args.get('level')
        if request.args.get('source'):
            filters['source'] = request.args.get('source')
        if request.args.get('event_id'):
            try:
                filters['event_id'] = int(request.args.get('event_id'))
            except ValueError:
                pass
        if request.args.get('search'):
            filters['search'] = request.args.get('search')
        if request.args.get('start_date'):
            try:
                filters['start_date'] = datetime.fromisoformat(request.args.get('start_date'))
            except ValueError:
                pass
        if request.args.get('end_date'):
            try:
                filters['end_date'] = datetime.fromisoformat(request.args.get('end_date'))
            except ValueError:
                pass
        
        # Get logs
        result = db_ops.get_logs_paginated(page=page, per_page=per_page, filters=filters)
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'ID', 'Log Type', 'Event ID', 'Level', 'Source', 'Computer', 
            'Timestamp', 'Created At', 'Message'
        ])
        
        # Write data
        for log in result['logs']:
            writer.writerow([
                log['id'],
                log['log_type'],
                log['event_id'],
                log['level'],
                log['source'],
                log['computer_name'],
                log['timestamp'],
                log['created_at'],
                log['message']
            ])
        
        # Create response
        response = Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=event_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error exporting logs: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Error handlers for API
@api_bp.errorhandler(400)
def bad_request(error):
    return jsonify({
        'status': 'error',
        'message': 'Bad request'
    }), 400

@api_bp.errorhandler(404)
def not_found(error):
    return jsonify({
        'status': 'error',
        'message': 'Resource not found'
    }), 404

@api_bp.errorhandler(500)
def internal_error(error):
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500