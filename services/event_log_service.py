import win32evtlog
import win32evtlogutil
import win32api
import win32con
from datetime import datetime
import logging
import traceback
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class WindowsEventLogService:
    """Service for reading Windows Event Logs"""
    
    def __init__(self):
        self.log_types = ['System', 'Application', 'Security']
        self.level_mapping = {
            win32evtlog.EVENTLOG_ERROR_TYPE: 'Error',
            win32evtlog.EVENTLOG_WARNING_TYPE: 'Warning',
            win32evtlog.EVENTLOG_INFORMATION_TYPE: 'Information',
            win32evtlog.EVENTLOG_AUDIT_SUCCESS: 'Information',
            win32evtlog.EVENTLOG_AUDIT_FAILURE: 'Error',
            # Additional mappings for newer event types
            1: 'Critical',
            2: 'Error',
            3: 'Warning',
            4: 'Information',
            5: 'Verbose'
        }
    
    def get_event_level(self, event_type: int) -> str:
        """Convert Windows event type to readable level"""
        return self.level_mapping.get(event_type, 'Information')
    
    def read_event_logs(self, log_type: str = 'Application', last_record_id: Optional[int] = None) -> List[Dict]:
        """
        Read Windows Event Logs using Windows API
        
        Args:
            log_type (str): Type of log to read (System, Application, Security)
            last_record_id (int, optional): Last processed record ID for incremental reading
            
        Returns:
            List[Dict]: List of event log dictionaries
        """
        events = []
        hand = None
        
        try:
            # Open event log
            hand = win32evtlog.OpenEventLog(None, log_type)
            
            # Set read flags
            if last_record_id:
                # Read only new records (forward from last record)
                flags = win32evtlog.EVENTLOG_FORWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
            else:
                # Read recent records (backwards from newest)
                flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
            
            records_processed = 0
            max_records = 1000  # Limit to prevent memory issues
            
            while records_processed < max_records:
                try:
                    # Read events in batches
                    events_batch = win32evtlog.ReadEventLog(hand, flags, 0)
                    
                    if not events_batch:
                        break
                    
                    for event in events_batch:
                        try:
                            # Skip if we've already processed this record
                            if last_record_id and event.RecordNumber <= last_record_id:
                                continue
                            
                            # Extract event data
                            event_data = self._extract_event_data(event, log_type)
                            if event_data:
                                events.append(event_data)
                            
                            records_processed += 1
                            
                            # Break if we've hit our limit
                            if records_processed >= max_records:
                                break
                                
                        except Exception as e:
                            logger.warning(f"Error processing individual event in {log_type}: {str(e)}")
                            continue
                    
                    # Break if we didn't get a full batch (end of log)
                    if len(events_batch) < 100:
                        break
                        
                except win32api.error as e:
                    # Handle Windows API errors
                    if e.winerror == 122:  # ERROR_INSUFFICIENT_BUFFER
                        logger.warning(f"Insufficient buffer reading {log_type} log")
                        break
                    elif e.winerror == 38:  # ERROR_HANDLE_EOF
                        logger.info(f"Reached end of {log_type} log")
                        break
                    else:
                        logger.error(f"Windows API error reading {log_type}: {e}")
                        break
                except Exception as e:
                    logger.error(f"Unexpected error reading {log_type} events: {str(e)}")
                    break
            
            logger.info(f"Successfully read {len(events)} events from {log_type} log")
            
        except Exception as e:
            logger.error(f"Error opening {log_type} event log: {str(e)}")
            logger.error(traceback.format_exc())
            
        finally:
            # Always close the event log handle
            if hand:
                try:
                    win32evtlog.CloseEventLog(hand)
                except:
                    pass
        
        return events
    
    def _extract_event_data(self, event, log_type: str) -> Optional[Dict]:
        """
        Extract relevant data from a Windows event log entry
        
        Args:
            event: Windows event log entry
            log_type (str): Type of log
            
        Returns:
            Dict: Extracted event data or None if extraction fails
        """
        try:
            # Get event message (this can be complex and may fail)
            message = self._get_event_message(event, log_type)
            
            # Handle timestamp conversion
            timestamp = event.TimeGenerated
            if hasattr(timestamp, 'astimezone'):
                # Convert to UTC if it's timezone-aware
                timestamp = timestamp.astimezone().replace(tzinfo=None)
            
            event_data = {
                'log_type': log_type,
                'event_id': event.EventID & 0xFFFF,  # Mask to get actual event ID
                'level': self.get_event_level(event.EventType),
                'source': event.SourceName or 'Unknown',
                'message': message,
                'timestamp': timestamp,
                'computer_name': event.ComputerName or 'Unknown',
                'record_id': event.RecordNumber
            }
            
            return event_data
            
        except Exception as e:
            logger.warning(f"Error extracting event data: {str(e)}")
            return None
    
    def _get_event_message(self, event, log_type: str) -> str:
        """
        Get formatted message from event log entry
        
        Args:
            event: Windows event log entry
            log_type (str): Type of log
            
        Returns:
            str: Formatted event message
        """
        try:
            # Try to get formatted message
            message = win32evtlogutil.SafeFormatMessage(event, log_type)
            
            if not message or message.strip() == '':
                # Fallback to raw strings if formatting fails
                if hasattr(event, 'StringInserts') and event.StringInserts:
                    message = ' | '.join(str(s) for s in event.StringInserts if s)
                else:
                    message = f"Event ID {event.EventID & 0xFFFF} from {event.SourceName}"
            
            # Clean up the message
            message = message.replace('\r\n', ' ').replace('\n', ' ').replace('\r', ' ')
            message = ' '.join(message.split())  # Normalize whitespace
            
            # Truncate very long messages
            if len(message) > 2000:
                message = message[:1997] + '...'
            
            return message
            
        except Exception as e:
            logger.warning(f"Error getting event message: {str(e)}")
            return f"Event ID {event.EventID & 0xFFFF} from {event.SourceName or 'Unknown'}"
    
    def read_all_log_types(self, last_record_ids: Dict[str, int] = None) -> Dict[str, List[Dict]]:
        """
        Read all configured log types
        
        Args:
            last_record_ids (Dict[str, int]): Dictionary of last record IDs by log type
            
        Returns:
            Dict[str, List[Dict]]: Dictionary of events by log type
        """
        all_events = {}
        
        for log_type in self.log_types:
            try:
                last_record_id = last_record_ids.get(log_type) if last_record_ids else None
                events = self.read_event_logs(log_type, last_record_id)
                all_events[log_type] = events
                
                logger.info(f"Read {len(events)} events from {log_type} log")
                
            except Exception as e:
                logger.error(f"Error reading {log_type} log: {str(e)}")
                all_events[log_type] = []
        
        return all_events
    
    def get_log_info(self, log_type: str) -> Dict:
        """
        Get information about a specific log
        
        Args:
            log_type (str): Type of log
            
        Returns:
            Dict: Log information
        """
        try:
            hand = win32evtlog.OpenEventLog(None, log_type)
            
            # Get number of records
            num_records = win32evtlog.GetNumberOfEventLogRecords(hand)
            
            # Get oldest record number
            oldest_record = win32evtlog.GetOldestEventLogRecord(hand)
            
            win32evtlog.CloseEventLog(hand)
            
            return {
                'log_type': log_type,
                'total_records': num_records,
                'oldest_record': oldest_record,
                'newest_record': oldest_record + num_records - 1 if num_records > 0 else oldest_record
            }
            
        except Exception as e:
            logger.error(f"Error getting {log_type} log info: {str(e)}")
            return {
                'log_type': log_type,
                'total_records': 0,
                'oldest_record': 0,
                'newest_record': 0,
                'error': str(e)
            }
    
    def test_log_access(self) -> Dict[str, bool]:
        """
        Test access to all log types
        
        Returns:
            Dict[str, bool]: Access status for each log type
        """
        access_status = {}
        
        for log_type in self.log_types:
            try:
                hand = win32evtlog.OpenEventLog(None, log_type)
                win32evtlog.CloseEventLog(hand)
                access_status[log_type] = True
                logger.info(f"Successfully accessed {log_type} log")
                
            except Exception as e:
                access_status[log_type] = False
                logger.error(f"Cannot access {log_type} log: {str(e)}")
        
        return access_status