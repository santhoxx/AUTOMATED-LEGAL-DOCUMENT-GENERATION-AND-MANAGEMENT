import os
from datetime import datetime
from google import genai
from openai import OpenAI
from app.services.nlp_service import NLPExtractorService
from app.services.doc_generator import DocGeneratorService
from app.models import db, Document


class AgenticAssistantService:
    def __init__(self):
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "")
        self.openai_key = os.environ.get("OPENAI_API_KEY", "")
        self.gemini_client = None
        self.openai_client = None

        # Setup services
        self.nlp_service = NLPExtractorService()
        self.doc_generator = DocGeneratorService()

        if self.gemini_key:
            try:
                self.gemini_client = genai.Client(api_key=self.gemini_key)
            except Exception as e:
                print(f"[Agent Service] Gemini init failed: {e}")
        if self.openai_key and not self.gemini_client:
            try:
                self.openai_client = OpenAI(api_key=self.openai_key)
            except Exception as e:
                print(f"[Agent Service] OpenAI init failed: {e}")

    def process_query(self, user_id, message):
        """Processes user chat request and takes autonomous actions (generate, search, answer)."""
        message_lower = message.lower()

        # Heuristics to detect document generation requests
        wants_generation = any(
            w in message_lower for w in ["generate", "create", "write", "make", "draft"]
        ) and any(t in message_lower for t in ["nda", "agreement", "contract", "lease", "rental"])

        if wants_generation:
            # 1. Autonomous tool execution: Generate Document
            return self._handle_generation_intent(user_id, message)

        # 2. General AI assistance / Q&A
        prompt = (
            "You are a Senior AI Legal Assistant. Answer the user's question clearly, "
            "explaining any complex legal terms in plain English. State that you are an AI "
            "assistant, not a human lawyer, so your advice is for informational purposes only.\n\n"
            f"User Question: {message}"
        )

        # Call Gemini if key available
        if self.gemini_client:
            try:
                response = self.gemini_client.models.generate_content(
                    model="gemini-2.5-flash", contents=prompt
                )
                if response and response.text:
                    return {
                        "response": response.text.strip(),
                        "action_taken": "chat_answer",
                        "document_id": None,
                    }
            except Exception as e:
                print(f"[Agent Service] Gemini chat failed: {e}")

        # Call OpenAI if key available
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=400,
                )
                return {
                    "response": response.choices[0].message.content.strip(),
                    "action_taken": "chat_answer",
                    "document_id": None,
                }
            except Exception as e:
                print(f"[Agent Service] OpenAI chat failed: {e}")

        # Rule-based offline fallback
        return self._local_qa_fallback(message)

    def _handle_generation_intent(self, user_id, message):
        """Extracts entities and auto-generates the requested document."""
        # Step 1: Extract entities using NLP parser
        entities = self.nlp_service.extract_entities(message)

        # Set template parameters
        party_a = entities.get("party_a", "Company A")
        party_b = entities.get("party_b", "Individual B")
        duration = entities.get("duration", "1 Year")
        start_date_str = entities.get("start_date", datetime.today().strftime("%Y-%m-%d"))
        agreement_type = entities.get("agreement_type", "NDA")

        if agreement_type == "N/A":
            # Heuristic match
            if "lease" in message.lower() or "rental" in message.lower():
                agreement_type = "Rental Agreement"
            elif "employee" in message.lower() or "employment" in message.lower():
                agreement_type = "Employment Contract"
            elif "service" in message.lower() or "consulting" in message.lower():
                agreement_type = "Service Agreement"
            else:
                agreement_type = "NDA"

        # Parse date
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except Exception:
            start_date = datetime.today().date()

        title = f"Auto-Generated {agreement_type} ({datetime.today().strftime('%Y-%m-%d')})"

        # Step 2: Merge placeholders and retrieve content
        data = {
            "party_a": party_a,
            "party_b": party_b,
            "duration": duration,
            "start_date": start_date.strftime("%Y-%m-%d"),
            "address_a": "Corporate Headquarters",
            "address_b": "Residential Premises",
        }

        document_text = self.doc_generator.get_filled_template(agreement_type, data)

        # Step 3: Run export pipelines
        timestamp = int(datetime.utcnow().timestamp())
        pdf_name = f"auto_{user_id}_{timestamp}.pdf"
        docx_name = f"auto_{user_id}_{timestamp}.docx"

        self.doc_generator.generate_pdf(title, document_text, pdf_name)
        self.doc_generator.generate_docx(title, document_text, docx_name)

        # Generate summary
        summary = (
            f"Auto-generated {agreement_type} between {party_a} (Party A) and {party_b} (Party B).\n"
            f"- Effective Date: {start_date.strftime('%Y-%m-%d')}\n"
            f"- Duration: {duration}\n"
            f"- Scope: Standard template agreement generated by AI."
        )

        # Step 4: Write to DB
        new_doc = Document(  # type: ignore[call-arg]
            user_id=user_id,
            title=title,
            agreement_type=agreement_type,
            party_a=party_a,
            party_b=party_b,
            duration=duration,
            start_date=start_date,
            raw_text=document_text,
            summary=summary,
            file_path_pdf=pdf_name,
            file_path_docx=docx_name,
        )

        db.session.add(new_doc)
        db.session.commit()

        msg_response = (
            f"🤖 **Legal Assistant Action: Document Generated!**\n\n"
            f"I have successfully generated a **{agreement_type}** using your message instructions.\n\n"
            f"**Contract Details:**\n"
            f"- **Title:** {title}\n"
            f"- **Party A:** {party_a}\n"
            f"- **Party B:** {party_b}\n"
            f"- **Duration:** {duration}\n"
            f"- **Start Date:** {start_date.strftime('%Y-%m-%d')}\n\n"
            f"This contract has been saved to your **History** and is ready to download as PDF and DOCX!"
        )

        return {
            "response": msg_response,
            "action_taken": "generate_document",
            "document_id": new_doc.id,
        }

    def _local_qa_fallback(self, message):
        """Offline chat responder mapping keywords to explanations."""
        msg_lower = message.lower()

        intro = "🤖 **Legal Assistant (Offline Mode):**\n\n"

        if "nda" in msg_lower or "non-disclosure" in msg_lower:
            return {
                "response": intro
                + "A Non-Disclosure Agreement (NDA) is a legal contract between parties to protect confidential information. Key clauses usually include the definition of Confidential Information, the obligations of the receiving party, and the term of confidentiality.",
                "action_taken": "chat_answer",
                "document_id": None,
            }
        elif "lease" in msg_lower or "rental" in msg_lower:
            return {
                "response": intro
                + "A Rental/Lease Agreement defines tenancy rules. It contains key terms like monthly rent amount, payment due dates, security deposits, utility responsibilities, and termination/eviction terms.",
                "action_taken": "chat_answer",
                "document_id": None,
            }
        elif "employment" in msg_lower or "salary" in msg_lower:
            return {
                "response": intro
                + "An Employment Contract binds an employer and employee. It specifies job position details, monthly salary, probation periods, work hours, leave entitlements, and termination notice rules.",
                "action_taken": "chat_answer",
                "document_id": None,
            }
        else:
            return {
                "response": intro
                + "I am your Automated Legal Assistant. You can ask me to draft documents (e.g., 'Generate an NDA for Jane and Mark') or ask me to explain contract clauses like Indemnification, Force Majeure, or Severability.",
                "action_taken": "chat_answer",
                "document_id": None,
            }
