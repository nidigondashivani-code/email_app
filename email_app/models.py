import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('USER', 'User'),
        ('MODERATOR', 'Moderator'),
    )
    THEME_CHOICES = (
        ('light', 'Light Mode'),
        ('dark', 'Dark Mode'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER')
    is_2fa_enabled = models.BooleanField(default=False)
    otp_secret = models.CharField(max_length=32, blank=True, null=True)
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='light')
    signature = models.TextField(blank=True, default='')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class EmailAccount(models.Model):
    PROVIDER_CHOICES = (
        ('GMAIL', 'Gmail'),
        ('OUTLOOK', 'Outlook'),
        ('YAHOO', 'Yahoo'),
        ('CUSTOM', 'Custom SMTP'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_accounts')
    account_name = models.CharField(max_length=100)
    email_address = models.EmailField()
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default='GMAIL')
    smtp_host = models.CharField(max_length=100, default='smtp.gmail.com')
    smtp_port = models.IntegerField(default=587)
    username = models.CharField(max_length=150, blank=True, default='')
    password = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.account_name} <{self.email_address}>"


class Folder(models.Model):
    SYSTEM_FOLDERS = (
        ('INBOX', 'Inbox'),
        ('SENT', 'Sent'),
        ('DRAFTS', 'Drafts'),
        ('SCHEDULED', 'Scheduled'),
        ('SPAM', 'Spam'),
        ('TRASH', 'Trash'),
        ('STARRED', 'Starred'),
        ('WORK', 'Work'),
        ('PERSONAL', 'Personal'),
        ('FINANCE', 'Finance'),
        ('COLLEGE', 'College'),
        ('CUSTOM', 'Custom'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='folders')
    name = models.CharField(max_length=50)
    system_type = models.CharField(max_length=20, choices=SYSTEM_FOLDERS, default='CUSTOM')
    icon = models.CharField(max_length=50, default='bi-folder')

    def __str__(self):
        return f"{self.name} ({self.user.username})"


class Label(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='labels')
    name = models.CharField(max_length=50)
    color = models.CharField(max_length=20, default='#0d6efd')

    def __str__(self):
        return self.name


class Email(models.Model):
    CATEGORY_CHOICES = (
        ('IMPORTANT', 'Important'),
        ('SOCIAL', 'Social'),
        ('PROMOTIONS', 'Promotions'),
        ('SPAM', 'Spam'),
    )
    STATUS_CHOICES = (
        ('DRAFT', 'Draft'),
        ('SENT', 'Sent'),
        ('SCHEDULED', 'Scheduled'),
        ('HOLDING_UNDO', 'Holding Undo'),
        ('FAILED', 'Failed'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='emails')
    account = models.ForeignKey(EmailAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='emails')
    sender = models.EmailField()
    recipient = models.CharField(max_length=255)
    cc = models.TextField(blank=True, default='')
    bcc = models.TextField(blank=True, default='')
    subject = models.CharField(max_length=255, default='(No Subject)')
    body = models.TextField(blank=True, default='')
    
    thread_id = models.CharField(max_length=64, default=uuid.uuid4)
    parent_email = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies')
    
    folder = models.ForeignKey(Folder, on_delete=models.SET_NULL, null=True, blank=True, related_name='emails')
    labels = models.ManyToManyField(Label, blank=True, related_name='emails')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='IMPORTANT')
    
    is_read = models.BooleanField(default=False)
    is_starred = models.BooleanField(default=False)
    is_draft = models.BooleanField(default=False)
    is_scheduled = models.BooleanField(default=False)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    is_spam = models.BooleanField(default=False)
    is_trash = models.BooleanField(default=False)
    trashed_at = models.DateTimeField(null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SENT')
    undo_until = models.DateTimeField(null=True, blank=True)
    
    # Read receipts analytics
    open_count = models.IntegerField(default=0)
    last_opened_at = models.DateTimeField(null=True, blank=True)
    opened_ip = models.CharField(max_length=50, blank=True, null=True)
    opened_device = models.CharField(max_length=150, blank=True, null=True)
    
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subject} - {self.sender} -> {self.recipient}"


class Attachment(models.Model):
    email = models.ForeignKey(Email, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='attachments/')
    filename = models.CharField(max_length=255)
    file_size = models.IntegerField(default=0)
    content_type = models.CharField(max_length=100, default='application/octet-stream')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


class EmailTemplate(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='templates')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, default='General')
    subject = models.CharField(max_length=255)
    body = models.TextField()
    is_system_default = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contacts')
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True, default='')
    avatar = models.CharField(max_length=255, blank=True, default='')
    notes = models.TextField(blank=True, default='')
    is_favorite = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} <{self.email}>"


class ContactGroup(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contact_groups')
    name = models.CharField(max_length=50)
    contacts = models.ManyToManyField(Contact, related_name='groups')

    def __str__(self):
        return self.name


class CalendarEvent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calendar_events')
    email = models.ForeignKey(Email, on_delete=models.SET_NULL, null=True, blank=True, related_name='calendar_events')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    location = models.CharField(max_length=200, blank=True, default='')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.start_time.strftime('%Y-%m-%d %H:%M')})"


class EmailRule(models.Model):
    CONDITION_CHOICES = (
        ('SENDER_CONTAINS', 'Sender Contains'),
        ('SUBJECT_CONTAINS', 'Subject Contains'),
        ('BODY_CONTAINS', 'Body Contains'),
    )
    ACTION_CHOICES = (
        ('MOVE_TO_FOLDER', 'Move to Folder'),
        ('MARK_IMPORTANT', 'Mark as Important'),
        ('MARK_SPAM', 'Mark as Spam'),
        ('DELETE', 'Delete Email'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_rules')
    name = models.CharField(max_length=100)
    condition_type = models.CharField(max_length=30, choices=CONDITION_CHOICES)
    condition_value = models.CharField(max_length=255)
    action_type = models.CharField(max_length=30, choices=ACTION_CHOICES)
    target_folder = models.ForeignKey(Folder, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Rule: {self.name}"


class AutoReply(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='auto_reply')
    is_enabled = models.BooleanField(default=False)
    subject = models.CharField(max_length=255, default='Out of Office Auto-Reply')
    message = models.TextField(default='Thank you for reaching out. I am currently out of office and will respond as soon as possible.')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"AutoReply for {self.user.username} (Enabled: {self.is_enabled})"


class EmailAnalytics(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='analytics')
    date = models.DateField()
    emails_sent = models.IntegerField(default=0)
    emails_received = models.IntegerField(default=0)
    open_rate = models.FloatField(default=0.0)
    click_rate = models.FloatField(default=0.0)
    bounce_rate = models.FloatField(default=0.0)
    storage_used_mb = models.FloatField(default=0.0)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"Analytics {self.user.username} on {self.date}"
