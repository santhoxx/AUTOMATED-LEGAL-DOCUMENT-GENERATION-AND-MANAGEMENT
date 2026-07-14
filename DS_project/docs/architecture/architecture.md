# Low-Level Design (LLD) - Automated Legal Document Generation and Management

This document defines the architectural blueprints, database patterns, API structures, and software layouts for the system.

---

## 1. System Architecture

The application is structured around a traditional client-server layout, supplemented by offline analytical components (Machine Learning / NLP) and online cognitive services (Gemini/OpenAI GenAI APIs).

```mermaid
graph TD
    Client[Web Browser Client] <-->|HTTPS / JSON / AJAX| Server[Flask Application Server]
    
    subgraph Core Web Modules
        Server <--> Auth[Auth Manager: Flask-Login]
        Server <--> ORM[SQLAlchemy ORM]
        ORM <--> DB[(SQLite / MySQL Database)]
    end

    subgraph Service Layer
        Server -->|Pipeline Calls| Classifier[ML & DL Classifiers]
        Server -->|Named Entities| NER[spaCy NER Extractor]
        Server -->|Generation / Summary| LLM[SLM & GenAI API Wrapper]
        Server -->|PDF/DOCX Output| Exporter[ReportLab & python-docx]
    end
```

---

## 2. Component Diagram

```mermaid
classDiagram
    class FlaskApp {
        +run()
        +register_blueprints()
    }
    class AuthController {
        +login()
        +register()
        +logout()
    }
    class DashboardController {
        +get_dashboard_stats()
        +list_documents()
        +delete_document()
    }
    class DocumentController {
        +generate_document()
        +upload_document()
        +download_pdf()
        +download_docx()
    }
    class ChatController {
        +chat_assistant()
        +explain_clause()
    }
    class ML_Service {
        +predict(text)
    }
    class DL_Service {
        +predict(text)
    }
    class NLP_Service {
        +extract_entities(text)
    }
    class SLM_Service {
        +summarize_document(text)
        +explain_clause(title, text)
    }
    class Export_Service {
        +generate_pdf(data)
        +generate_docx(data)
    }
    class Agent_Service {
        +process_message(msg)
    }

    FlaskApp --> AuthController
    FlaskApp --> DashboardController
    FlaskApp --> DocumentController
    FlaskApp --> ChatController
    
    DocumentController --> ML_Service
    DocumentController --> DL_Service
    DocumentController --> NLP_Service
    DocumentController --> Export_Service
    DocumentController --> SLM_Service
    
    ChatController --> Agent_Service
    Agent_Service --> NLP_Service
    Agent_Service --> SLM_Service
    Agent_Service --> Export_Service
```

---

## 3. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS {
        int id PK
        string username
        string email
        string password_hash
        string role
        timestamp created_at
    }
    DOCUMENTS {
        int id PK
        int user_id FK
        string title
        string agreement_type
        string party_a
        string party_b
        string duration
        date start_date
        longtext raw_text
        text summary
        string file_path_pdf
        string file_path_docx
        timestamp created_at
    }
    CHAT_HISTORIES {
        int id PK
        int user_id FK
        text message
        text response
        timestamp created_at
    }

    USERS ||--o{ DOCUMENTS : "owns"
    USERS ||--o{ CHAT_HISTORIES : "creates"
```

---

## 4. Class Diagram (Data Entities)

```mermaid
classDiagram
    class User {
        +int id
        +string username
        +string email
        +string password_hash
        +string role
        +datetime created_at
        +set_password(password)
        +check_password(password)
    }
    class Document {
        +int id
        +int user_id
        +string title
        +string agreement_type
        +string party_a
        +string party_b
        +string duration
        +date start_date
        +string raw_text
        +string summary
        +string file_path_pdf
        +string file_path_docx
        +datetime created_at
    }
    class ChatHistory {
        +int id
        +int user_id
        +string message
        +string response
        +datetime created_at
    }

    User "1" *-- "many" Document
    User "1" *-- "many" ChatHistory
```

---

## 5. Sequence Diagram - Document Lifecycle

```mermaid
sequenceDiagram
    actor User
    participant Frontend as Frontend Browser
    participant Flask as Flask Server
    participant DB as SQLAlchemy DB
    participant NLP as spaCy Service
    participant SLM as SLM/GenAI Service
    participant Export as Export Service

    User->>Frontend: Enter terms & click Generate
    Frontend->>Flask: POST /generate (parameters)
    Flask->>NLP: parse text details (NER verification)
    NLP-->>Flask: returns refined parameters
    Flask->>SLM: write agreement paragraphs using template + variables
    SLM-->>Flask: returns legal document text & summary
    Flask->>Export: build PDF and DOCX binaries
    Export-->>Flask: returns disk filepaths
    Flask->>DB: save Document record
    DB-->>Flask: transaction success
    Flask-->>Frontend: returns 201 JSON / Redirect
    Frontend-->>User: renders document with download links
```

---

## 6. API Design

### 1. Authentication
* **POST `/register`**
  - Payload: `{"username": "jdoe", "email": "jdoe@example.com", "password": "securepassword"}`
  - Response: `302 Redirect to /login`
* **POST `/login`**
  - Payload: `{"email": "jdoe@example.com", "password": "securepassword"}`
  - Response: `302 Redirect to /dashboard`

### 2. Document Handling
* **POST `/api/documents/classify`**
  - Payload: `{"text": "Raw contract string uploaded by user..."}`
  - Response: `{"agreement_type": "NDA", "confidence_model": "Random Forest"}`
* **POST `/api/documents/extract`**
  - Payload: `{"text": "Complete agreement text..."}`
  - Response: `{"party_a": "Google LLC", "party_b": "John Doe", "duration": "1 year", "start_date": "2026-08-01"}`
* **POST `/generate`**
  - Payload: `{"title": "My NDA", "agreement_type": "NDA", "party_a": "Alice", "party_b": "Bob", "start_date": "2026-07-12", "duration": "2 years", "additional_clauses": "..."}`
  - Response: `302 Redirect to /document/<id>`

### 3. Agentic Chat Assistant
* **POST `/api/chat`**
  - Payload: `{"message": "Generate a rental agreement for Landlord Jane and Tenant Mark for $1200 monthly"}`
  - Response: `{"response": "I have created the Rental Agreement between Jane and Mark...", "action_taken": "generate_document", "document_id": 14}`
* **POST `/api/clause/explain`**
  - Payload: `{"title": "Indemnification", "text": "The Service Provider shall indemnify and hold harmless..."}`
  - Response: `{"explanation": "This clause means that the service provider will cover any legal costs..."}`
