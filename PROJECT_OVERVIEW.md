# Windows Event Log Monitor - Project Overview

## Project Structure

```
system_logs_monitor/
├── app.py                     # Main Flask application entry point
├── config.py                  # Configuration settings and database connection
├── requirements.txt           # Python dependencies
├── README.md                  # Comprehensive documentation
├── setup.bat                  # Windows setup script
├── run.bat                    # Quick start script
├── init_db.py                 # Database initialization script
├── test_logs.py              # Event log access testing script
│
├── database/
│   ├── __init__.py           # Database initialization
│   ├── models.py             # SQLAlchemy database models
│   └── operations.py         # Database operation functions
│
├── services/
│   ├── __init__.py           # Services module
│   ├── event_log_service.py  # Windows Event Log reading service
│   └── scheduler_service.py  # Background scheduling service
│
├── routes/
│   ├── __init__.py           # Routes module
│   ├── api_routes.py         # RESTful API endpoints
│   └── view_routes.py        # Web interface routes
│
├── templates/
│   ├── base.html             # Base template with navigation
│   ├── index.html            # Dashboard page
│   ├── logs.html             # Log viewer page
│   ├── realtime.html         # Real-time monitoring page
│   └── status.html           # System status page
│
├── static/
│   ├── css/
│   │   └── style.css         # Custom CSS styles
│   ├── js/
│   │   └── app.js            # JavaScript functionality
│   └── images/               # Image assets
│
└── logs/                     # Application log files (created at runtime)
```

## Key Components

### 1. Database Layer (`database/`)
- **models.py**: SQLAlchemy models for EventLog and LogMetadata
- **operations.py**: Database operations including pagination, filtering, statistics
- **PostgreSQL**: Production-ready database with proper indexing

### 2. Services Layer (`services/`)
- **event_log_service.py**: Windows Event Log reading using pywin32
- **scheduler_service.py**: Background task scheduling with APScheduler

### 3. Web Layer (`routes/`)
- **api_routes.py**: RESTful API endpoints for frontend and external access
- **view_routes.py**: Web interface routes and template rendering

### 4. Frontend (`templates/` + `static/`)
- **Bootstrap 5**: Responsive design framework
- **Chart.js**: Data visualization
- **Server-Sent Events**: Real-time updates
- **Custom JavaScript**: Interactive features

## Core Features

### 🔍 Event Log Monitoring
- Reads Windows Event Logs (System, Application, Security)
- Incremental reading (only new events)
- Automatic background collection every 5 minutes
- Handles different event formats and sources

### 📊 Web Dashboard
- Statistics overview with charts
- Recent events display
- System health monitoring
- Processing status tracking

### 🔎 Advanced Filtering
- Filter by log type, level, source, event ID
- Date range filtering
- Full-text search in messages
- Real-time filter application

### ⚡ Real-time Monitoring
- Live event stream using Server-Sent Events
- Configurable refresh intervals
- Critical event notifications
- Auto-scroll and manual controls

### 🔧 System Management
- Background scheduler management
- Manual log fetch triggers
- System health checks
- Error tracking and reporting

## API Endpoints

### Core APIs
- `GET /api/logs` - Paginated log retrieval with filters
- `GET /api/logs/recent` - Recent logs for dashboard
- `GET /api/logs/realtime` - SSE endpoint for live updates
- `GET /api/stats` - System statistics
- `GET /api/logs/<id>` - Individual log details
- `GET /api/logs/export` - CSV export functionality

### Management APIs
- `GET /api/scheduler/status` - Scheduler status
- `POST /api/scheduler/run` - Manual job trigger
- `GET /api/system/test` - System health check
- `GET /api/logs/metadata` - Processing metadata

## Security Features

### Data Protection
- Parameterized SQL queries (SQLAlchemy ORM)
- Input validation and sanitization
- Error handling without information disclosure

### Access Control
- Windows authentication for event log access
- Database user with limited privileges
- Configurable secret keys

### Audit Trail
- Complete log processing history
- Error tracking and reporting
- Activity logging

## Performance Optimizations

### Database
- Proper indexing on frequently queried columns
- Composite indexes for complex queries
- Connection pooling and optimization
- Automatic old log cleanup

### Application
- Efficient pagination
- Lazy loading of large datasets
- Background processing
- Memory-efficient event reading

### Frontend
- Responsive design for all devices
- Asynchronous API calls
- Client-side filtering
- Optimized chart rendering

## Configuration Options

### Database Settings
```python
DB_HOST = 'localhost'
DB_PORT = '5432'  
DB_NAME = 'SystemLogs'
DB_USER = 'migration_user'
DB_PASSWORD = 'StrongPassword123'
```

### Application Settings
```python
FETCH_INTERVAL_MINUTES = 5
LOGS_PER_PAGE = 50
REALTIME_UPDATE_INTERVAL = 30
```

### Event Log Settings
```python
LOG_TYPES = ['System', 'Application', 'Security']
EVENT_LOG_PATH = r'C:\Windows\System32\winevt\Logs'
```

## Deployment Considerations

### Development
- SQLite support for quick testing
- Debug mode with detailed errors
- Auto-reload for development

### Production
- PostgreSQL for scalability
- Proper logging configuration
- Error handling and monitoring
- Background service integration

## Monitoring and Maintenance

### Health Checks
- Database connectivity
- Event log accessibility
- Scheduler status
- Disk space monitoring

### Maintenance Tasks
- Log rotation and cleanup
- Database maintenance
- Performance monitoring
- Security updates

## Extensibility

### Adding New Features
- Modular architecture allows easy extension
- Plugin-style service architecture
- Template-based UI expansion
- API-first design for integrations

### Custom Integrations
- REST API for external tools
- Export capabilities
- Webhook support (extensible)
- Custom alerting (extensible)

## Technology Stack

### Backend
- **Flask**: Web framework
- **SQLAlchemy**: ORM and database abstraction
- **APScheduler**: Background task scheduling
- **pywin32**: Windows API access
- **psycopg2**: PostgreSQL driver

### Frontend
- **Bootstrap 5**: CSS framework
- **Chart.js**: Data visualization
- **Vanilla JavaScript**: Client-side functionality
- **Server-Sent Events**: Real-time updates

### Database
- **PostgreSQL**: Primary database
- **SQLite**: Development/testing option

This comprehensive Windows Event Log Monitor provides enterprise-grade monitoring capabilities with a modern web interface, making it easy to track and analyze Windows system events in real-time.