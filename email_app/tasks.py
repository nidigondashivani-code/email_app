from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Email
from .services.email_engine import EmailEngine

@shared_task
def send_scheduled_emails_task():
    """Celery task: checks for emails scheduled to be sent now and dispatches them."""
    now = timezone.now()
    scheduled_emails = Email.objects.filter(
        is_scheduled=True,
        scheduled_at__lte=now,
        status='SCHEDULED'
    )
    sent_count = 0
    for email_obj in scheduled_emails:
        email_obj.is_scheduled = False
        dispatched = EmailEngine.dispatch_real_smtp(email_obj)
        if dispatched:
            sent_count += 1
    return f"Dispatched {sent_count} scheduled emails."

@shared_task
def cleanup_trash_emails_task():
    """Celery task: permanently deletes emails that have been in Trash for over 30 days."""
    cutoff_date = timezone.now() - timedelta(days=30)
    old_trash = Email.objects.filter(is_trash=True, trashed_at__lte=cutoff_date)
    count = old_trash.count()
    old_trash.delete()
    return f"Purged {count} expired trash emails."
