import os
from datetime import date
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    jsonify,
    current_app,
)
from flask_login import login_required, current_user
from app.models import db, Document

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/dashboard")
@login_required
def home():
    search_query = request.args.get("search", "").strip()
    filter_type = request.args.get("type", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10

    # Base query for filtered table display
    query = Document.query.filter_by(user_id=current_user.id)

    if filter_type:
        query = query.filter_by(agreement_type=filter_type)

    if search_query:
        query = query.filter(
            Document.title.like(f"%{search_query}%")
            | Document.party_a.like(f"%{search_query}%")
            | Document.party_b.like(f"%{search_query}%")
        )

    # Paginated results for the history table
    pagination = query.order_by(Document.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    documents = pagination.items

    # Calculate dashboard statistics from ALL user documents (unfiltered)
    all_docs = Document.query.filter_by(user_id=current_user.id).all()
    today = date.today()

    stats = {
        "total": len(all_docs),
        "nda": sum(1 for d in all_docs if d.agreement_type == "NDA"),
        "employment": sum(1 for d in all_docs if d.agreement_type == "Employment Contract"),
        "rental": sum(1 for d in all_docs if d.agreement_type == "Rental Agreement"),
        "service": sum(1 for d in all_docs if d.agreement_type == "Service Agreement"),
        "today": sum(1 for d in all_docs if d.created_at and d.created_at.date() == today),
    }

    # Recent documents (last 5)
    recent_docs = (
        Document.query.filter_by(user_id=current_user.id)
        .order_by(Document.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        documents=documents,
        stats=stats,
        search_query=search_query,
        filter_type=filter_type,
        pagination=pagination,
        recent_docs=recent_docs,
    )


# ─── JSON API: Dashboard Stats (for AJAX auto-update) ─────────────────────────


@dashboard_bp.route("/api/dashboard/stats")
@login_required
def api_dashboard_stats():
    """Returns dashboard card statistics as JSON for client-side auto-refresh."""
    all_docs = Document.query.filter_by(user_id=current_user.id).all()
    today = date.today()

    stats = {
        "total": len(all_docs),
        "nda": sum(1 for d in all_docs if d.agreement_type == "NDA"),
        "employment": sum(1 for d in all_docs if d.agreement_type == "Employment Contract"),
        "rental": sum(1 for d in all_docs if d.agreement_type == "Rental Agreement"),
        "service": sum(1 for d in all_docs if d.agreement_type == "Service Agreement"),
        "today": sum(1 for d in all_docs if d.created_at and d.created_at.date() == today),
    }
    return jsonify(stats)


# ─── JSON API: History with Search/Filter/Pagination ───────────────────────────


@dashboard_bp.route("/api/history")
@login_required
def api_history():
    """Returns paginated document history as JSON with search and filter support."""
    search_query = request.args.get("search", "").strip()
    filter_type = request.args.get("type", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = Document.query.filter_by(user_id=current_user.id)

    if filter_type:
        query = query.filter_by(agreement_type=filter_type)
    if search_query:
        query = query.filter(
            Document.title.like(f"%{search_query}%")
            | Document.party_a.like(f"%{search_query}%")
            | Document.party_b.like(f"%{search_query}%")
        )

    pagination = query.order_by(Document.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    docs = []
    for d in pagination.items:
        docs.append(
            {
                "id": d.id,
                "title": d.title,
                "agreement_type": d.agreement_type,
                "party_a": d.party_a,
                "party_b": d.party_b,
                "duration": d.duration,
                "start_date": d.start_date.strftime("%Y-%m-%d") if d.start_date else None,
                "created_at": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else None,
                "has_pdf": bool(d.file_path_pdf),
                "has_docx": bool(d.file_path_docx),
            }
        )

    return jsonify(
        {
            "documents": docs,
            "page": pagination.page,
            "pages": pagination.pages,
            "total": pagination.total,
            "has_prev": pagination.has_prev,
            "has_next": pagination.has_next,
        }
    )


# ─── Delete Document ───────────────────────────────────────────────────────────


@dashboard_bp.route("/document/delete/<int:doc_id>", methods=["POST"])
@login_required
def delete_document(doc_id):
    document = Document.query.get_or_404(doc_id)

    # Security check: User can only delete their own documents (or Admin can delete any)
    if document.user_id != current_user.id and current_user.role != "Admin":
        flash("Unauthorized action.", "danger")
        return redirect(url_for("dashboard.home"))

    # Attempt to remove physically saved files if they exist
    for file_name in [document.file_path_pdf, document.file_path_docx]:
        if file_name:
            full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], file_name)
            if os.path.exists(full_path):
                try:
                    os.remove(full_path)
                except Exception as e:
                    print(f"Error removing physical document file: {e}")

    db.session.delete(document)
    db.session.commit()

    flash("Document deleted successfully.", "success")
    return redirect(url_for("dashboard.home"))


# ─── JSON Delete API ───────────────────────────────────────────────────────────


@dashboard_bp.route("/api/document/delete/<int:doc_id>", methods=["POST"])
@login_required
def api_delete_document(doc_id):
    """Deletes a document and returns JSON response for AJAX operations."""
    document = Document.query.get_or_404(doc_id)

    if document.user_id != current_user.id and current_user.role != "Admin":
        return jsonify({"error": "Unauthorized action."}), 403

    for file_name in [document.file_path_pdf, document.file_path_docx]:
        if file_name:
            full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], file_name)
            if os.path.exists(full_path):
                try:
                    os.remove(full_path)
                except Exception as e:
                    print(f"Error removing physical document file: {e}")

    db.session.delete(document)
    db.session.commit()

    return jsonify({"success": True, "message": "Document deleted successfully."})
