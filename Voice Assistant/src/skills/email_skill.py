import smtplib
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formatdate, make_msgid
from typing import Optional, Dict, Tuple


class EmailSkill:
    """
    Sends emails via smtplib with support for secure TLS/SSL,
    dummy/simulation testing mode, and formatted MIME message creation.
    """

    def __init__(
        self,
        smtp_server: str = "smtp.gmail.com",
        smtp_port: int = 587,
        use_tls: bool = True,
        sender_email: Optional[str] = None,
        sender_password: Optional[str] = None,
        simulation_mode: bool = True,
        dummy_sender: str = "test_voice_assistant@example.com"
    ):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.use_tls = use_tls
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.simulation_mode = simulation_mode
        self.dummy_sender = dummy_sender

    def validate_email(self, address: str) -> bool:
        """Validates email format using regex."""
        pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
        return bool(re.match(pattern, address.strip())) if address else False

    def send_email(
        self,
        recipient: str,
        subject: str = "Voice Assistant Message",
        body: str = "Hello, this message was sent via the Python Voice Assistant."
    ) -> Tuple[bool, str]:
        """
        Constructs and dispatches an email.
        Returns (success_boolean, human_readable_status_message).
        """
        recipient = recipient.strip() if recipient else ""
        if not recipient:
            return False, "Recipient email address is missing. Please provide who to send the email to."

        # If recipient has no @, append dummy domain for test convenience
        if "@" not in recipient:
            recipient = f"{recipient}@example.com"

        if not self.validate_email(recipient):
            return False, f"'{recipient}' is not a valid email address. Please verify."

        subject = subject.strip() if subject else "Voice Assistant Message"
        body = body.strip() if body else "Sent from my Python Voice Assistant."

        from_addr = self.sender_email if (self.sender_email and not self.simulation_mode) else self.dummy_sender

        # Build MIME Message
        msg = MIMEMultipart()
        msg["From"] = from_addr
        msg["To"] = recipient
        msg["Subject"] = subject
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()
        msg.attach(MIMEText(body, "plain", "utf-8"))

        # Simulation Mode
        if self.simulation_mode or not self.sender_password:
            print("\n" + "=" * 55)
            print("📨 [SIMULATED EMAIL DISPATCH - DUMMY ACCOUNT]")
            print(f"From:    {from_addr}")
            print(f"To:      {recipient}")
            print(f"Subject: {subject}")
            print(f"Date:    {msg['Date']}")
            print("-" * 55)
            print(f"Body:\n{body}")
            print("=" * 55 + "\n")

            return (
                True,
                f"Email successfully simulated and dispatched to {recipient} with subject '{subject}'. (Simulation Mode active)"
            )

        # Live SMTP Mode
        try:
            print(f"Connecting to SMTP server {self.smtp_server}:{self.smtp_port}...")
            with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=10) as server:
                server.ehlo()
                if self.use_tls:
                    server.starttls()
                    server.ehlo()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)

            return True, f"Email successfully sent to {recipient} with subject '{subject}'."

        except smtplib.SMTPAuthenticationError:
            return False, "SMTP Authentication failed. Please check your email credentials or App Password."
        except smtplib.SMTPConnectError as e:
            return False, f"Could not connect to SMTP server {self.smtp_server}: {e}"
        except Exception as e:
            return False, f"Failed to send email due to an error: {e}"
