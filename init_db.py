#!/usr/bin/env python3
"""
Database initialization script for Windows Event Log Monitor
Run this script to set up the database tables
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from database import db
from database.operations import DatabaseOperations
from database.models import EventLog, LogMetadata

def init_database():
    """Initialize the database with tables and initial data"""
    
    print("=" * 50)
    print("Windows Event Log Monitor - Database Setup")
    print("=" * 50)
    print()
    
    try:
        # Create Flask app
        app, _ = create_app()
        
        with app.app_context():
            print("Creating database tables...")
            
            # Create all tables
            db.create_all()
            
            # Verify tables were created
            db_ops = DatabaseOperations()
            success = db_ops.create_tables()
            
            if success:
                print("✓ Database tables created successfully")
                
                # Initialize metadata for each log type
                log_types = ['System', 'Application', 'Security']
                
                for log_type in log_types:
                    existing_metadata = LogMetadata.query.filter_by(log_type=log_type).first()
                    
                    if not existing_metadata:
                        metadata = LogMetadata(
                            log_type=log_type,
                            last_record_id=None,
                            last_processed_at=None,
                            total_records=0,
                            error_count=0,
                            last_error=None
                        )
                        db.session.add(metadata)
                
                db.session.commit()
                print("✓ Metadata initialized for all log types")
                
                # Test database operations
                print("\nTesting database operations...")
                stats = db_ops.get_log_statistics()
                print(f"✓ Database connection test successful")
                print(f"  Current total logs: {stats.get('total_logs', 0)}")
                
                print()
                print("=" * 50)
                print("Database initialization completed successfully!")
                print("=" * 50)
                print()
                print("Next steps:")
                print("1. Test event log access: python test_logs.py")
                print("2. Start the application: python app.py")
                print()
                
                return True
                
            else:
                print("✗ Failed to create database tables")
                return False
                
    except Exception as e:
        print(f"✗ Database initialization failed: {str(e)}")
        print()
        print("Common solutions:")
        print("1. Ensure PostgreSQL is running")
        print("2. Check database connection settings in config.py")
        print("3. Verify database and user exist:")
        print("   CREATE DATABASE SystemLogs;")
        print("   CREATE USER migration_user WITH PASSWORD 'StrongPassword123';")
        print("   GRANT ALL PRIVILEGES ON DATABASE SystemLogs TO migration_user;")
        print()
        return False

if __name__ == '__main__':
    success = init_database()
    sys.exit(0 if success else 1)