from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), default="User")  # 'User' or 'Admin'
    # FIX: datetime.utcnow is deprecated in Python 3.12+; use datetime.now(timezone.utc)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    documents = db.relationship(
        "Document", backref="owner", lazy=True, cascade="all, delete-orphan"
    )
    chat_logs = db.relationship(
        "ChatHistory", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    def __init__(self, username=None, email=None, role="User", **kwargs):
        self.username = username
        self.email = email
        self.role = role
        for k, v in kwargs.items():
            setattr(self, k, v)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    agreement_type = db.Column(db.String(100), nullable=False)  # NDA, Lease, Employment, Service
    party_a = db.Column(db.String(200), nullable=True)
    party_b = db.Column(db.String(200), nullable=True)
    duration = db.Column(db.String(100), nullable=True)
    start_date = db.Column(db.Date, nullable=True)
    # FIX: db.Text(length=...) is not supported on all backends (e.g. SQLite); use plain db.Text
    raw_text = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, nullable=True)
    file_path_pdf = db.Column(db.String(300), nullable=True)
    file_path_docx = db.Column(db.String(300), nullable=True)
    # FIX: deprecated utcnow → timezone-aware lambda
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __init__(
        self,
        user_id=None,
        title=None,
        agreement_type=None,
        party_a=None,
        party_b=None,
        duration=None,
        start_date=None,
        raw_text=None,
        summary=None,
        file_path_pdf=None,
        file_path_docx=None,
        created_at=None,
        **kwargs
    ):
        self.user_id = user_id
        self.title = title
        self.agreement_type = agreement_type
        self.party_a = party_a
        self.party_b = party_b
        self.duration = duration
        self.start_date = start_date
        self.raw_text = raw_text
        self.summary = summary
        self.file_path_pdf = file_path_pdf
        self.file_path_docx = file_path_docx
        if created_at is not None:
            self.created_at = created_at
        for k, v in kwargs.items():
            setattr(self, k, v)


class ChatHistory(db.Model):
    __tablename__ = "chat_histories"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    # FIX: deprecated utcnow → timezone-aware lambda
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __init__(self, user_id=None, message=None, response=None, created_at=None, **kwargs):
        self.user_id = user_id
        self.message = message
        self.response = response
        if created_at is not None:
            self.created_at = created_at
        for k, v in kwargs.items():
            setattr(self, k, v)

