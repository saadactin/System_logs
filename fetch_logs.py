#!/usr/bin/env python3
"""
Manual Event Log Fetcher
This script fetches Windows Event Logs and stores them in the database
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def fetch_event_logs():
    """Fetch event logs and store them in database"""
    
    print("=" * 60)
    print("Windows Event Log Fetcher")
    print("=" * 60)
    print()
    
    try:
        from app import create_app
        from services.event_log_service import WindowsEventLogService
        from database.operations import DatabaseOperations
        
        print("Initializing application...")
        app, socketio = create_app()
        
        with app.app_context():
            print("Setting up services...")
            service = WindowsEventLogService()
            db_ops = DatabaseOperations()
            
            total_events = 0
            
            # Process each log type
            for log_type in ['Application', 'System']:
                print(f"\n📋 Processing {log_type} Event Log...")
                
                try:
                    # Read recent events (last 100 by default)
                    events = service.read_event_logs(log_type, None)
                    print(f"   Found {len(events)} events")
                    
                    if events:
                        # Store events in database
                        success_count, error_count, errors = db_ops.insert_event_logs(events)
                        print(f"   ✓ Stored {success_count} events successfully")
                        
                        if error_count > 0:
                            print(f"   ⚠️  {error_count} events had errors")
                        
                        # Update metadata
                        if success_count > 0:
                            last_record = max(events, key=lambda x: x.get('record_id', 0))
                            last_record_id = last_record.get('record_id')
                            
                            db_ops.update_log_metadata(
                                log_type=log_type,
                                last_record_id=last_record_id,
                                total_records=success_count,
                                error_count=error_count,
                                error_message='; '.join(errors) if errors else None
                            )
                            print(f"   ✓ Updated metadata for {log_type}")
                        
                        total_events += success_count
                    else:
                        print(f"   ℹ️  No events found in {log_type}")
                        
                except Exception as e:
                    print(f"   ❌ Error processing {log_type}: {str(e)}")
                    import traceback
                    traceback.print_exc()
            
            # Try Security log (might fail without admin privileges)
            print(f"\n🔒 Processing Security Event Log...")
            try:
                events = service.read_event_logs('Security', None)
                print(f"   Found {len(events)} events")
                
                if events:
                    success_count, error_count, errors = db_ops.insert_event_logs(events)
                    print(f"   ✓ Stored {success_count} events successfully")
                    
                    if success_count > 0:
                        last_record = max(events, key=lambda x: x.get('record_id', 0))
                        last_record_id = last_record.get('record_id')
                        
                        db_ops.update_log_metadata(
                            log_type='Security',
                            last_record_id=last_record_id,
                            total_records=success_count,
                            error_count=error_count,
                            error_message='; '.join(errors) if errors else None
                        )
                        print(f"   ✓ Updated metadata for Security")
                    
                    total_events += success_count
                    
            except Exception as e:
                print(f"   ⚠️  Security log access denied (run as Administrator for Security logs)")
                print(f"   Error: {str(e)}")
            
            # Get final statistics
            print(f"\n📊 Getting updated statistics...")
            stats = db_ops.get_log_statistics()
            
            print(f"\n" + "=" * 60)
            print("✅ Event Log Fetch Complete!")
            print("=" * 60)
            print(f"📈 Total Events Collected: {total_events:,}")
            print(f"📊 Database Statistics:")
            print(f"   • Total Logs: {stats.get('total_logs', 0):,}")
            print(f"   • Recent (24h): {stats.get('recent_logs_24h', 0):,}")
            print(f"   • Errors/Warnings (24h): {stats.get('error_warnings_24h', 0):,}")
            
            if stats.get('logs_by_type'):
                print(f"📋 Logs by Type:")
                for log_type, count in stats['logs_by_type'].items():
                    print(f"   • {log_type}: {count:,}")
            
            if stats.get('logs_by_level'):
                print(f"🎯 Logs by Level:")
                for level, count in stats['logs_by_level'].items():
                    print(f"   • {level}: {count:,}")
            
            print(f"\n🌐 Now refresh your web browser at http://localhost:5000")
            print("   The dashboard should now show real data!")
            print()
            
            return True
            
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        print("Please ensure all dependencies are installed:")
        print("pip install -r requirements.txt")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = fetch_event_logs()
    
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)