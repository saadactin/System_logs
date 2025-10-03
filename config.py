import os
from datetime import timedelta

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database Configuration
    DB_HOST = os.environ.get('DB_HOST') or 'localhost'
    DB_PORT = os.environ.get('DB_PORT') or '5432'
    DB_NAME = os.environ.get('DB_NAME') or 'SystemLogs'
    DB_USER = os.environ.get('DB_USER') or 'migration_user'
    DB_PASSWORD = os.environ.get('DB_PASSWORD') or 'StrongPassword123'
    
    # Use SQLite by default for development, PostgreSQL for production
    USE_SQLITE = os.environ.get('USE_SQLITE', 'true').lower() == 'true'
    
    if USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///event_logs.db'
    else:
        SQLALCHEMY_DATABASE_URI = f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_timeout': 20,
        'pool_recycle': -1,
        'pool_pre_ping': True
    }
    
    # Event Log Configuration
    EVENT_LOG_PATH = os.environ.get('EVENT_LOG_PATH') or r'C:\Windows\System32\winevt\Logs'
    LOG_TYPES = ['System', 'Application', 'Security']
    FETCH_INTERVAL_MINUTES = 5
    
    # Pagination
    LOGS_PER_PAGE = 50
    MAX_LOGS_PER_REQUEST = 1000
    
    # Real-time updates
    REALTIME_UPDATE_INTERVAL = 30  # seconds
    
    # Application Settings
    JSON_SORT_KEYS = False
    JSONIFY_PRETTYPRINT_REGULAR = True

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = False  # Set to True for SQL query logging

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'production-secret-key-change-me'

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}