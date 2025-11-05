# tools/google_calendar.py
"""
Google Calendar integration tools.
"""
import os
from datetime import datetime, timedelta
from typing import Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from core.config import settings
from core.logger import log


class GoogleCalendarClient:
    """Client for Google Calendar API."""

    def __init__(self):
        self.service = None
        self._init_service()

    def _init_service(self):
        """Initialize Google Calendar service with OAuth."""
        creds = None

        # Check if token.json exists
        if os.path.exists(settings.google_token_json):
            creds = Credentials.from_authorized_user_file(
                settings.google_token_json,
                scopes=[settings.google_calendar_scopes]
            )

        # If credentials invalid or don't exist, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                log.info("Refreshing Google Calendar credentials")
                creds.refresh(Request())
            else:
                if not os.path.exists(settings.google_oauth_client_json):
                    log.warning(f"Google OAuth credentials not found: {settings.google_oauth_client_json}")
                    return

                log.info("Starting Google Calendar OAuth flow")
                flow = InstalledAppFlow.from_client_secrets_file(
                    settings.google_oauth_client_json,
                    scopes=[settings.google_calendar_scopes]
                )
                creds = flow.run_local_server(port=0)

            # Save credentials for future use
            with open(settings.google_token_json, 'w') as token:
                token.write(creds.to_json())

        try:
            self.service = build('calendar', 'v3', credentials=creds)
            log.info("Google Calendar service initialized")
        except Exception as e:
            log.error(f"Failed to initialize Google Calendar service: {e}")
            self.service = None

    async def list_events(self, days: int = 7) -> str:
        """
        List upcoming events for the next N days.

        Args:
            days: Number of days to look ahead (default: 7)

        Returns:
            Formatted string with event list
        """
        if not self.service:
            return "Error: Google Calendar no está configurado. Por favor configura las credenciales."

        try:
            now = datetime.utcnow()
            time_min = now.isoformat() + 'Z'
            time_max = (now + timedelta(days=days)).isoformat() + 'Z'

            log.info(f"Fetching calendar events from {time_min} to {time_max}")

            events_result = self.service.events().list(
                calendarId=settings.default_calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=20,
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])

            if not events:
                return f"No hay eventos programados para los próximos {days} días."

            # Format events
            result_lines = [f"Eventos para los próximos {days} días:\n"]
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                summary = event.get('summary', 'Sin título')
                location = event.get('location', '')

                # Parse datetime
                try:
                    if 'T' in start:
                        dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                        date_str = dt.strftime('%d/%m/%Y %H:%M')
                    else:
                        dt = datetime.fromisoformat(start)
                        date_str = dt.strftime('%d/%m/%Y')
                except Exception:
                    date_str = start

                event_str = f"• {date_str} - {summary}"
                if location:
                    event_str += f" ({location})"
                result_lines.append(event_str)

            return "\n".join(result_lines)

        except HttpError as e:
            log.error(f"Google Calendar API error: {e}")
            return f"Error al obtener eventos: {e}"
        except Exception as e:
            log.error(f"Calendar list error: {e}")
            return f"Error inesperado: {e}"

    async def create_event(
        self,
        title: str,
        start: str,
        end: str,
        location: Optional[str] = None,
        description: Optional[str] = None,
    ) -> str:
        """
        Create a new calendar event.

        Args:
            title: Event title
            start: Start time in ISO format (e.g., "2024-01-15T10:00:00-06:00")
            end: End time in ISO format
            location: Optional location
            description: Optional description

        Returns:
            Success message with event link
        """
        if not self.service:
            return "Error: Google Calendar no está configurado."

        try:
            event = {
                'summary': title,
                'start': {
                    'dateTime': start,
                    'timeZone': 'America/Costa_Rica',
                },
                'end': {
                    'dateTime': end,
                    'timeZone': 'America/Costa_Rica',
                },
            }

            if location:
                event['location'] = location

            if description:
                event['description'] = description

            log.info(f"Creating calendar event: {title}")

            created_event = self.service.events().insert(
                calendarId=settings.default_calendar_id,
                body=event
            ).execute()

            event_link = created_event.get('htmlLink', '')
            event_id = created_event.get('id', '')

            return f"✓ Evento creado: {title}\nFecha: {start}\n{event_link}"

        except HttpError as e:
            log.error(f"Google Calendar API error: {e}")
            return f"Error al crear evento: {e}"
        except Exception as e:
            log.error(f"Calendar create error: {e}")
            return f"Error inesperado: {e}"


# Global calendar client
calendar_client = GoogleCalendarClient()


# Tool functions for registry
async def calendar_list(days: int = 7) -> str:
    """List upcoming calendar events."""
    return await calendar_client.list_events(days)


async def calendar_create(
    title: str,
    start: str,
    end: str,
    location: Optional[str] = None,
    description: Optional[str] = None,
) -> str:
    """Create a new calendar event."""
    return await calendar_client.create_event(title, start, end, location, description)
