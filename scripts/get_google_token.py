import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar.events']

def main():
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists('token.json'):
        print("Existing token.json found.")
        return

    if not os.path.exists('credentials.json'):
        print("❌ Error: 'credentials.json' not found.")
        print("Please download it from Google Cloud Console and place it in this directory.")
        return

    print("Requesting browser authorization...")
    flow = InstalledAppFlow.from_client_secrets_file(
        'credentials.json', SCOPES)
    
    # Opens a local server to listen for the auth callback
    creds = flow.run_local_server(port=0)

    # Save the credentials for the next run
    with open('token.json', 'w') as token:
        token.write(creds.to_json())
    
    print("✅ Success! 'token.json' created.")
    print("The Agent can now access your Google Calendar.")

if __name__ == '__main__':
    main()
