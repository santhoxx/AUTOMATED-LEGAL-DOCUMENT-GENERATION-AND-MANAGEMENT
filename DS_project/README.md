# Automated Legal Document Generation and Management System

An AI-powered web application designed for automated legal drafting, named entity parsing, document history tracking, clause translation, and chat-based contract compilation.

---

## 🚀 Key Features
- **Phase 1 (ML Classification)**: Classifies uploaded legal drafts using TF-IDF feature extraction and Random Forest networks.
- **Phase 2 (DL Comparison)**: Uses a PyTorch Deep Neural Network sequence classifier to predict agreement categories, with a performance comparison matrix.
- **Phase 3 (NLP NER)**: Extracts Parties, Company names, Addresses, Dates, and Durations from documents using spaCy NER.
- **Phase 4 (SLM Translation)**: Translates legalese clauses into plain English and generates executive summaries.
- **Phase 5 (LLD Designs)**: Provides full class, sequence, ER, and layout design blueprints.
- **Phase 6 (Generative AI Exporters)**: Merges values into legal templates, generating PDFs (via ReportLab) and Word DOCX drafts.
- **Phase 7 (Agentic Assistant)**: Features a conversational ReAct agent to automate drafting and query documents.

---

## 🛠️ Technology Stack
- **Frontend**: HTML5, CSS3, Bootstrap 5, Javascript
- **Backend**: Python Flask, Flask-Login, Flask-SQLAlchemy
- **AI / NLP**: spaCy, PyTorch, Scikit-learn, Google Gemini / OpenAI APIs
- **Document Export**: ReportLab, python-docx
- **Database**: SQLite (Local development), MySQL (Production ready)

---

## ⚙️ Installation & Setup

### 1. Prerequisites
Ensure Python 3.10+ is installed on your local machine.

### 2. Setup Virtual Environment & Install Dependencies
Open your terminal (PowerShell or Bash) in the project root:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On macOS/Linux:
source venv/bin/activate

# Install required python packages
pip install -r requirements.txt
```

### 3. Setup NLP Language Models
Download spaCy's English core dictionary model:
```bash
python -m spacy download en_core_web_sm
```

### 4. Train Classifiers (ML & DL)
Execute the training scripts to compile and serialize the Random Forest and PyTorch model binaries to disk:
```bash
# Train Phase 1: Machine Learning Random Forest
python scripts/train_ml.py

# Train Phase 2: Deep Learning Neural Network
python scripts/train_dl.py
```

### 5. Run Verification Tests
Verify all system services (ML training, spaCy entity parsing, SLM fallbacks, PDF generation) are operating 100% correctly:
```bash
python test_pipelines.py
```

### 6. Configure API Keys (Optional)
For advanced generative summaries and chat queries, export your Google Gemini or OpenAI API keys:
```bash
# On Windows PowerShell:
$env:GEMINI_API_KEY="your_api_key_here"

# On macOS/Linux:
export GEMINI_API_KEY="your_api_key_here"
```
*Note: If no API keys are found, the application switches to a robust, local rule-based fallback and glossary mode.*

### 7. Run the Web Application
```bash
python run.py
```
Open [http://localhost:5000](http://localhost:5000) in your web browser.

---

## 🔐 Seed User Credentials
The database is auto-seeded with an administrator account:
- **Email**: `admin@legaldocgen.com`
- **Password**: `adminpass123`
- **Role**: `Admin`

To create general users, navigate to the `/register` route in the UI.
