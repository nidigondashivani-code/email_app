# pyrefly: ignore [missing-import]
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    UserProfile, EmailAccount, Folder, Label, Email, Attachment,
    EmailTemplate, Contact, ContactGroup, CalendarEvent, EmailRule,
    AutoReply, EmailAnalytics
)

class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source='user.username')
    email = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'email', 'role', 'is_2fa_enabled', 'theme', 'signature', 'avatar']


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile']


class EmailAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailAccount
        fields = ['id', 'account_name', 'email_address', 'provider', 'smtp_host', 'smtp_port', 'username', 'is_active', 'is_default', 'created_at']


class FolderSerializer(serializers.ModelSerializer):
    email_count = serializers.SerializerMethodField()

    class Meta:
        model = Folder
        fields = ['id', 'name', 'system_type', 'icon', 'email_count']

    def get_email_count(self, obj):
        if obj.system_type == 'INBOX':
            return Email.objects.filter(user=obj.user, is_trash=False, is_spam=False, folder=obj).count()
        elif obj.system_type == 'STARRED':
            return Email.objects.filter(user=obj.user, is_starred=True, is_trash=False).count()
        elif obj.system_type == 'SPAM':
            return Email.objects.filter(user=obj.user, is_spam=True, is_trash=False).count()
        elif obj.system_type == 'TRASH':
            return Email.objects.filter(user=obj.user, is_trash=True).count()
        elif obj.system_type == 'DRAFTS':
            return Email.objects.filter(user=obj.user, is_draft=True, is_trash=False).count()
        elif obj.system_type == 'SCHEDULED':
            return Email.objects.filter(user=obj.user, is_scheduled=True, is_trash=False).count()
        return Email.objects.filter(user=obj.user, folder=obj, is_trash=False).count()


class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = ['id', 'name', 'color']


class AttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = ['id', 'filename', 'file_size', 'content_type', 'uploaded_at', 'file_url']

    def get_file_url(self, obj):
        if obj.file:
            return obj.file.url
        return ''


class EmailSerializer(serializers.ModelSerializer):
    attachments = AttachmentSerializer(many=True, read_only=True)
    labels = LabelSerializer(many=True, read_only=True)
    folder_name = serializers.ReadOnlyField(source='folder.name')

    class Meta:
        model = Email
        fields = [
            'id', 'sender', 'recipient', 'cc', 'bcc', 'subject', 'body',
            'thread_id', 'parent_email', 'folder', 'folder_name', 'labels', 'category',
            'is_read', 'is_starred', 'is_draft', 'is_scheduled', 'scheduled_at',
            'is_spam', 'is_trash', 'status', 'undo_until', 'open_count',
            'last_opened_at', 'opened_ip', 'opened_device', 'created_at', 'updated_at',
            'attachments'
        ]


class EmailTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailTemplate
        fields = ['id', 'name', 'category', 'subject', 'body', 'is_system_default']


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ['id', 'name', 'email', 'phone', 'avatar', 'notes', 'is_favorite', 'created_at']


class ContactGroupSerializer(serializers.ModelSerializer):
    contacts = ContactSerializer(many=True, read_only=True)
    contact_ids = serializers.PrimaryKeyRelatedField(
        queryset=Contact.objects.all(), many=True, write_only=True, source='contacts'
    )

    class Meta:
        model = ContactGroup
        fields = ['id', 'name', 'contacts', 'contact_ids']


class CalendarEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalendarEvent
        fields = ['id', 'email', 'title', 'description', 'location', 'start_time', 'end_time', 'created_at']


class EmailRuleSerializer(serializers.ModelSerializer):
    target_folder_name = serializers.ReadOnlyField(source='target_folder.name')

    class Meta:
        model = EmailRule
        fields = ['id', 'name', 'condition_type', 'condition_value', 'action_type', 'target_folder', 'target_folder_name', 'is_active']


class AutoReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = AutoReply
        fields = ['id', 'is_enabled', 'subject', 'message', 'start_date', 'end_date']


class EmailAnalyticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailAnalytics
        fields = ['id', 'date', 'emails_sent', 'emails_received', 'open_rate', 'click_rate', 'bounce_rate', 'storage_used_mb']
