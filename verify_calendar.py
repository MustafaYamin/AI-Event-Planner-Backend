import os
import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

# The same scope we used for generating the token
SCOPES = ['https://www.googleapis.com/auth/calendar.events']

def test_calendar_connection():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Token expired. Attempting refresh...")
            creds.refresh(Request())
        else:
            print("❌ Error: No valid 'token.json' found. Please run 'get_google_token.py' first.")
            return

    try:
        service = build('calendar', 'v3', credentials=creds)

        # Call the Calendar API to list the next 5 events
        print("Connecting to Google Calendar API...")
        now = datetime.datetime.utcnow().isoformat() + 'Z'  # 'Z' indicates UTC time
        events_result = service.events().list(calendarId='primary', timeMin=now,
                                              maxResults=5, singleEvents=True,
                                              orderBy='startTime').execute()
        events = events_result.get('items', [])

        print("\n✅ Success! Connection established.")
        if not events:
            print("No upcoming events found (but connection is working).")
        else:
            print("Your next 5 upcoming events:")
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                print(f"- {start}: {event.get('summary')}")
        
        print("\nAgent Status: READY. The Event Organizer can now create events for you.")

    except Exception as e:
        print(f"❌ Failed to connect to Calendar API: {e}")

if __name__ == '__main__':
    test_calendar_connection()
