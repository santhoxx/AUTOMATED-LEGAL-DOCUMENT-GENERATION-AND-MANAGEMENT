import os
from datetime import datetime
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    send_from_directory,
    current_app,
    jsonify,
)
from flask_login import login_required, current_user
from app.models import db, Document
from app.services.ml_service import MLClassifierService
from app.services.dl_service import DLClassifierService
from app.services.nlp_service import NLPExtractorService
from app.services.slm_service import SLMService
from app.services.doc_generator import DocGeneratorService

document_bp = Blueprint("document", __name__)

# Initialize services
ml_service = MLClassifierService()
dl_service = DLClassifierService()
nlp_service = NLPExtractorService()
slm_service = SLMService()
doc_generator = DocGeneratorService()

# ─── Generate New Document ─────────────────────────────────────────────────────


@document_bp.route("/document/generate", methods=["GET", "POST"])
@login_required
def generate():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        agreement_type = request.form.get("agreement_type", "NDA").strip()
        party_a = request.form.get("party_a", "").strip()
        party_b = request.form.get("party_b", "").strip()
        duration = request.form.get("duration", "").strip()
        start_date_str = request.form.get("start_date", "").strip()

        # Validation
        if not title or not party_a or not party_b:
            flash("Title, Party A, and Party B are required fields.", "danger")
            return redirect(url_for("document.generate"))

        # Additional metadata variables
        data = {
            "party_a": party_a,
            "party_b": party_b,
            "duration": duration or "1 Year",
            "start_date": start_date_str or datetime.today().strftime("%Y-%m-%d"),
            "address_a": request.form.get("address_a", "Corporate Headquarters"),
            "address_b": request.form.get("address_b", "Representative Office"),
            # Custom template variables
            "address_property": request.form.get("address_property", ""),
            "rent_amount": request.form.get("rent_amount", ""),
            "security_deposit": request.form.get("security_deposit", ""),
            "job_title": request.form.get("job_title", ""),
            "salary": request.form.get("salary", ""),
            "scope_of_services": request.form.get("scope_of_services", ""),
            "fees": request.form.get("fees", ""),
        }

        # Build raw text by merging templates
        document_text = doc_generator.get_filled_template(agreement_type, data)

        # Generate files
        timestamp = int(datetime.utcnow().timestamp())
        pdf_filename = f"doc_{current_user.id}_{timestamp}.pdf"
        docx_filename = f"doc_{current_user.id}_{timestamp}.docx"

        try:
            doc_generator.generate_pdf(title, document_text, pdf_filename)
            doc_generator.generate_docx(title, document_text, docx_filename)
        except Exception as e:
            print(f"[Document Route] File generation error: {e}")
            flash("Error generating document files. The document text was saved.", "warning")
            pdf_filename = None
            docx_filename = None

        # Generate summary using SLM
        summary = slm_service.summarize_document(document_text)

        # Parse start_date
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except Exception:
            start_date = datetime.today().date()

        # Create database entry
        new_doc = Document(  # type: ignore[call-arg]
            user_id=current_user.id,
            title=title,
            agreement_type=agreement_type,
            party_a=party_a,
            party_b=party_b,
            duration=duration,
            start_date=start_date,
            raw_text=document_text,
            summary=summary,
            file_path_pdf=pdf_filename,
            file_path_docx=docx_filename,
        )

        db.session.add(new_doc)
        db.session.commit()

        flash("Legal document generated and saved successfully!", "success")
        return redirect(url_for("document.view_detail", doc_id=new_doc.id))

    return render_template("generate.html")


# ─── View Document Detail ──────────────────────────────────────────────────────


@document_bp.route("/document/<int:doc_id>")
@login_required
def view_detail(doc_id):
    document = Document.query.get_or_404(doc_id)
    if document.user_id != current_user.id and current_user.role != "Admin":
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.home"))

    return render_template("view_doc.html", document=document)


# ─── Edit Document ─────────────────────────────────────────────────────────────


