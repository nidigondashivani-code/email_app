from django.shortcuts import render
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

def dashboard_view(request):
    """Renders the main Smart Email Management System web dashboard."""
    return render(request, 'index.html')

def login_view(request):
    """Renders the dedicated Connect Gmail & Login page."""
    return render(request, 'login.html')

def admin_portal_view(request):
    """Renders the dedicated Custom Admin Control Center page."""
    return render(request, 'admin_portal.html')

@csrf_exempt
def send_email(req):
    if req.method == 'POST':
        recipient = req.POST.get('recipient')
        result = send_mail(
            subject="Test Email from Django",
            message="Hello, this email is sent using django",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        return HttpResponse(f"Email Sent Successfully:{recipient}:{result}")
    return render(req, 'send_email.html')
