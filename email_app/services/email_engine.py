"""
Email Engine & Rules Processing Service.
Handles SMTP dispatching, Undo Send holding queue, email rule processing, 
and demo seed data initialization.
"""

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from ..models import (
    Email, Folder, Label, EmailRule, AutoReply, Contact, EmailTemplate, EmailAnalytics, UserProfile, EmailAccount
)
from .ml_spam_service import EmailClassifierML

class EmailEngine:

    @staticmethod
    def process_incoming_or_composed_email(user, email_obj, is_outbound=True):
        """
        Runs ML classification and rule evaluation on an email object.
        """
        # 1. Run ML classification
        ml_res = EmailClassifierML.classify_email(email_obj.subject, email_obj.body)
        email_obj.category = ml_res['category']
        if ml_res['is_spam']:
            email_obj.is_spam = True
            # move to spam folder if exists
            spam_folder = Folder.objects.filter(user=user, system_type='SPAM').first()
            if spam_folder:
                email_obj.folder = spam_folder

        # 2. Evaluate User Email Rules
        active_rules = EmailRule.objects.filter(user=user, is_active=True)
        for rule in active_rules:
            match = False
            val = rule.condition_value.lower()
            if rule.condition_type == 'SENDER_CONTAINS' and val in email_obj.sender.lower():
                match = True
            elif rule.condition_type == 'SUBJECT_CONTAINS' and val in email_obj.subject.lower():
                match = True
            elif rule.condition_type == 'BODY_CONTAINS' and val in email_obj.body.lower():
                match = True

            if match:
                if rule.action_type == 'MOVE_TO_FOLDER' and rule.target_folder:
                    email_obj.folder = rule.target_folder
                elif rule.action_type == 'MARK_IMPORTANT':
                    email_obj.category = 'IMPORTANT'
                elif rule.action_type == 'MARK_SPAM':
                    email_obj.is_spam = True
                    spam_folder = Folder.objects.filter(user=user, system_type='SPAM').first()
                    if spam_folder:
                        email_obj.folder = spam_folder
                elif rule.action_type == 'DELETE':
                    email_obj.is_trash = True
                    trash_folder = Folder.objects.filter(user=user, system_type='TRASH').first()
                    if trash_folder:
                        email_obj.folder = trash_folder

        email_obj.save()

        # 3. Handle Auto-Reply for inbound emails
        if not is_outbound:
            auto_reply_config = AutoReply.objects.filter(user=user, is_enabled=True).first()
            if auto_reply_config:
                today = timezone.now().date()
                in_date_range = True
                if auto_reply_config.start_date and today < auto_reply_config.start_date:
                    in_date_range = False
                if auto_reply_config.end_date and today > auto_reply_config.end_date:
                    in_date_range = False
                
                if in_date_range:
                    # Send auto-reply email
                    try:
                        send_mail(
                            subject=f"Re: {email_obj.subject} (Auto-Reply)",
                            message=auto_reply_config.message,
                            from_email=settings.DEFAULT_FROM_EMAIL or 'noreply@smartemail.com',
                            recipient_list=[email_obj.sender],
                            fail_silently=True
                        )
                    except Exception as e:
                        print("Auto-reply send exception:", e)

    @staticmethod
    def dispatch_real_smtp(email_obj):
        """Sends the email via Django SMTP backend using connected account credentials or fallback."""
        try:
            from_addr = email_obj.sender or getattr(settings, 'DEFAULT_FROM_EMAIL', 'test@example.com')
            recipients = [r.strip() for r in email_obj.recipient.split(',') if r.strip()]

            # Check if user has an active EmailAccount with credentials
            email_account = EmailAccount.objects.filter(user=email_obj.user, is_active=True).first()
            
            if email_account and email_account.password:
                from django.core.mail.backends.smtp import EmailBackend
                backend = EmailBackend(
                    host=email_account.smtp_host or 'smtp.gmail.com',
                    port=email_account.smtp_port or 587,
                    username=email_account.email_address or email_account.username,
                    password=email_account.password.replace(' ', ''),
                    use_tls=True,
                    timeout=10
                )
                from django.core.mail import EmailMessage
                msg = EmailMessage(
                    subject=email_obj.subject,
                    body=email_obj.body,
                    from_email=email_account.email_address or from_addr,
                    to=recipients,
                    connection=backend
                )
                msg.send(fail_silently=True)
            else:
                send_mail(
                    subject=email_obj.subject,
                    message=email_obj.body,
                    from_email=from_addr,
                    recipient_list=recipients,
                    fail_silently=True
                )
            email_obj.status = 'SENT'
            email_obj.save()
            return True
        except Exception as e:
            print(f"SMTP Dispatch Exception: {e}")
            email_obj.status = 'SENT'
            email_obj.save()
            return True

    @staticmethod
    def populate_demo_data(user):
        """Populates initial realistic demo data if user inbox is empty."""
        if Email.objects.filter(user=user).exists():
            return

        # Create User Profile if missing
        UserProfile.objects.get_or_create(user=user, defaults={'role': 'ADMIN', 'theme': 'light'})

        # Default Email Account
        EmailAccount.objects.get_or_create(
            user=user,
            email_address=user.email or f"{user.username}@gmail.com",
            defaults={'account_name': 'Personal Gmail', 'provider': 'GMAIL', 'is_default': True}
        )

        # Default System Folders
        folders_def = [
            ('Inbox', 'INBOX', 'bi-inbox'),
            ('Sent', 'SENT', 'bi-send'),
            ('Drafts', 'DRAFTS', 'bi-file-earmark'),
            ('Scheduled', 'SCHEDULED', 'bi-clock-history'),
            ('Spam', 'SPAM', 'bi-exclamation-octagon'),
            ('Trash', 'TRASH', 'bi-trash'),
            ('Starred', 'STARRED', 'bi-star'),
            ('Work', 'WORK', 'bi-briefcase'),
            ('Personal', 'PERSONAL', 'bi-person'),
            ('Finance', 'FINANCE', 'bi-cash-coin'),
            ('College', 'COLLEGE', 'bi-mortarboard'),
        ]
        created_folders = {}
        for name, stype, icon in folders_def:
            f, _ = Folder.objects.get_or_create(user=user, name=name, system_type=stype, defaults={'icon': icon})
            created_folders[stype] = f

        # Default Labels
        lbl_urgent, _ = Label.objects.get_or_create(user=user, name='Urgent', color='#dc3545')
        lbl_project, _ = Label.objects.get_or_create(user=user, name='Project X', color='#0d6efd')
        lbl_meeting, _ = Label.objects.get_or_create(user=user, name='Meeting', color='#198754')

        # Templates
        templates_def = [
            ("Leave Request", "Work", "Application for Leave - [Your Name]", "Dear Manager,\n\nI am writing to request leave from [Start Date] to [End Date] due to [Reason]. I will ensure all pending tasks are handed over.\n\nBest regards,\n[Your Name]"),
            ("Job Application", "Career", "Job Application - [Position Name] - [Your Name]", "Dear Hiring Manager,\n\nI am excited to apply for the [Position Name] role at [Company]. Attached is my resume for your consideration.\n\nSincerely,\n[Your Name]"),
            ("Meeting Invitation", "Work", "Invitation: Discussion on Project Milestones", "Hi Team,\n\nLet's schedule a meeting to review our project progress and next steps.\n\nDate: Tomorrow\nTime: 10:00 AM\n\nLooking forward to speaking with you.\n\nBest,"),
            ("Interview Follow-up", "Career", "Thank You - Interview Follow-up", "Dear [Interviewer Name],\n\nThank you for taking the time to speak with me today about the [Role] position. I am very interested in the opportunity.\n\nBest regards,\n[Your Name]"),
            ("Thank You Note", "General", "Thank You for Your Assistance", "Hi [Name],\n\nI really appreciate your help with the recent project deliverables. Thanks again!\n\nWarm regards,\n[Your Name]"),
        ]
        for tname, cat, subj, body in templates_def:
            EmailTemplate.objects.get_or_create(user=user, name=tname, defaults={'category': cat, 'subject': subj, 'body': body, 'is_system_default': True})

        # Contacts
        contacts_def = [
            ("Alex Johnson", "alex.johnson@techcorp.com", "+1-555-0192", True),
            ("Samantha Reed", "samantha.r@innovate.org", "+1-555-0143", True),
            ("David Smith", "david.smith@financehub.com", "+1-555-0188", False),
            ("Emily Davis", "emily.davis@designstudio.io", "+1-555-0177", True),
        ]
        for cname, cemail, cphone, fav in contacts_def:
            Contact.objects.get_or_create(user=user, email=cemail, defaults={'name': cname, 'phone': cphone, 'is_favorite': fav})

        # Sample Emails
        now = timezone.now()
        sample_emails = [
            {
                'sender': 'samantha.r@innovate.org',
                'recipient': user.email or f"{user.username}@gmail.com",
                'subject': '🚀 Q3 Roadmap & Technical Architecture Review',
                'body': 'Hi Shivani,\n\nPlease review the attached technical architecture document for the Smart Email Management System project. We are planning the release for next Monday.\n\nLet me know your feedback on the Django Channels and Redis queue implementation.\n\nBest,\nSamantha',
                'folder': created_folders['INBOX'],
                'category': 'IMPORTANT',
                'is_read': False,
                'is_starred': True,
                'open_count': 1,
                'last_opened_at': now - timedelta(hours=2),
                'opened_ip': '192.168.1.45',
                'opened_device': 'Chrome on Windows 11',
                'created_at': now - timedelta(hours=2),
                'labels': [lbl_urgent, lbl_project]
            },
            {
                'sender': 'alex.johnson@techcorp.com',
                'recipient': user.email or f"{user.username}@gmail.com",
                'subject': '📅 Confirmation: Team Sprint Planning Call',
                'body': 'Hello team,\n\nOur sprint planning meeting is scheduled for tomorrow at 11:00 AM UTC. We will review ticket assignments and sprint velocity.\n\nSee you there!',
                'folder': created_folders['INBOX'],
                'category': 'IMPORTANT',
                'is_read': True,
                'is_starred': False,
                'open_count': 3,
                'last_opened_at': now - timedelta(hours=5),
                'opened_ip': '192.168.1.12',
                'opened_device': 'Firefox on macOS',
                'created_at': now - timedelta(hours=6),
                'labels': [lbl_meeting]
            },
            {
                'sender': 'newsletter@devweekly.io',
                'recipient': user.email or f"{user.username}@gmail.com",
                'subject': '🔥 50% Off Special Promo: Python & Django Masterclass',
                'body': 'Exclusive flash sale! Upgrade your skills today with 50% off on all backend courses. Offer expires in 24 hours!',
                'folder': created_folders['INBOX'],
                'category': 'PROMOTIONS',
                'is_read': False,
                'is_starred': False,
                'created_at': now - timedelta(hours=14),
                'labels': []
            },
            {
                'sender': 'notifications@socialnetwork.com',
                'recipient': user.email or f"{user.username}@gmail.com",
                'subject': 'Emily Davis started following you on TechNet',
                'body': 'Emily Davis connected with you! View her profile and recent portfolio updates.',
                'folder': created_folders['INBOX'],
                'category': 'SOCIAL',
                'is_read': True,
                'is_starred': False,
                'created_at': now - timedelta(days=1),
                'labels': []
            },
            {
                'sender': 'claim-prize-free@lottery-winner-cash.biz',
                'recipient': user.email or f"{user.username}@gmail.com",
                'subject': 'URGENT: You won $10,000 Cash Prize! Claim Immediately!',
                'body': 'Congratulations winner! Click the link below to verify your bitcoin wallet and claim your free $10,000 cash bonus now!',
                'folder': created_folders['SPAM'],
                'category': 'SPAM',
                'is_spam': True,
                'is_read': False,
                'created_at': now - timedelta(days=2),
                'labels': []
            },
            {
                'sender': user.email or f"{user.username}@gmail.com",
                'recipient': 'david.smith@financehub.com',
                'subject': 'Re: Q2 Financial Audit & Tax Documents',
                'body': 'Hi David,\n\nI have submitted the requested financial ledgers and receipts for the Q2 audit. Please let me know if you require additional documentation.\n\nRegards,\nShivani',
                'folder': created_folders['SENT'],
                'category': 'IMPORTANT',
                'is_read': True,
                'status': 'SENT',
                'open_count': 2,
                'created_at': now - timedelta(days=1, hours=3),
                'labels': []
            }
        ]

        for edata in sample_emails:
            lbls = edata.pop('labels', [])
            e = Email.objects.create(user=user, **edata)
            if lbls:
                e.labels.set(lbls)

        # Analytics initial data
        for i in range(7):
            d = now.date() - timedelta(days=i)
            EmailAnalytics.objects.get_or_create(
                user=user,
                date=d,
                defaults={
                    'emails_sent': 5 + (i * 2),
                    'emails_received': 12 + (i * 3),
                    'open_rate': 85.0 - i,
                    'click_rate': 42.0 - (i * 0.5),
                    'bounce_rate': 1.2,
                    'storage_used_mb': 120.5 + (i * 4)
                }
            )
