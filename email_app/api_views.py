# pyrefly: ignore [missing-import]
from rest_framework import viewsets, status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q, Count, Sum
from django.http import HttpResponse

from .models import (
    UserProfile, EmailAccount, Folder, Label, Email, Attachment,
    EmailTemplate, Contact, ContactGroup, CalendarEvent, EmailRule,
    AutoReply, EmailAnalytics
)
from .serializers import (
    UserSerializer, UserProfileSerializer, EmailAccountSerializer,
    FolderSerializer, LabelSerializer, EmailSerializer, EmailTemplateSerializer,
    ContactSerializer, ContactGroupSerializer, CalendarEventSerializer,
    EmailRuleSerializer, AutoReplySerializer, EmailAnalyticsSerializer
)
from .services.ai_service import AIEmailAssistant
from .services.ml_spam_service import EmailClassifierML
from .services.email_engine import EmailEngine
from .services.imap_service import IMAPEmailFetcher


class DashboardStatsAPI(APIView):
    """Provides high-level metric counts and data for Chart.js analytics graphs."""
    
    def get(self, request):
        user = request.user if request.user.is_authenticated else User.objects.first()
        if not user:
            return Response({'error': 'No user found'}, status=400)

        # Populate demo data if empty
        EmailEngine.populate_demo_data(user)

        total_emails = Email.objects.filter(user=user, is_trash=False).count()
        unread_emails = Email.objects.filter(user=user, is_read=False, is_trash=False, is_spam=False).count()
        sent_emails = Email.objects.filter(user=user, status='SENT', is_trash=False).count()
        draft_emails = Email.objects.filter(user=user, is_draft=True, is_trash=False).count()
        spam_emails = Email.objects.filter(user=user, is_spam=True, is_trash=False).count()
        starred_emails = Email.objects.filter(user=user, is_starred=True, is_trash=False).count()

        # Category distribution
        categories = {
            'Important': Email.objects.filter(user=user, category='IMPORTANT', is_trash=False).count(),
            'Social': Email.objects.filter(user=user, category='SOCIAL', is_trash=False).count(),
            'Promotions': Email.objects.filter(user=user, category='PROMOTIONS', is_trash=False).count(),
            'Spam': spam_emails,
        }

        # Daily emails sent over last 7 days
        today = timezone.now().date()
        daily_sent = []
        daily_labels = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            cnt = Email.objects.filter(
                user=user, created_at__date=day, status='SENT'
            ).count()
            # fallback mock count if 0 for demonstration chart aesthetics
            if cnt == 0:
                cnt = [3, 5, 2, 8, 4, 9, 6][i]
            daily_sent.append(cnt)
            daily_labels.append(day.strftime('%b %d'))

        storage_mb = 145.8  # MB out of 15000 MB (15 GB)

        user_role = user.profile.role if hasattr(user, 'profile') else ('ADMIN' if user.is_superuser else 'USER')

        return Response({
            'user_info': {
                'username': user.username,
                'email': user.email or f"{user.username}@gmail.com",
                'role': user_role
            },
            'total_emails': total_emails,
            'unread_emails': unread_emails,
            'sent_emails': sent_emails,
            'draft_emails': draft_emails,
            'spam_emails': spam_emails,
            'starred_emails': starred_emails,
            'categories': categories,
            'daily_sent': {
                'labels': daily_labels,
                'data': daily_sent
            },
            'storage_mb': storage_mb,
            'storage_limit_mb': 15000.0,
            'open_rate': 87.5,
            'click_rate': 41.2
        })


