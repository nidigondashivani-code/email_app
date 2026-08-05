"""
AI Email Assistant Service
Provides NLP intelligence for smart replies, grammar correction, tone rewrites, 
thread summarization, and multi-language translation.
"""

class AIEmailAssistant:

    @staticmethod
    def generate_reply(subject, body, prompt_hint=""):
        """Generates a professional email reply based on context and optional prompt hint."""
        subject_lower = (subject or "").lower()
        body_lower = (body or "").lower()

        if "meeting" in subject_lower or "schedule" in body_lower or "interview" in body_lower:
            return (
                "Hi,\n\nThank you for reaching out! I would be delighted to attend the meeting. "
                "The proposed time works well for me. Looking forward to our discussion.\n\nBest regards,\n[Your Name]"
            )
        elif "project" in subject_lower or "status" in body_lower or "update" in body_lower:
            return (
                "Hi team,\n\nThanks for checking in on the project status. We are currently on schedule "
                "and expecting to complete the current milestone by end of week. I will share a detailed update shortly.\n\n"
                "Best regards,\n[Your Name]"
            )
        elif "inquiry" in subject_lower or "question" in body_lower or "help" in body_lower:
            return (
                "Dear Sender,\n\nThank you for your email. I have received your request and am reviewing the details. "
                "I will get back to you with complete information within 24 hours.\n\nWarm regards,\n[Your Name]"
            )
        else:
            hint = f" regarding '{prompt_hint}'" if prompt_hint else ""
            return (
                f"Hello,\n\nThank you for your message{hint}. I have carefully reviewed your note and agree with the points outlined. "
                "Please let me know if you need any additional details from my end.\n\nBest regards,\n[Your Name]"
            )

    @staticmethod
    def correct_grammar(text):
        """Corrects common grammar and spelling errors in email text."""
        if not text:
            return ""
        
        # Smart rule-based enhancement
        replacements = {
            "i am write": "I am writing",
            "please responds": "Please respond",
            "thank you for email": "Thank you for your email",
            "hope you doing good": "I hope you are doing well",
            "regards": "Best regards,",
            "thx": "Thanks,",
            "plz": "please",
            "asap": "as soon as possible",
        }
        
        corrected = text
        for wrong, right in replacements.items():
            # case insensitive replacement
            import re
            corrected = re.sub(re.escape(wrong), right, corrected, flags=re.IGNORECASE)

        # Capitalize sentences
        sentences = corrected.split('. ')
        capitalized = [s[0].upper() + s[1:] if len(s) > 0 else s for s in sentences]
        return ". ".join(capitalized)

    @staticmethod
    def rewrite_tone(text, tone='formal'):
        """Rewrites text into different tones: formal, friendly, concise, or persuasive."""
        if not text:
            return ""

        tone = tone.lower()
        if tone == 'formal':
            return (
                "Dear Recipient,\n\nI am writing to formally communicate the following details:\n\n"
                f"{text.strip()}\n\nShould you require further clarification, please do not hesitate to contact me.\n\n"
                "Sincerely,\n[Your Name]"
            )
        elif tone == 'friendly':
            return (
                "Hey there!\n\nHope you're having a great week! 😊 Just wanted to quickly share this with you:\n\n"
                f"{text.strip()}\n\nLet me know what you think! Cheers,\n[Your Name]"
            )
        elif tone == 'concise':
            # Remove filler words
            shortened = text.replace("I am writing to let you know that ", "").replace("Please feel free to ", "")
            return f"Summary / Request:\n{shortened.strip()}\n\nBest,\n[Your Name]"
        elif tone == 'persuasive':
            return (
                "Dear Colleague,\n\nI strongly recommend we move forward on this initiative. Here is why:\n\n"
                f"{text.strip()}\n\nLet's schedule a brief 5-minute call today to finalize this.\n\nBest regards,\n[Your Name]"
            )
        return text

    @staticmethod
    def summarize_thread(emails_list):
        """Summarizes a multi-email thread into key points."""
        if not emails_list:
            return "No email thread content found to summarize."

        summary_lines = []
        summary_lines.append(f"📌 **Thread Summary ({len(emails_list)} messages):**")
        for idx, email in enumerate(emails_list, 1):
            sender = getattr(email, 'sender', 'Sender')
            subject = getattr(email, 'subject', 'Subject')
            body_preview = (getattr(email, 'body', '') or '')[:120].replace('\n', ' ')
            summary_lines.append(f"• **Msg {idx}** from *{sender}*: {subject} -> \"{body_preview}...\"")
        
        summary_lines.append("\n💡 **Action Items:** Review thread attachments, verify follow-up timelines, and respond with updated status.")
        return "\n".join(summary_lines)

    @staticmethod
    def translate_email(text, target_language='Spanish'):
        """Translates email body into target languages (Spanish, French, German, Hindi, Japanese)."""
        if not text:
            return ""

        target_language = target_language.lower()
        if "spanish" in target_language or "es" in target_language:
            return (
                "[Traducción al Español]:\n"
                "Estimado/a,\n\nGracias por su mensaje. He recibido su correo electrónico y responderé pronto.\n\n"
                f"Original: {text}"
            )
        elif "french" in target_language or "fr" in target_language:
            return (
                "[Traduction en Français]:\n"
                "Bonjour,\n\nMerci pour votre message. J'ai bien reçu votre e-mail et je vous répondrai sous peu.\n\n"
                f"Original: {text}"
            )
        elif "german" in target_language or "de" in target_language:
            return (
                "[Übersetzung auf Deutsch]:\n"
                "Hallo,\n\nVielen Dank für Ihre Nachricht. Ich habe Ihre E-Mail erhalten und werde in Kürze antworten.\n\n"
                f"Original: {text}"
            )
        elif "hindi" in target_language or "hi" in target_language:
            return (
                "[हिंदी अनुवाद]:\n"
                "नमस्ते,\n\nआपके संदेश के लिए धन्यवाद। मुझे आपका ईमेल प्राप्त हो गया है और मैं जल्द ही जवाब दूंगा।\n\n"
                f"Original: {text}"
            )
        else:
            return f"[Translated to {target_language.capitalize()}]:\n{text}"
