import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from ddgs import DDGS
from typing import List, Dict, Optional, Any

# Google Calendar Imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar.events']


def search_venues(query: str) -> List[Dict[str, str]]:
    """
    Search for venues, restaurants, or activities using DuckDuckGo.

    Args:
        query: The search query (e.g., "best Italian restaurants in New York", "parks in London").

    Returns:
        A list of dictionaries, where each dictionary contains:
        - title: The title of the search result.
        - address: A snippet of text that may contain the address or description.
        - link: The URL to the result.
        - contact: (Optional) Phone or email if found in snippet.
    """
    results = []
    print(f"[DEBUG] Searching for: {query}")
    try:
        with DDGS() as ddgs:
            # region='wt-wt' prevents location-biased results
            for r in ddgs.text(query, region='wt-wt', max_results=5):
                results.append({
                    "title": r.get('title', ''),
                    "address": r.get('body', ''),
                    "link": r.get('href', ''),
                    "contact": "See link for details"
                })
    except Exception as e:
        print(f"Error searching venues: {e}")
        return [{"error": f"Search failed: {str(e)}"}]

    return results


def get_coordinates(address: str) -> List[float]:
    """
    Get the latitude and longitude coordinates for a specific address.

    Args:
        address: The address or place name to geocode (e.g., "Eiffel Tower, Paris").

    Returns:
        A list containing [latitude, longitude] as floats. Returns [0.0, 0.0] if not found.
    """
    url = f"https://nominatim.openstreetmap.org/search?q={address}&format=json&limit=1"
    headers = {'User-Agent': 'AI-Event-Planner-Agent/1.0'}

    print(f"[DEBUG] Geocoding: {address}")
    try:
        response = requests.get(url, headers=headers)
        data = response.json()
        if data:
            return [float(data[0]['lat']), float(data[0]['lon'])]
    except Exception as e:
        print(f"Error fetching coordinates: {e}")

    return [0.0, 0.0]


def add_calendar_event(summary: str, location: str, start_time: str, end_time: str, description: str = "", time_zone: str = "UTC") -> str:
    """
    Adds an event to the user's Google Calendar.

    Args:
        summary: Title of the event.
        location: Location of the event.
        start_time: ISO 8601 format string (e.g., "2023-12-25T09:00:00").
        end_time: ISO 8601 format string.
        description: (Optional) Description or notes.
        time_zone: (Optional) IANA Time Zone string (e.g., "Asia/Karachi", "America/New_York"). Defaults to "UTC".

    Returns:
        A success message or simulation note.
    """
    print(
        f"[DEBUG] Attempting to add calendar event: {summary} in {time_zone}")

    # Check for credentials
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # If no valid credentials, simulate
    if not creds or not creds.valid:
        msg = f"[SIMULATION] Calendar event '{summary}' at '{location}' would be added from {start_time} to {end_time} ({time_zone})."
        print(msg)
        return msg

    try:
        service = build('calendar', 'v3', credentials=creds)
        event = {
            'summary': summary,
            'location': location,
            'description': description,
            'start': {'dateTime': start_time, 'timeZone': time_zone},
            'end': {'dateTime': end_time, 'timeZone': time_zone},
        }

        event = service.events().insert(calendarId='primary', body=event).execute()
        return f"Event created: {event.get('htmlLink')}"
    except Exception as e:
        return f"Failed to add calendar event: {str(e)}"


def send_email_invite(recipients: List[str], subject: str, body: str) -> str:
    """
    Sends an email invitation to a list of recipients.

    Args:
        recipients: List of email addresses.
        subject: Email subject.
        body: Email body (plain text or HTML).

    Returns:
        Status message.
    """
    print(f"[DEBUG] Preparing to email: {recipients}")

    smtp_server = os.environ.get("SMTP_SERVER")
    smtp_port = os.environ.get("SMTP_PORT", 587)
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    # Simulate if credentials missing
    if not smtp_server or not smtp_user:
        msg = f"[SIMULATION] Email '{subject}' would be sent to {recipients}."
        print(msg)
        return msg

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = ", ".join(recipients)
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(smtp_server, int(smtp_port))
        server.starttls()
        server.login(smtp_user, smtp_pass)
        text = msg.as_string()
        server.sendmail(smtp_user, recipients, text)
        server.quit()
        return f"Email sent to {len(recipients)} recipients."
    except Exception as e:
        return f"Failed to send email: {str(e)}"