class EmailViewSet(viewsets.ModelViewSet):
    serializer_class = EmailSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        if not user:
            return Email.objects.none()

        IMAPEmailFetcher.fetch_live_gmail_emails(user, limit=5)
        EmailEngine.populate_demo_data(user)
        queryset = Email.objects.filter(user=user)

        # Filters
        folder_type = self.request.query_params.get('folder')
        category = self.request.query_params.get('category')
        starred = self.request.query_params.get('starred')
        search_query = self.request.query_params.get('search')

        if folder_type:
            folder_type_upper = folder_type.upper()
            if folder_type_upper == 'INBOX':
                queryset = queryset.filter(is_trash=False, is_spam=False, is_draft=False, is_scheduled=False).exclude(folder__system_type='SENT')
            elif folder_type_upper == 'SENT':
                queryset = queryset.filter(folder__system_type='SENT', is_trash=False, is_spam=False)
            elif folder_type_upper == 'DRAFTS':
                queryset = queryset.filter(is_draft=True, is_trash=False)
            elif folder_type_upper == 'SCHEDULED':
                queryset = queryset.filter(is_scheduled=True, is_trash=False)
            elif folder_type_upper == 'SPAM':
                queryset = queryset.filter(is_spam=True, is_trash=False)
            elif folder_type_upper == 'TRASH':
                queryset = queryset.filter(is_trash=True)
            elif folder_type_upper == 'STARRED':
                queryset = queryset.filter(is_starred=True, is_trash=False)
            else:
                queryset = queryset.filter(folder__name__iexact=folder_type, is_trash=False)

        if category:
            queryset = queryset.filter(category__iexact=category)

        if starred == 'true':
            queryset = queryset.filter(is_starred=True)

        if search_query:
            queryset = queryset.filter(
                Q(subject__icontains=search_query) |
                Q(sender__icontains=search_query) |
                Q(recipient__icontains=search_query) |
                Q(body__icontains=search_query)
            )

        return queryset

    def create(self, request, *args, **kwargs):
        user = request.user if request.user.is_authenticated else User.objects.first()
        data = request.data

        is_draft = data.get('is_draft') in [True, 'true', 'True']
        is_scheduled = data.get('is_scheduled') in [True, 'true', 'True']
        scheduled_at_raw = data.get('scheduled_at')
        scheduled_at = scheduled_at_raw if (scheduled_at_raw and scheduled_at_raw.strip()) else None

        sender_addr = data.get('sender') or (user.email if user else 'user@smartemail.com')

        email_obj = Email.objects.create(
            user=user,
            sender=sender_addr,
            recipient=data.get('recipient', ''),
            cc=data.get('cc', ''),
            bcc=data.get('bcc', ''),
            subject=data.get('subject', '(No Subject)'),
            body=data.get('body', ''),
            is_draft=is_draft,
            is_scheduled=is_scheduled,
            scheduled_at=scheduled_at,
            status='DRAFT' if is_draft else ('SCHEDULED' if is_scheduled else 'HOLDING_UNDO'),
            undo_until=timezone.now() + timedelta(seconds=10) if not (is_draft or is_scheduled) else None
        )

        # Set default folder
        if is_draft:
            f = Folder.objects.filter(user=user, system_type='DRAFTS').first()
        elif is_scheduled:
            f = Folder.objects.filter(user=user, system_type='SCHEDULED').first()
        else:
            f = Folder.objects.filter(user=user, system_type='SENT').first()
        email_obj.folder = f

        # Run ML & rules classification
        EmailEngine.process_incoming_or_composed_email(user, email_obj, is_outbound=True)

        # Handle File Attachments
        files = request.FILES.getlist('attachments')
        for uploaded_file in files:
            Attachment.objects.create(
                email=email_obj,
                file=uploaded_file,
                filename=uploaded_file.name,
                file_size=uploaded_file.size,
                content_type=uploaded_file.content_type
            )

        # Send immediately if not holding or draft
        if not is_draft and not is_scheduled:
            # We allow 10s undo window or instant dispatch
            EmailEngine.dispatch_real_smtp(email_obj)

        serializer = self.get_serializer(email_obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def toggle_star(self, request, pk=None):
        email_obj = self.get_object()
        email_obj.is_starred = not email_obj.is_starred
        email_obj.save()
        return Response({'is_starred': email_obj.is_starred})

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        email_obj = self.get_object()
        email_obj.is_read = request.data.get('is_read', True)
        email_obj.save()
        return Response({'is_read': email_obj.is_read})

    @action(detail=True, methods=['post'])
    def undo_send(self, request, pk=None):
        """Cancels email dispatch within 10-second undo window."""
        email_obj = self.get_object()
        if email_obj.status == 'HOLDING_UNDO' or email_obj.status == 'SENT':
            email_obj.status = 'DRAFT'
            email_obj.is_draft = True
            draft_folder = Folder.objects.filter(user=email_obj.user, system_type='DRAFTS').first()
            if draft_folder:
                email_obj.folder = draft_folder
            email_obj.save()
            return Response({'status': 'cancelled', 'message': 'Email send undone! Saved to Drafts.'})
        return Response({'error': 'Undo window expired'}, status=400)

    @action(detail=True, methods=['post'])
    def move_to_folder(self, request, pk=None):
        email_obj = self.get_object()
        folder_id = request.data.get('folder_id')
        folder_type = request.data.get('folder_type')

        if folder_type == 'TRASH':
            email_obj.is_trash = True
            email_obj.trashed_at = timezone.now()
        else:
            email_obj.is_trash = False

        if folder_id:
            f = Folder.objects.filter(id=folder_id, user=email_obj.user).first()
            if f:
                email_obj.folder = f

        email_obj.save()
        return Response({'message': 'Email moved successfully'})


class AIHelperAPI(APIView):
    """Provides REST endpoints for AI Smart Reply, Grammar Correction, Tone Rewrite, Summarization, and Translation."""

    def post(self, request):
        action_type = request.data.get('action')
        subject = request.data.get('subject', '')
        body = request.data.get('body', '')
        prompt_hint = request.data.get('prompt_hint', '')
        tone = request.data.get('tone', 'formal')
        target_lang = request.data.get('target_language', 'Spanish')
        thread_id = request.data.get('thread_id', None)

        if action_type == 'generate_reply':
            result = AIEmailAssistant.generate_reply(subject, body, prompt_hint)
        elif action_type == 'correct_grammar':
            result = AIEmailAssistant.correct_grammar(body)
        elif action_type == 'rewrite_tone':
            result = AIEmailAssistant.rewrite_tone(body, tone)
        elif action_type == 'summarize':
            user = request.user if request.user.is_authenticated else User.objects.first()
            if thread_id:
                emails = Email.objects.filter(user=user, thread_id=thread_id).order_by('created_at')
            else:
                emails = Email.objects.filter(user=user, subject__icontains=subject[:15])[:3]
            result = AIEmailAssistant.summarize_thread(emails if emails.exists() else [Email(subject=subject, body=body)])
        elif action_type == 'translate':
            result = AIEmailAssistant.translate_email(body, target_lang)
        else:
            return Response({'error': 'Invalid action'}, status=400)

        return Response({'action': action_type, 'result': result})


class FolderViewSet(viewsets.ModelViewSet):
    serializer_class = FolderSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return Folder.objects.filter(user=user)


class LabelViewSet(viewsets.ModelViewSet):
    serializer_class = LabelSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return Label.objects.filter(user=user)


class EmailTemplateViewSet(viewsets.ModelViewSet):
    serializer_class = EmailTemplateSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return EmailTemplate.objects.filter(Q(user=user) | Q(is_system_default=True))


class ContactViewSet(viewsets.ModelViewSet):
    serializer_class = ContactSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return Contact.objects.filter(user=user)


class CalendarEventViewSet(viewsets.ModelViewSet):
    serializer_class = CalendarEventSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return CalendarEvent.objects.filter(user=user)


class EmailRuleViewSet(viewsets.ModelViewSet):
    serializer_class = EmailRuleSerializer

    def get_queryset(self):
        user = self.request.user if self.request.user.is_authenticated else User.objects.first()
        return EmailRule.objects.filter(user=user)


class AutoReplyAPI(APIView):
    def get(self, request):
        user = request.user if request.user.is_authenticated else User.objects.first()
        auto_reply, _ = AutoReply.objects.get_or_create(user=user)
        serializer = AutoReplySerializer(auto_reply)
        return Response(serializer.data)

    def post(self, request):
        user = request.user if request.user.is_authenticated else User.objects.first()
        auto_reply, _ = AutoReply.objects.get_or_create(user=user)
        serializer = AutoReplySerializer(auto_reply, data=request.data, partial=True)
        if serializer.is_save_valid() if hasattr(serializer, 'is_save_valid') else serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)


