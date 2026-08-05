from django.contrib import admin
from .models import (
    UserProfile, EmailAccount, Folder, Label, Email, Attachment,
    EmailTemplate, Contact, ContactGroup, CalendarEvent, EmailRule,
    AutoReply, EmailAnalytics
)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'theme', 'is_2fa_enabled')
    list_filter = ('role', 'theme', 'is_2fa_enabled')
    search_fields = ('user__username', 'user__email')


@admin.register(EmailAccount)
class EmailAccountAdmin(admin.ModelAdmin):
    list_display = ('account_name', 'email_address', 'provider', 'user', 'is_active', 'is_default')
    list_filter = ('provider', 'is_active', 'is_default')
    search_fields = ('account_name', 'email_address', 'user__username')


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    list_display = ('name', 'system_type', 'user', 'icon')
    list_filter = ('system_type',)
    search_fields = ('name', 'user__username')


@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'user')
    search_fields = ('name', 'user__username')


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


@admin.register(Email)
class EmailAdmin(admin.ModelAdmin):
    list_display = ('subject', 'sender', 'recipient', 'folder', 'category', 'status', 'is_read', 'is_starred', 'open_count', 'created_at')
    list_filter = ('category', 'status', 'is_read', 'is_starred', 'is_spam', 'is_trash')
    search_fields = ('subject', 'sender', 'recipient', 'body')
    inlines = [AttachmentInline]


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('filename', 'email', 'file_size', 'content_type', 'uploaded_at')
    search_fields = ('filename', 'email__subject')


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'subject', 'user', 'is_system_default')
    list_filter = ('category', 'is_system_default')
    search_fields = ('name', 'subject', 'body')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'user', 'is_favorite')
    list_filter = ('is_favorite',)
    search_fields = ('name', 'email', 'phone')


@admin.register(ContactGroup)
class ContactGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'user')
    search_fields = ('name',)


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'start_time', 'end_time', 'location')
    search_fields = ('title', 'description', 'location')


@admin.register(EmailRule)
class EmailRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'condition_type', 'condition_value', 'action_type', 'user', 'is_active')
    list_filter = ('condition_type', 'action_type', 'is_active')
    search_fields = ('name', 'condition_value')


@admin.register(AutoReply)
class AutoReplyAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_enabled', 'subject', 'start_date', 'end_date')
    list_filter = ('is_enabled',)


@admin.register(EmailAnalytics)
class EmailAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'emails_sent', 'emails_received', 'open_rate', 'bounce_rate', 'storage_used_mb')
    list_filter = ('date',)
