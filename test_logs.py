#!/usr/bin/env python3
"""
Test script for Windows Event Log access
This script tests if the application can access Windows Event Logs
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_event_log_access():
    """Test access to Windows Event Logs"""
    
    print("=" * 50)
    print("Windows Event Log Access Test")
    print("=" * 50)
    print()
    
    try:
        from services.event_log_service import WindowsEventLogService
        
        print("Initializing Event Log Service...")
        service = WindowsEventLogService()
        
        print("Testing log access for each log type...")
        print()
        
        access_status = service.test_log_access()
        
        all_accessible = True
        for log_type, accessible in access_status.items():
            status_icon = "✓" if accessible else "✗"
            status_text = "OK" if accessible else "FAILED"
            print(f"{status_icon} {log_type:<12} : {status_text}")
            
            if not accessible:
                all_accessible = False
        
        print()
        
        if all_accessible:
            print("🎉 All event logs are accessible!")
            
            # Test reading a few events from each log
            print("\nTesting event reading...")
            
            for log_type in service.log_types:
                if access_status.get(log_type, False):
                    try:
                        print(f"\nReading sample events from {log_type} log...")
                        events = service.read_event_logs(log_type, None)
                        print(f"✓ Successfully read {len(events)} events from {log_type}")
                        
                        if events:
                            # Show first event as example
                            first_event = events[0]
                            print(f"  Example event:")
                            print(f"    Event ID: {first_event.get('event_id')}")
                            print(f"    Level: {first_event.get('level')}")
                            print(f"    Source: {first_event.get('source')}")
                            print(f"    Time: {first_event.get('timestamp')}")
                            
                    except Exception as e:
                        print(f"✗ Error reading {log_type} events: {str(e)}")
                        all_accessible = False
            
            print()
            if all_accessible:
                print("🎉 Event log reading test completed successfully!")
            else:
                print("⚠️  Some event logs could not be read properly")
            
        else:
            print("⚠️  Some event logs are not accessible")
            print()
            print("Common solutions:")
            print("1. Run as Administrator")
            print("2. Check Windows Event Log service is running")
            print("3. Verify user permissions for event log access")
            print("4. For Security log access, ensure 'Generate security audits' privilege")
        
        print()
        
        # Test log information
        print("Getting log information...")
        for log_type in service.log_types:
            if access_status.get(log_type, False):
                try:
                    info = service.get_log_info(log_type)
                    print(f"{log_type:<12} : {info.get('total_records', 0):,} total records")
                except Exception as e:
                    print(f"{log_type:<12} : Error getting info - {str(e)}")
        
        print()
        print("=" * 50)
        print("Test completed!")
        print("=" * 50)
        print()
        
        if all_accessible:
            print("✓ Event log access is working correctly")
            print("You can now start the application: python app.py")
        else:
            print("✗ Event log access has issues")
            print("Please resolve the access issues before starting the application")
        
        print()
        return all_accessible
        
    except ImportError as e:
        print(f"✗ Import error: {str(e)}")
        print("Please ensure all dependencies are installed:")
        print("pip install -r requirements.txt")
        return False
        
    except Exception as e:
        print(f"✗ Unexpected error: {str(e)}")
        print()
        print("Please check:")
        print("1. Windows Event Log service is running")
        print("2. You have appropriate permissions")
        print("3. pywin32 is properly installed")
        return False

if __name__ == '__main__':
    success = test_event_log_access()
    
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)