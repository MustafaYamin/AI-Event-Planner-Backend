import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def test_email_connection():
    smtp_server = os.environ.get("SMTP_SERVER")
    smtp_port = os.environ.get("SMTP_PORT", 587)
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    print(f"Connecting to {smtp_server}...")
    
    if not smtp_user or "your_email" in smtp_user:
        print("❌ Error: SMTP_USER is not set correctly in .env")
        return

    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = smtp_user  # Send to yourself for testing
        msg['Subject'] = "AI Event Planner - SMTP Test"
        msg.attach(MIMEText("This is a test email to verify that your AI Agent can send invitations. Success!", 'plain'))
        
        # Connect and send
        server = smtplib.SMTP(smtp_server, int(smtp_port))
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, [smtp_user], msg.as_string())
        server.quit()
        
        print(f"✅ Success! A test email has been sent to {smtp_user}.")
        print("Check your inbox (and spam folder) to confirm.")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")
        print("\nCommon issues:")
        print("1. Incorrect Gmail App Password (not your regular password).")
        print("2. Two-Factor Authentication not enabled on your Google account.")
        print("3. SMTP server/port is incorrect (use smtp.gmail.com and 587).")

if __name__ == '__main__':
    test_email_connection()
