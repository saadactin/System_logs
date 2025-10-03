# Windows Event Log Monitor

A comprehensive Flask application for monitoring Windows Event Logs in real-time with a web-based dashboard.

## Features

- **Real-time Event Log Monitoring**: Continuously monitors System, Application, and Security logs
- **Web Dashboard**: Interactive dashboard with statistics and visualizations
- **Advanced Filtering**: Filter logs by type, level, source, event ID, date range, and search text
- **Real-time Updates**: Live event stream with Server-Sent Events
- **RESTful API**: Complete API for programmatic access
- **Background Scheduler**: Automated log collection every 5 minutes
- **PostgreSQL Storage**: Efficient storage and querying of log data
- **Responsive Design**: Bootstrap-based UI that works on all devices

## Requirements

### System Requirements
- Windows OS (Windows 7/Server 2008 or later)
- Python 3.8+
- PostgreSQL 12+
- Administrative privileges (for accessing Security logs)

### Python Dependencies
See `requirements.txt` for complete list:
- Flask 2.3.3
- Flask-SQLAlchemy 3.0.5
- psycopg2-binary 2.9.7
- APScheduler 3.10.4
- pywin32 306
- python-evtx 0.8.2
- Flask-SocketIO 5.3.6

## Installation

### 1. Clone or Download
```bash
# If using git
git clone <repository-url>
cd system_logs_monitor

# Or extract the downloaded files to a directory
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup PostgreSQL Database

#### Install PostgreSQL
1. Download PostgreSQL from https://www.postgresql.org/download/windows/
2. Install with default settings
3. Remember the password for the `postgres` user

#### Create Database and User
```sql
-- Connect to PostgreSQL as postgres user
CREATE DATABASE SystemLogs;
CREATE USER migration_user WITH ENCRYPTED PASSWORD 'StrongPassword123';
GRANT ALL PRIVILEGES ON DATABASE SystemLogs TO migration_user;
```

### 5. Configure Application
Edit `config.py` if needed to modify:
- Database connection settings
- Log fetch interval
- Other application settings

### 6. Initialize Database
```bash
python app.py init-db
```

### 7. Test Event Log Access
```bash
python app.py test-logs
```

## Running the Application

### Development Mode
```bash
python app.py
```

### Production Mode
```bash
set FLASK_ENV=production
python app.py
```

The application will be available at `http://localhost:5000`

## Usage

### Web Interface

1. **Dashboard** (`/`): Overview with statistics and recent logs
2. **View Logs** (`/logs`): Detailed log viewer with filtering and pagination
3. **Real-time Monitor** (`/realtime`): Live event stream
4. **System Status** (`/system/status`): System health and configuration

### API Endpoints

- `GET /api/logs` - Get paginated logs with filters
- `GET /api/logs/recent` - Get recent logs
- `GET /api/logs/realtime` - Server-Sent Events for real-time updates
- `GET /api/stats` - Get log statistics
- `GET /api/scheduler/status` - Get scheduler status
- `POST /api/scheduler/run` - Manually trigger log fetch

### Filtering Options

- **Log Type**: System, Application, Security
- **Level**: Critical, Error, Warning, Information, Verbose
- **Event ID**: Specific Windows Event ID
- **Source**: Event source/provider
- **Date Range**: Start and end dates
- **Search**: Text search in log messages

## Configuration

### Database Settings
```python
# config.py
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'SystemLogs'
DB_USER = 'migration_user'
DB_PASSWORD = 'StrongPassword123'
```

### Log Collection Settings
```python
# config.py
LOG_TYPES = ['System', 'Application', 'Security']
FETCH_INTERVAL_MINUTES = 5  # How often to fetch new logs
```

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Verify PostgreSQL is running
   - Check database credentials in config.py
   - Ensure database and user exist

2. **Event Log Access Denied**
   - Run application as Administrator
   - Check Windows Event Log service is running
   - Verify user has appropriate permissions

3. **Import Errors**
   - Ensure all dependencies are installed: `pip install -r requirements.txt`
   - Verify Python version is 3.8+

4. **Performance Issues**
   - Reduce fetch interval in config.py
   - Implement log cleanup for old entries
   - Optimize database indexes

### Logs and Debugging

- Application logs are stored in `logs/event_monitor.log`
- Set `FLASK_DEBUG=True` for detailed error messages
- Check Windows Event Viewer for system-level issues

## Security Considerations

1. **Database Security**
   - Use strong passwords
   - Limit database user permissions
   - Enable SSL for database connections in production

2. **Web Application Security**
   - Change the default SECRET_KEY in production
   - Use HTTPS in production
   - Implement authentication if needed

3. **System Access**
   - Run with minimal required privileges
   - Regular security updates
   - Monitor access logs

## Performance Optimization

1. **Database Optimization**
   - Regular VACUUM and ANALYZE operations
   - Implement data retention policies
   - Monitor database size and performance

2. **Application Optimization**
   - Adjust pagination limits
   - Implement caching for statistics
   - Use connection pooling

## Backup and Maintenance

### Database Backup
```bash
pg_dump -h localhost -U migration_user SystemLogs > backup.sql
```

### Log Cleanup
The application includes automatic cleanup of old logs (configurable in database operations).

## Development

### Project Structure
```
system_logs_monitor/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── database/              # Database models and operations
├── services/              # Background services
├── routes/                # API and view routes
├── templates/             # HTML templates
├── static/                # CSS, JS, images
└── requirements.txt       # Python dependencies
```

### Adding New Features
1. Create new routes in `routes/`
2. Add database models in `database/models.py`
3. Implement business logic in `services/`
4. Add templates in `templates/`
5. Update static files as needed

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review application logs
3. Verify system requirements
4. Check Windows Event Viewer for system issues

## License

This project is provided as-is for educational and monitoring purposes.