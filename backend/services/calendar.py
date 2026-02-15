import os
from datetime import datetime, timedelta
from typing import List, Dict
from google.oauth2 import service_account
from googleapiclient.discovery import build
from loguru import logger

SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
SERVICE_ACCOUNT_FILE = os.getenv('GOOGLE_SERVICE_ACCOUNT_JSON', 'service_account.json')
CALENDAR_ID = os.getenv('GOOGLE_CALENDAR_ID', 'primary')

def get_available_slots(start_date: datetime, days: int = 14) -> List[Dict]:
    """
    Returns free 1-hour slots for the next 'days' days.
    """
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    service = build('calendar', 'v3', credentials=credentials)

    end_date = start_date + timedelta(days=days)
    events_result = service.events().list(
        calendarId=CALENDAR_ID,
        timeMin=start_date.isoformat() + 'Z',
        timeMax=end_date.isoformat() + 'Z',
        singleEvents=True,
        orderBy='startTime'
    ).execute()

    busy_times = []
    for event in events_result.get('items', []):
        start = event['start'].get('dateTime', event['start'].get('date'))
        end = event['end'].get('dateTime', event['end'].get('date'))
        busy_times.append((start, end))

    # Generate free slots (working hours 9-17, 1-hour slots, weekdays only)
    slots = []
    for day in range(days):
        day_start = start_date + timedelta(days=day)
        if day_start.weekday() >= 5:  # skip weekends
            continue
        for hour in range(9, 17):
            slot_start = day_start.replace(hour=hour, minute=0, second=0, microsecond=0)
            slot_end = slot_start + timedelta(hours=1)
            # Check if slot overlaps with any busy period
            if not any(start <= slot_start.isoformat() < end for start, end in busy_times):
                slots.append({
                    "datetime": slot_start.isoformat(),
                    "display": slot_start.strftime("%A, %B %d at %I:%M %p"),
                    "duration_minutes": 60,
                })
    return slots