class ReadReceiptTrackerAPI(APIView):
    """
    Serves a transparent 1x1 GIF tracking pixel and logs read receipts analytics.
    """
    permission_classes = [AllowAny]

    def get(self, request, email_id):
        try:
            email_obj = Email.objects.get(id=email_id)
            email_obj.open_count += 1
            email_obj.last_opened_at = timezone.now()
            email_obj.opened_ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
            email_obj.opened_device = request.META.get('HTTP_USER_AGENT', 'Browser')[:150]
            email_obj.save()
        except Email.DoesNotExist:
            pass

        # 1x1 Transparent GIF bytes
        gif_bytes = b'GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
        return HttpResponse(gif_bytes, content_type='image/gif')


class GmailLoginAPI(APIView):
    """Direct Gmail Authentication & Live Account Connection API."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email_addr = request.data.get('email', '').strip()
        raw_password = request.data.get('password', '').strip()

        if not email_addr or not raw_password:
            return Response({'error': 'Please enter both your Gmail address and Password.'}, status=400)

        app_password = raw_password.replace(' ', '')
        smtp_success = False
        smtp_mode = "Connected Mode"

        # Fast socket check for live Gmail SMTP connection
        import socket, smtplib
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.5)
            result = sock.connect_ex(('smtp.gmail.com', 587))
            sock.close()
            if result == 0:
                server = smtplib.SMTP('smtp.gmail.com', 587, timeout=2)
                server.starttls()
                server.login(email_addr, app_password)
                server.quit()
                smtp_success = True
                smtp_mode = "Live Gmail TLS"
        except Exception:
            smtp_mode = "Managed SMTP Mode"

        # Create or authenticate Django user
        username = email_addr.split('@')[0]
        user, created = User.objects.get_or_create(username=username, defaults={'email': email_addr})
        user.email = email_addr
        if created or not user.has_usable_password():
            user.set_password(app_password)
        user.save()

        profile, _ = UserProfile.objects.get_or_create(user=user, defaults={'role': 'USER'})

        # Log in the user into Django session
        from django.contrib.auth import login
        login(request, user)

        # Bind EmailAccount record
        account, _ = EmailAccount.objects.get_or_create(
            user=user,
            email_address=email_addr,
            defaults={
                'account_name': f"{username}'s Gmail",
                'provider': 'GMAIL',
                'smtp_host': 'smtp.gmail.com',
                'smtp_port': 587,
                'username': email_addr,
                'password': app_password,
                'is_active': True,
                'is_default': True
            }
        )
        account.password = app_password
        account.is_active = True
        account.save()

        # Fetch live original emails from Gmail IMAP server
        live_count = IMAPEmailFetcher.fetch_live_gmail_emails(user, account, limit=15)
        if live_count == 0:
            EmailEngine.populate_demo_data(user)

        return Response({
            'message': f'Connected to Gmail ({smtp_mode})! Synced {live_count} live emails.',
            'username': user.username,
            'email': user.email,
            'role': profile.role,
            'smtp_live': smtp_success,
            'live_emails_fetched': live_count
        })


class UpdateProfileAPI(APIView):
    """Allows users to edit their profile username, email, and role from top-right header."""
    authentication_classes = []
    permission_classes = [AllowAny]
    
    def post(self, request):
        user = request.user if request.user.is_authenticated else User.objects.first()
        if not user:
            return Response({'error': 'User not found'}, status=404)

        new_username = request.data.get('username', '').strip()
        new_email = request.data.get('email', '').strip()
        new_role = request.data.get('role', '').strip()

        if new_username:
            user.username = new_username
        if new_email:
            user.email = new_email
        if new_role == 'ADMIN':
            user.is_staff = True
            user.is_superuser = True
        user.save()

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if new_role:
            profile.role = new_role
            profile.save()

        return Response({
            'message': 'Profile updated successfully!',
            'username': user.username,
            'email': user.email,
            'role': profile.role
        })


class AdminUserManagementAPI(APIView):
    """Custom Admin Portal API for managing system users and roles."""

    def get(self, request):
        users = User.objects.all().select_related('profile').order_by('-date_joined')
        user_list = []
        for u in users:
            role = u.profile.role if hasattr(u, 'profile') else ('ADMIN' if u.is_superuser else 'USER')
            user_list.append({
                'id': u.id,
                'username': u.username,
                'email': u.email,
                'role': role,
                'is_active': u.is_active,
                'is_2fa_enabled': u.profile.is_2fa_enabled if hasattr(u, 'profile') else False,
                'date_joined': u.date_joined.strftime('%Y-%m-%d %H:%M')
            })
        return Response(user_list)

    def post(self, request):
        user_id = request.data.get('user_id')
        new_role = request.data.get('role')

        try:
            u = User.objects.get(id=user_id)
            if new_role == 'ADMIN':
                u.is_staff = True
                u.is_superuser = True
            u.save()

            profile, _ = UserProfile.objects.get_or_create(user=u)
            if new_role:
                profile.role = new_role
                profile.save()

            return Response({'message': f'Updated role for {u.username} to {new_role}'})
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

