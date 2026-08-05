from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from email_app.models import Email, Folder, EmailAccount, UserProfile
from email_app.services.ai_service import AIEmailAssistant
from email_app.services.ml_spam_service import EmailClassifierML
from email_app.services.email_engine import EmailEngine


class SmartEmailSystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', email='test@example.com', password='password123')
        EmailEngine.populate_demo_data(self.user)

    def test_demo_data_seeding(self):
        """Verifies initial folders, templates, and sample emails are created."""
        self.assertTrue(Email.objects.filter(user=self.user).exists())
        self.assertTrue(Folder.objects.filter(user=self.user, system_type='INBOX').exists())

    def test_ai_email_assistant(self):
        """Tests AI service methods."""
        reply = AIEmailAssistant.generate_reply("Meeting request", "Can we meet tomorrow?")
        self.assertIn("meeting", reply.lower())

        grammar = AIEmailAssistant.correct_grammar("thank you for email")
        self.assertIn("Thank you for your email", grammar)

        tone = AIEmailAssistant.rewrite_tone("Please send the file ASAP.", "formal")
        self.assertIn("Dear Recipient", tone)

        translation = AIEmailAssistant.translate_email("Hello, how are you?", "Spanish")
        self.assertIn("Traducción", translation)

    def test_ml_spam_classifier(self):
        """Tests Scikit-Learn Naive Bayes Spam Classifier."""
        spam_res = EmailClassifierML.classify_email("WINNER! You won $1000 cash bonus bitcoin prize", "Claim now free money link")
        self.assertTrue(spam_res['is_spam'])

        ham_res = EmailClassifierML.classify_email("Project status update", "Please find attached the codebase documentation")
        self.assertFalse(ham_res['is_spam'])

    def test_dashboard_stats_api(self):
        """Tests the REST API for dashboard metrics."""
        response = self.client.get('/api/dashboard/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('total_emails', data)
        self.assertIn('daily_sent', data)

    def test_compose_and_undo_send_api(self):
        """Tests composing an email and triggering the 10s Undo Send feature."""
        compose_res = self.client.post('/api/emails/', {
            'recipient': 'recipient@example.com',
            'subject': 'Test Subject',
            'body': 'Test Body content'
        })
        self.assertEqual(compose_res.status_code, 201)
        email_id = compose_res.json()['id']

        undo_res = self.client.post(f'/api/emails/{email_id}/undo_send/')
        self.assertEqual(undo_res.status_code, 200)
        self.assertEqual(undo_res.json()['status'], 'cancelled')
