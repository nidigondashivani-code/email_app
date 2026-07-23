from django.shortcuts import render
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def send_email(req):
    if req.method=='POST':
        recipient = req.POST.get('recipient')
        result=send_mail(
            subject="Test Email from Django",
            message="Hello,this email is sent using django",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        print("send_mail result:",result)
        return HttpResponse(f"Email Sent Successfully:{recipient}:{result}")
    return render(req,'send_email.html')


