from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import User, Document, ChatHistory

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
@login_required
def admin_panel():
    # Role checking
    if current_user.role != "Admin":
        flash("Permission denied. Admin credentials required.", "danger")
        return redirect(url_for("dashboard.home"))

    users = User.query.order_by(User.created_at.desc()).all()
    documents = Document.query.order_by(Document.created_at.desc()).limit(10).all()

    # Calculate global indicators
    total_users = User.query.count()
    total_docs = Document.query.count()
    total_chats = ChatHistory.query.count()

    stats = {"users_count": total_users, "docs_count": total_docs, "chats_count": total_chats}

    return render_template("admin.html", users=users, recent_documents=documents, stats=stats)
