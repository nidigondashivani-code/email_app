from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, api_views

router = DefaultRouter()
router.register(r'emails', api_views.EmailViewSet, basename='email')
router.register(r'folders', api_views.FolderViewSet, basename='folder')
router.register(r'labels', api_views.LabelViewSet, basename='label')
router.register(r'templates', api_views.EmailTemplateViewSet, basename='template')
router.register(r'contacts', api_views.ContactViewSet, basename='contact')
router.register(r'calendar', api_views.CalendarEventViewSet, basename='calendar')
router.register(r'rules', api_views.EmailRuleViewSet, basename='rule')

urlpatterns = [
    # Page Navigation Routes
    path('login/', views.login_view, name='login'),
    path('admin-portal/', views.admin_portal_view, name='admin_portal'),
    path('send-email-legacy/', views.send_email, name='send_email'),
    
    # REST API routes
    path('api/auth/gmail-login/', api_views.GmailLoginAPI.as_view(), name='gmail_login'),
    path('api/auth/update-profile/', api_views.UpdateProfileAPI.as_view(), name='update_profile'),
    path('api/admin/users/', api_views.AdminUserManagementAPI.as_view(), name='admin_users'),
    path('api/dashboard/', api_views.DashboardStatsAPI.as_view(), name='dashboard_stats'),
    path('api/ai/', api_views.AIHelperAPI.as_view(), name='ai_helper'),
    path('api/auto-reply/', api_views.AutoReplyAPI.as_view(), name='auto_reply'),
    path('api/track/<int:email_id>/', api_views.ReadReceiptTrackerAPI.as_view(), name='read_receipt_track'),
    path('api/', include(router.urls)),
]