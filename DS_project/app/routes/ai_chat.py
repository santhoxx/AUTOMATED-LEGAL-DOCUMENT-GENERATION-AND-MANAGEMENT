from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.models import db, ChatHistory
from app.services.agent_service import AgenticAssistantService
from app.services.slm_service import SLMService

ai_chat_bp = Blueprint("ai_chat", __name__)

agent_service = AgenticAssistantService()
slm_service = SLMService()


@ai_chat_bp.route("/chat")
@login_required
def chat_view():
    # Load recent user chat history
    history = (
        ChatHistory.query.filter_by(user_id=current_user.id)
        .order_by(ChatHistory.created_at.asc())
        .all()
    )
    return render_template("chat.html", chat_history=history)


@ai_chat_bp.route("/api/chat", methods=["POST"])
@login_required
def chat_api():
    data = request.json
    if not data or "message" not in data:
        return jsonify({"error": "No message body found"}), 400

    user_message = data["message"].strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Execute agent decision-making loop
    agent_output = agent_service.process_query(current_user.id, user_message)

    # Save dialog transaction logs
    chat_log = ChatHistory(  # type: ignore[call-arg]
        user_id=current_user.id, message=user_message, response=agent_output["response"]
    )
    db.session.add(chat_log)
    db.session.commit()

    return jsonify(
        {
            "response": agent_output["response"],
            "action_taken": agent_output["action_taken"],
            "document_id": agent_output["document_id"],
        }
    )


@ai_chat_bp.route("/api/clause/explain", methods=["POST"])
@login_required
def explain_clause_api():
    data = request.json
    if not data or "title" not in data or "text" not in data:
        return jsonify({"error": "Missing clause title or text parameters"}), 400

    title = data["title"]
    text = data["text"]

    explanation = slm_service.explain_clause(title, text)

    return jsonify({"clause_title": title, "explanation": explanation})
