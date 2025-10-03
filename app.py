import os
import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO
from config import config
from database import db
from database.operations import DatabaseOperations
from services.scheduler_service import SchedulerService
from routes.api_routes import api_bp
from routes.view_routes import view_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def create_app(config_name=None):
    """Application factory"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize SocketIO for real-time updates
    socketio = SocketIO(app, cors_allowed_origins="*")
    
    # Initialize scheduler service
    scheduler = SchedulerService(app)
    app.scheduler = scheduler
    
    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(view_bp)
    
    # Create database tables and setup
    with app.app_context():
        try:
            # Create tables
            db_ops = DatabaseOperations()
            success = db_ops.create_tables()
            
            if success:
                logger.info("Database tables created successfully")
            else:
                logger.error("Failed to create database tables")
                
        except Exception as e:
            logger.error(f"Database initialization error: {str(e)}")
    
    # Setup logging
    setup_logging(app)
    
    # Error handlers
    setup_error_handlers(app)
    
    # Application context processors
    setup_context_processors(app)
    
    return app, socketio

def setup_logging(app):
    """Setup application logging"""
    if not app.debug and not app.testing:
        # Create logs directory if it doesn't exist
        if not os.path.exists('logs'):
            os.mkdir('logs')
        
        # Setup rotating file handler
        file_handler = RotatingFileHandler(
            'logs/event_monitor.log', 
            maxBytes=10240000, 
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        
        app.logger.setLevel(logging.INFO)
        app.logger.info('Event Log Monitor startup')

def setup_error_handlers(app):
    """Setup global error handlers"""
    
    @app.errorhandler(404)
    def not_found_error(error):
        if app.config.get('API_REQUEST', False):
            return jsonify({
                'status': 'error',
                'message': 'Resource not found'
            }), 404
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        
        if app.config.get('API_REQUEST', False):
            return jsonify({
                'status': 'error',
                'message': 'Internal server error'
            }), 500
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        logger.error(f"Unhandled exception: {str(error)}", exc_info=True)
        
        if app.config.get('API_REQUEST', False):
            return jsonify({
                'status': 'error',
                'message': 'An unexpected error occurred'
            }), 500
        
        # For non-API requests, let Flask handle it normally
        raise error

def setup_context_processors(app):
    """Setup template context processors"""
    
    @app.context_processor
    def inject_config():
        return dict(
            app_name="Windows Event Log Monitor",
            app_version="1.0.0"
        )
    
    @app.context_processor
    def inject_system_status():
        """Inject system status into templates"""
        try:
            # Basic system check
            return dict(
                system_status={
                    'database': True,  # Simplified for now
                    'scheduler': app.scheduler.is_running if hasattr(app, 'scheduler') else False
                }
            )
        except Exception:
            return dict(system_status={'database': False, 'scheduler': False})

# CLI commands
def register_cli_commands(app):
    """Register CLI commands"""
    
    @app.cli.command()
    def init_db():
        """Initialize the database."""
        from database.operations import DatabaseOperations
        
        db_ops = DatabaseOperations()
        success = db_ops.create_tables()
        
        if success:
            click.echo('Database initialized successfully.')
        else:
            click.echo('Failed to initialize database.')
    
    @app.cli.command()
    def test_logs():
        """Test event log access."""
        from services.event_log_service import WindowsEventLogService
        
        service = WindowsEventLogService()
        access_status = service.test_log_access()
        
        click.echo('Event Log Access Test Results:')
        for log_type, status in access_status.items():
            status_text = '✓ OK' if status else '✗ FAILED'
            click.echo(f'  {log_type}: {status_text}')
    
    @app.cli.command()
    def fetch_logs():
        """Manually fetch event logs."""
        with app.app_context():
            if hasattr(app, 'scheduler'):
                success, message = app.scheduler.run_job_now()
                click.echo(f'Manual fetch: {message}')
            else:
                click.echo('Scheduler not available')
    
    @app.cli.command()
    def start_scheduler():
        """Start the background scheduler."""
        if hasattr(app, 'scheduler'):
            success = app.scheduler.start()
            if success:
                click.echo('Scheduler started successfully')
            else:
                click.echo('Failed to start scheduler')
        else:
            click.echo('Scheduler not available')

# Create application instance
app, socketio = create_app()

# Register CLI commands
try:
    import click
    register_cli_commands(app)
except ImportError:
    logger.warning("Click not available, CLI commands not registered")

# Remove the deprecated before_first_request hook
# Initialization is now handled in create_app function

@app.teardown_appcontext
def close_db(error):
    """Close database connection"""
    if error:
        db.session.rollback()
    db.session.close()

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint"""
    try:
        # Check database
        db_status = True
        try:
            db_ops = DatabaseOperations()
            db_ops.get_log_statistics()
        except Exception:
            db_status = False
        
        # Check scheduler
        scheduler_status = False
        if hasattr(app, 'scheduler'):
            scheduler_status = app.scheduler.is_running
        
        status = 'healthy' if db_status and scheduler_status else 'unhealthy'
        
        return jsonify({
            'status': status,
            'database': db_status,
            'scheduler': scheduler_status,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

if __name__ == '__main__':
    # Get configuration
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    
    logger.info(f"Starting Windows Event Log Monitor on {host}:{port}")
    logger.info(f"Debug mode: {debug}")
    
    try:
        # Run with SocketIO
        socketio.run(
            app,
            host=host,
            port=port,
            debug=debug,
            use_reloader=debug,
            log_output=True
        )
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Application startup error: {str(e)}")
    finally:
        # Cleanup
        if hasattr(app, 'scheduler'):
            app.scheduler.shutdown()
        logger.info("Application shutdown complete")