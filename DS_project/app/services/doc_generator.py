import os
import html
import logging
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, HRFlowable, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from docx import Document as DocxDocument
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

logger = logging.getLogger(__name__)


class DocGeneratorService:
    def __init__(self):
        base_dir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        self.template_dir = os.path.join(base_dir, "data", "templates")
        self.upload_dir = os.path.join(base_dir, "app", "static", "uploads")

        os.makedirs(self.template_dir, exist_ok=True)
        os.makedirs(self.upload_dir, exist_ok=True)
        self.create_default_templates()

    def create_default_templates(self):
        """Creates standard contract templates on disk if they do not exist."""
        templates = {
            "NDA": """MUTUAL NON-DISCLOSURE AGREEMENT

This Mutual Non-Disclosure Agreement (the "Agreement") is entered into as of {{START_DATE}} (the "Effective Date"), by and between:
Party A: {{PARTY_A}}, residing or located at {{ADDRESS_A}}
and
Party B: {{PARTY_B}}, residing or located at {{ADDRESS_B}}.

1. CONFIDENTIAL INFORMATION
"Confidential Information" refers to any proprietary information, trade secrets, software, designs, or financial data shared by one party ("Disclosing Party") with the other ("Receiving Party") for the term of {{DURATION}}.

2. OBLIGATIONS OF RECEIVING PARTY
The Receiving Party agrees to maintain the strict confidentiality of the shared information, use it solely for evaluating their mutual business relationship, and limit internal distribution to personnel with a strict need to know.

3. EXCLUSIONS FROM CONFIDENTIALITY
Confidential Information does not include info that: (a) becomes publicly known through no breach of this agreement; (b) is already in the receiving party's possession; or (c) is independently developed.

4. TERM AND TERMINATION
This agreement and the obligations of confidentiality shall remain binding for a period of {{DURATION}} from the Effective Date.

IN WITNESS WHEREOF, the parties hereto have executed this Mutual NDA.

___________________________            ___________________________
For {{PARTY_A}}                         For {{PARTY_B}}
Date:                                 Date:
""",
            "Rental Agreement": """RESIDENTIAL LEASE AGREEMENT

This Residential Lease Agreement (the "Lease") is made and entered into on {{START_DATE}} by and between:
Landlord: {{PARTY_A}}, located at {{ADDRESS_A}}
and
Tenant: {{PARTY_B}}, located at {{ADDRESS_B}}.

1. PROPERTY ADDRESS
The Landlord hereby leases to the Tenant the premises located at: {{ADDRESS_PROPERTY}} (the "Premises") for residential use only.

2. TERM AND DURATION
The term of this lease shall be for a duration of {{DURATION}}, commencing on {{START_DATE}}.

3. RENT PAYMENT TERMS
The Tenant agrees to pay a monthly rent of {{RENT_AMOUNT}} on the first day of each calendar month. Late payments shall incur a penalty fee of 5%.

4. SECURITY DEPOSIT
Upon execution of this Lease, the Tenant shall deposit the sum of {{SECURITY_DEPOSIT}} as security for any damages caused to the Premises during the lease term.

5. MAINTENANCE AND UTILITIES
The Tenant shall keep the Premises clean and sanitary. The Tenant is responsible for paying all utility bills, including water, gas, electricity, and internet.

IN WITNESS WHEREOF, the parties have signed this Residential Lease.

___________________________            ___________________________
Landlord: {{PARTY_A}}                  Tenant: {{PARTY_B}}
Date:                                  Date:
""",
            "Employment Contract": """EMPLOYMENT AGREEMENT

This Employment Agreement (the "Agreement") is made effective as of {{START_DATE}}, by and between:
Employer: {{PARTY_A}}, located at {{ADDRESS_A}}
and
Employee: {{PARTY_B}}, residing at {{ADDRESS_B}}.

1. POSITION AND DUTIES
The Employee is hired for the position of {{JOB_TITLE}}. The Employee agrees to perform all duties associated with this role in a professional and diligent manner.

2. COMPENSATION AND BENEFITS
The Employer shall pay the Employee a salary of {{SALARY}} per month, payable in accordance with the Employer's standard payroll cycles, subject to applicable tax withholdings.

3. TERM AND DURATION
This agreement shall commence on {{START_DATE}} and remain in effect for a term of {{DURATION}} or until terminated in accordance with Section 4.

4. TERMINATION RULES
Either party may terminate this agreement at any time, with or without cause, by providing thirty (30) days written notice to the other party.

IN WITNESS WHEREOF, the parties have executed this Agreement.

___________________________            ___________________________
For {{PARTY_A}} (Employer)             For {{PARTY_B}} (Employee)
Date:                                  Date:
""",
            "Service Agreement": """SERVICE AGREEMENT

This Service Agreement (the "Agreement") is entered into as of {{START_DATE}} by and between:
Client: {{PARTY_A}}, located at {{ADDRESS_A}}
and
Service Provider: {{PARTY_B}}, residing or located at {{ADDRESS_B}}.

1. SCOPE OF SERVICES
The Service Provider agrees to perform the consulting, engineering, or creative services described as: {{SCOPE_OF_SERVICES}}.

2. FEES AND PAYMENTS
The Client shall pay the Service Provider a service fee of {{FEES}} for deliverables completed in a professional and timely manner.

3. TERM AND INTELLECTUAL PROPERTY
This agreement runs for a term of {{DURATION}}. Upon final receipt of payments, all intellectual property rights in the deliverables shall transfer to the Client.

4. INDEPENDENT CONTRACTOR
The Service Provider is an independent contractor. Nothing in this Agreement shall create an employer-employee relationship or partnership.

IN WITNESS WHEREOF, the parties have executed this Service Agreement.

___________________________            ___________________________
Client: {{PARTY_A}}                     Service Provider: {{PARTY_B}}
Date:                                  Date:
""",
        }

        for name, content in templates.items():
            filename = name.lower().replace(" ", "_") + ".txt"
            path = os.path.join(self.template_dir, filename)
            if not os.path.exists(path):
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(content.strip())
                    logger.info("[Doc Generator] Created default template: %s", filename)
                except OSError as e:
                    logger.error("[Doc Generator] Could not write template file %s: %s", filename, e)

    def get_filled_template(self, agreement_type, data):
        """Loads a template file and merges placeholder values."""
        if not agreement_type:
            agreement_type = "NDA"

        filename = agreement_type.lower().replace(" ", "_") + ".txt"
        path = os.path.join(self.template_dir, filename)

        # Load template
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
            except OSError as e:
                logger.error("[Doc Generator] Could not read template file %s: %s", filename, e)
                content = "LEGAL AGREEMENT\n\nTitle: {{TITLE}}\nDate: {{START_DATE}}\nParty A: {{PARTY_A}}\nParty B: {{PARTY_B}}\nDuration: {{DURATION}}\n"
        else:
            # Fallback generic template
            content = "LEGAL AGREEMENT\n\nTitle: {{TITLE}}\nDate: {{START_DATE}}\nParty A: {{PARTY_A}}\nParty B: {{PARTY_B}}\nDuration: {{DURATION}}\n"

        # Replace standard variables
        content = content.replace("{{PARTY_A}}", data.get("party_a", "Party A"))
        content = content.replace("{{PARTY_B}}", data.get("party_b", "Party B"))
        content = content.replace(
            "{{START_DATE}}", data.get("start_date", datetime.today().strftime("%Y-%m-%d"))
        )
        content = content.replace("{{DURATION}}", data.get("duration", "1 Year"))
        content = content.replace("{{ADDRESS_A}}", data.get("address_a", "Address A"))
        content = content.replace("{{ADDRESS_B}}", data.get("address_b", "Address B"))

        # Replace template-specific variables
        content = content.replace(
            "{{ADDRESS_PROPERTY}}",
            data.get("address_property", data.get("address_b", "Premises Address")),
        )
        content = content.replace("{{RENT_AMOUNT}}", data.get("rent_amount", "$1500"))
        content = content.replace("{{SECURITY_DEPOSIT}}", data.get("security_deposit", "$1500"))
        content = content.replace("{{JOB_TITLE}}", data.get("job_title", "Software Engineer"))
        content = content.replace("{{SALARY}}", data.get("salary", "$5000"))
        content = content.replace(
            "{{SCOPE_OF_SERVICES}}", data.get("scope_of_services", "Software Consulting Services")
        )
        content = content.replace("{{FEES}}", data.get("fees", "$100 per hour"))

        return content

    def generate_pdf(self, title, text, filename):
        """Generates a beautifully styled PDF document using ReportLab."""
        if not text:
            text = "No content provided."

        filepath = os.path.join(self.upload_dir, filename)

        doc = SimpleDocTemplate(
            filepath, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54
        )

        styles = getSampleStyleSheet()

        # Custom elegant typography
        title_style = ParagraphStyle(
            name="DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#1A365D"),
            alignment=1,
            spaceAfter=15,
        )

        body_style = ParagraphStyle(
            name="DocBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            textColor=colors.HexColor("#2D3748"),
            spaceAfter=12,
        )

        story = []

        paragraphs = text.split("\n")

        is_first = True
        for p in paragraphs:
            p_stripped = p.strip()
            if not p_stripped:
                # Add a small spacer for blank lines to preserve paragraph spacing
                story.append(Spacer(1, 6))
                continue

            # HTML-escape to prevent ReportLab XML parser crashes on &, <, > chars
            safe_text = html.escape(p_stripped)

            if is_first:
                story.append(Paragraph(safe_text, title_style))
                story.append(
                    HRFlowable(
                        width="100%",
                        thickness=1.5,
                        color=colors.HexColor("#1A365D"),
                        spaceBefore=2,
                        spaceAfter=15,
                    )
                )
                is_first = False
            else:
                story.append(Paragraph(safe_text, body_style))

        # If story is empty (no non-blank paragraphs), add placeholder
        if not story:
            story.append(Paragraph("(No content)", body_style))

        try:
            doc.build(story)
        except Exception as e:
            logger.error("[Doc Generator] PDF build error for '%s': %s", filename, e)
            raise

        return filepath

    def generate_docx(self, title, text, filename):
        """Generates a standard MS Word contract using python-docx."""
        if not text:
            text = "No content provided."

        filepath = os.path.join(self.upload_dir, filename)
        doc = DocxDocument()

        # Setup margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        paragraphs = text.split("\n")

        is_first = True
        for p in paragraphs:
            p_stripped = p.strip()
            if not p_stripped:
                # Add an empty paragraph for blank lines
                doc.add_paragraph("")
                continue

            if is_first:
                p_title = doc.add_paragraph()
                p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p_title.add_run(p_stripped)
                run.bold = True
                run.font.name = "Arial"
                run.font.size = Pt(16)
                run.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
                is_first = False
                # Add horizontal border / spacing
                separator = doc.add_paragraph("─" * 50)
                separator.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p_body = doc.add_paragraph()
                p_body.alignment = WD_ALIGN_PARAGRAPH.LEFT
                run = p_body.add_run(p_stripped)
                run.font.name = "Arial"
                run.font.size = Pt(11)

        try:
            doc.save(filepath)
        except Exception as e:
            logger.error("[Doc Generator] DOCX save error for '%s': %s", filename, e)
            raise

        return filepath