@document_bp.route("/document/edit/<int:doc_id>", methods=["GET", "POST"])
@login_required
def edit_document(doc_id):
    document = Document.query.get_or_404(doc_id)

    if document.user_id != current_user.id and current_user.role != "Admin":
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        document.title = request.form.get("title", document.title).strip()
        document.agreement_type = request.form.get(
            "agreement_type", document.agreement_type
        ).strip()
        document.party_a = request.form.get("party_a", document.party_a).strip()
        document.party_b = request.form.get("party_b", document.party_b).strip()
        document.duration = request.form.get("duration", document.duration).strip()

        start_date_str = request.form.get("start_date", "").strip()
        if start_date_str:
            try:
                document.start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                pass

        # Regenerate files with updated data
        raw_text = request.form.get("raw_text", "").strip()
        if raw_text:
            document.raw_text = raw_text

        # Regenerate PDF/DOCX with updated text
        timestamp = int(datetime.utcnow().timestamp())
        pdf_filename = f"doc_{current_user.id}_{timestamp}.pdf"
        docx_filename = f"doc_{current_user.id}_{timestamp}.docx"

        try:
            # Remove old files
            for old_file in [document.file_path_pdf, document.file_path_docx]:
                if old_file:
                    old_path = os.path.join(current_app.config["UPLOAD_FOLDER"], old_file)
                    if os.path.exists(old_path):
                        os.remove(old_path)

            doc_generator.generate_pdf(document.title, document.raw_text, pdf_filename)
            doc_generator.generate_docx(document.title, document.raw_text, docx_filename)
            document.file_path_pdf = pdf_filename
            document.file_path_docx = docx_filename
        except Exception as e:
            print(f"[Document Route] File regeneration error: {e}")
            flash("Files could not be regenerated. Text content was saved.", "warning")

        # Regenerate summary
        document.summary = slm_service.summarize_document(document.raw_text)

        db.session.commit()
        flash("Document updated successfully!", "success")
        return redirect(url_for("document.view_detail", doc_id=doc_id))

    return render_template("edit_doc.html", document=document)


# ─── Download Document ─────────────────────────────────────────────────────────


@document_bp.route("/document/download/<string:file_format>/<int:doc_id>")
@login_required
def download(file_format, doc_id):
    document = Document.query.get_or_404(doc_id)
    if document.user_id != current_user.id and current_user.role != "Admin":
        flash("Unauthorized access.", "danger")
        return redirect(url_for("dashboard.home"))

    filename = document.file_path_pdf if file_format == "pdf" else document.file_path_docx
    if not filename:
        flash("Requested file version not found.", "danger")
        return redirect(url_for("document.view_detail", doc_id=doc_id))

    full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(full_path):
        flash("File not found on disk. Please regenerate the document.", "danger")
        return redirect(url_for("document.view_detail", doc_id=doc_id))

    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename, as_attachment=True)


# ─── NLP Analyze Raw Text API ─────────────────────────────────────────────────


@document_bp.route("/api/document/analyze", methods=["POST"])
@login_required
def analyze_raw_text():
    """Accepts uploaded raw text or text file, classifies type, and extracts named entities."""
    uploaded_text = ""

    # Handle direct text copy-paste or file upload
    if "file" in request.files and request.files["file"].filename != "":
        file = request.files["file"]
        try:
            uploaded_text = file.read().decode("utf-8", errors="ignore")
        except Exception as e:
            return jsonify({"error": f"Failed to read file: {e}"}), 400
    else:
        # FormData sends text fields via request.form, JSON via request.json
        if request.json:
            uploaded_text = request.json.get("text", "")
        else:
            uploaded_text = request.form.get("text", "")

    if not uploaded_text.strip():
        return jsonify({"error": "No text content submitted."}), 400

    # 1. Run Classification (ML and DL)
    agreement_ml = ml_service.predict(uploaded_text)
    agreement_dl = dl_service.predict(uploaded_text)

    # 2. Run Named Entity Recognition (spaCy)
    extracted = nlp_service.extract_entities(uploaded_text)

    # 3. Generate summary
    summary = slm_service.summarize_document(uploaded_text)

    response_data = {
        "classification": {
            "ml_model_prediction": agreement_ml,
            "dl_model_prediction": agreement_dl,
            "final_consensus": agreement_dl,
        },
        "entities": {
            "party_a": extracted.get("party_a", "N/A"),
            "party_b": extracted.get("party_b", "N/A"),
            "company_names": extracted.get("company_names", []),
            "address": extracted.get("address", "N/A"),
            "start_date": extracted.get("start_date", "N/A"),
            "duration": extracted.get("duration", "N/A"),
        },
        "summary": summary,
        "text_preview": uploaded_text[:500] + "..." if len(uploaded_text) > 500 else uploaded_text,
    }

    return jsonify(response_data)
