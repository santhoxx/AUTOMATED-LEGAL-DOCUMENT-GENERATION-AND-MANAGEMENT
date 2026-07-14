import os
import logging
from google import genai
from openai import OpenAI

logger = logging.getLogger(__name__)


class SLMService:
    def __init__(self):
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "")
        self.openai_key = os.environ.get("OPENAI_API_KEY", "")

        # Initialize clients if keys are present
        self.gemini_client = None
        self.openai_client = None

        if self.gemini_key:
            try:
                # Use official google-genai client
                self.gemini_client = genai.Client(api_key=self.gemini_key)
                logger.info("[SLM Service] Google Gemini API client initialized.")
            except Exception as e:
                logger.error("[SLM Service] Failed to initialize Gemini: %s", e)

        # FIX: Only use OpenAI if Gemini is not available (avoid paying twice)
        if self.openai_key and not self.gemini_client:
            try:
                self.openai_client = OpenAI(api_key=self.openai_key)
                logger.info("[SLM Service] OpenAI API client initialized.")
            except Exception as e:
                logger.error("[SLM Service] Failed to initialize OpenAI: %s", e)

        # Local legal jargon translation glossary for offline fallback
        self.jargon_glossary = {
            "indemnification": (
                "An agreement where one party promises to pay for any losses, damages, or legal costs "
                "that the other party suffers due to a breach or lawsuit."
            ),
            "severability": (
                "If a judge decides that one specific part of this contract is illegal or invalid, "
                "the rest of the contract remains in force and active."
            ),
            "force majeure": (
                "A clause that excuses parties from their obligations if an extraordinary, unavoidable "
                "event occurs (e.g., natural disasters, wars, or pandemics)."
            ),
            "governing law": (
                "Specifies which state's or country's courts and laws will be used to resolve any "
                "disputes that arise from this agreement."
            ),
            "injunctive relief": (
                "A court order that forces a party to stop doing something (like sharing secrets) "
                "immediately, rather than just paying money later."
            ),
            "confidentiality": (
                "A strict agreement to keep specific shared information secret and not disclose it "
                "to anyone else without written permission."
            ),
            "assignment": (
                "Details whether a party can transfer their rights or duties under the contract "
                "to another company or person."
            ),
            "termination": (
                "Lists the rules, notice periods, and conditions under which either party can end the contract."
            ),
        }

    def summarize_document(self, text):
        """Summarizes a legal document in 3-4 simple bullet points."""
        if not text or not isinstance(text, str):
            return "No text provided for summarization."

        # Sanitize: truncate to avoid token limit issues
        truncated_text = text[:4000]

        prompt = (
            "Summarize the following legal document into 3 to 4 clear, concise bullet points "
            "written in simple, plain English. Focus on the parties, the key obligations, "
            "the duration/term, and termination rules:\n\n" + truncated_text
        )

        # 1. Try Gemini
        if self.gemini_client:
            try:
                response = self.gemini_client.models.generate_content(
                    model="gemini-2.5-flash", contents=prompt
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.error("[SLM Service] Gemini summarization failed: %s. Trying fallback.", e)

        # 2. Try OpenAI
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=250,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error("[SLM Service] OpenAI summarization failed: %s. Trying fallback.", e)

        # 3. Local Rule-Based Fallback
        return self._local_summarize(text)

    def explain_clause(self, clause_title, clause_text):
        """Explains a specific legal clause in simple terms."""
        if not clause_title or not clause_text:
            return "No clause title or text provided."

        title_lower = clause_title.lower()

        prompt = (
            f"Explain the following legal clause (Title: {clause_title}) in simple English "
            "for a layperson. Explain what it means, why it is included, and any potential "
            "risks to watch out for. Keep it friendly and easy to understand:\n\n"
            f"Clause Text:\n{clause_text[:2000]}"
        )

        # 1. Try Gemini
        if self.gemini_client:
            try:
                response = self.gemini_client.models.generate_content(
                    model="gemini-2.5-flash", contents=prompt
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.error("[SLM Service] Gemini clause explanation failed: %s. Trying fallback.", e)

        # 2. Try OpenAI
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=300,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error("[SLM Service] OpenAI clause explanation failed: %s. Trying fallback.", e)

        # 3. Local Glossary Fallback
        clause_text_lower = clause_text.lower()
        for term, explanation in self.jargon_glossary.items():
            if term in title_lower or term in clause_text_lower:
                return (
                    f"**Explanation for '{clause_title}':**\n\n"
                    f"{explanation}\n\n"
                    f"*Note: Running in offline fallback mode. This is a general definition of {clause_title} clauses.*"
                )

        return (
            f"**Explanation for '{clause_title}':**\n\n"
            "This clause defines the rules, guidelines, or limitations governing specific aspects of "
            "the agreement. It is put in place to prevent disagreements and define standard protocols.\n\n"
            "*Note: Running in offline fallback mode. Key terms in this clause were not recognized in our database.*"
        )

    def _local_summarize(self, text):
        """Offline basic summary extractor based on sentence extraction."""
        if not text:
            return "No text available for summary."

        sentences = [s.strip() for s in text.replace("\n", " ").split(".") if len(s.strip()) > 15]
        if not sentences:
            return "Could not extract sentences for summary."

        summary_points = []

        # Find sentences mentioning key words
        keywords = [
            "agree",
            "parties",
            "confidential",
            "terminate",
            "payment",
            "rent",
            "salary",
            "term",
            "law",
        ]
        for kw in keywords:
            for s in sentences:
                if kw in s.lower() and s not in summary_points:
                    summary_points.append(s)
                    break
            if len(summary_points) >= 4:
                break

        # Fallback if no keywords found
        if not summary_points:
            summary_points = sentences[:3]

        summary_text = "**Document Summary (Offline Fallback):**\n\n"
        for pt in summary_points:
            summary_text += f"- {pt}.\n"
        summary_text += (
            "\n*Note: Running in offline fallback mode. Connect to internet and configure "
            "Gemini/OpenAI API keys for advanced AI summaries.*"
        )
        return summary_text
