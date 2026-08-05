"""
Machine Learning Spam & Email Category Classifier Service.
Uses TF-IDF Vectorization + Naive Bayes Classifier model to classify emails into
Spam vs Normal, and categorize into Important, Social, Promotions, or Spam.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
import numpy as np

class EmailClassifierML:
    _spam_model = None
    _spam_vectorizer = None
    _category_model = None
    _category_vectorizer = None

    @classmethod
    def initialize_models(cls):
        """Trains light-weight Naive Bayes ML models in memory for instant prediction."""
        if cls._spam_model is not None:
            return

        # 1. Spam Classification Dataset
        spam_training_corpus = [
            # Spam samples
            ("WINNER! You have won a $1000 gift card! Click here to claim your prize now free bonus cash lottery", "SPAM"),
            ("Urgent security alert! Your bank account is suspended. Verify password and credit card immediately", "SPAM"),
            ("Buy cheap meds online! Low price viagra crypto investment double your bitcoin zero risk fast profit", "SPAM"),
            ("Congratulation! You are selected for $5000 payout. Claim reward instantly by opening link", "SPAM"),
            ("Exclusive discount 90% off luxury watches limited time offer buy now free shipping deal", "SPAM"),
            ("Work from home earn $500 a day guaranteed income no experience needed fast cash", "SPAM"),
            # Ham / Normal samples
            ("Meeting request for project status sync on Monday morning at 10 AM in room 302", "HAM"),
            ("Here is the updated invoice and financial report for Q3 review. Please let me know your thoughts.", "HAM"),
            ("Can we reschedule our interview to Tuesday afternoon? Thanks for your flexibility.", "HAM"),
            ("Team lunch tomorrow to celebrate the product release. Hope to see everyone there!", "HAM"),
            ("Please find attached the codebase documentation and pull request link for review.", "HAM"),
            ("Regarding your leave application for next week: Approved. Have a good break!", "HAM"),
        ]

        texts, labels = zip(*spam_training_corpus)
        cls._spam_vectorizer = TfidfVectorizer(stop_words='english')
        X_spam = cls._spam_vectorizer.fit_transform(texts)
        cls._spam_model = MultinomialNB()
        cls._spam_model.fit(X_spam, labels)

        # 2. Email Category Dataset (IMPORTANT, SOCIAL, PROMOTIONS, SPAM)
        category_training_corpus = [
            ("meeting project milestone deadline client approval work code review salary", "IMPORTANT"),
            ("interview schedule job offer candidate resume application contract agreement", "IMPORTANT"),
            ("urgent action required security alert password reset bank invoice payment tax", "IMPORTANT"),
            ("Facebook friend request Instagram photo notification LinkedIn connection Twitter update", "SOCIAL"),
            ("YouTube comment new subscriber Discord message Reddit trend community post join group", "SOCIAL"),
            ("Flash sale 50% discount coupon code promo shop now limited stock deal clearance offer", "PROMOTIONS"),
            ("Special price black friday sale subscribe newsletter extra 20% off shop buy item", "PROMOTIONS"),
            ("Win cash prize $1000 claim free lottery crypto bitcoin investment double money link", "SPAM"),
        ]

        cat_texts, cat_labels = zip(*category_training_corpus)
        cls._category_vectorizer = TfidfVectorizer(stop_words='english')
        X_cat = cls._category_vectorizer.fit_transform(cat_texts)
        cls._category_model = MultinomialNB()
        cls._category_model.fit(X_cat, cat_labels)

    @classmethod
    def classify_email(cls, subject, body):
        """
        Classifies an email.
        Returns: dict with 'is_spam' (bool), 'spam_score' (float), and 'category' (str).
        """
        cls.initialize_models()
        full_text = f"{subject or ''} {body or ''}".strip()
        if not full_text:
            return {'is_spam': False, 'spam_score': 0.0, 'category': 'IMPORTANT'}

        # Spam prediction
        X_vec = cls._spam_vectorizer.transform([full_text])
        spam_pred = cls._spam_model.predict(X_vec)[0]
        spam_proba = cls._spam_model.predict_proba(X_vec)[0]
        
        # Get probability of SPAM class index
        classes = list(cls._spam_model.classes_)
        spam_idx = classes.index("SPAM") if "SPAM" in classes else 0
        spam_score = float(spam_proba[spam_idx])

        # Category prediction
        X_cat_vec = cls._category_vectorizer.transform([full_text])
        cat_pred = cls._category_model.predict(X_cat_vec)[0]

        is_spam_flag = (spam_pred == "SPAM") or (spam_score > 0.55)
        if is_spam_flag:
            cat_pred = "SPAM"

        return {
            'is_spam': is_spam_flag,
            'spam_score': round(spam_score, 3),
            'category': cat_pred
        }
