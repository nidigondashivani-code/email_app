"""
IMAP Service to fetch real, original emails live from Gmail IMAP server (imap.gmail.com:993).
"""

import imaplib
import email
from email.header import decode_header
from django.utils import timezone
from datetime import datetime
import re

from ..models import Email, Folder, EmailAccount
from .ml_spam_service import EmailClassifierML

class IMAPEmailFetcher:

    @staticmethod
    def clean_header_text(text):
        if not text:
            return ""
        decoded_list = decode_header(text)
        header_parts = []
        for content, encoding in decoded_list:
            if isinstance(content, bytes):
                try:
                    header_parts.append(content.decode(encoding or 'utf-8', errors='ignore'))
                except Exception:
                    header_parts.append(content.decode('latin-1', errors='ignore'))
            else:
                header_parts.append(str(content))
        return "".join(header_parts)

    @staticmethod
    def get_email_body(msg):
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode('utf-8', errors='ignore')
                            break
                    except Exception:
                        pass
                elif content_type == "text/html" and not body and "attachment" not in content_disposition:
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            html_text = payload.decode('utf-8', errors='ignore')
                            # Clean HTML tags to text snippet
                            body = re.sub('<[^<]+?>', '', html_text)
                    except Exception:
                        pass
        else:
            try:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode('utf-8', errors='ignore')
            except Exception:
                pass

        return body.strip()

    @classmethod
    def fetch_live_gmail_emails(cls, user, email_account=None, limit=15):
        """
        Connects to imap.gmail.com over SSL and imports the latest original emails into DB.
        """
        if not email_account:
            email_account = EmailAccount.objects.filter(user=user, provider='GMAIL', is_active=True).first()

        if not email_account or not email_account.email_address or not email_account.password:
            return 0

        email_addr = email_account.email_address
        password = email_account.password.replace(' ', '')

        inbox_folder, _ = Folder.objects.get_or_create(user=user, system_type='INBOX', defaults={'name': 'Inbox', 'icon': 'bi-inbox'})

        try:
            # 1. Connect to Gmail IMAP SSL
            mail = imaplib.IMAP4_SSL('imap.gmail.com', 993)
            mail.login(email_addr, password)
            mail.select('INBOX')

            # 2. Search for recent emails
            status, messages = mail.search(None, 'ALL')
            if status != 'OK':
                return 0

            mail_ids = messages[0].split()
            latest_ids = mail_ids[-limit:] if len(mail_ids) >= limit else mail_ids

            imported_count = 0
            # Iterate backwards (latest first)
            for m_id in reversed(latest_ids):
                status, msg_data = mail.fetch(m_id, '(RFC822)')
                if status != 'OK':
                    continue

                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        raw_subject = msg.get("Subject", "(No Subject)")
                        subject = cls.clean_header_text(raw_subject)

                        raw_sender = msg.get("From", "Unknown Sender")
                        sender = cls.clean_header_text(raw_sender)

                        body = cls.get_email_body(msg)

                        # Check if already imported
                        existing = Email.objects.filter(user=user, sender=sender[:250], subject=subject[:250]).first()
                        if not existing:
                            # Run ML Spam & Category Classifier
                            ml_res = EmailClassifierML.classify_email(subject, body)
                            
                            Email.objects.create(
                                user=user,
                                account=email_account,
                                sender=sender[:255],
                                recipient=email_addr,
                                subject=subject[:255] or "(No Subject)",
                                body=body or "No content preview available.",
                                folder=inbox_folder,
                                category=ml_res['category'],
                                is_spam=ml_res['is_spam'],
                                is_read=False,
                                status='RECEIVED'
                            )
                            imported_count += 1

            mail.logout()
            return imported_count
        except Exception as e:
            print(f"IMAP Fetch Warning ({email_addr}): {e}")
            return 0
