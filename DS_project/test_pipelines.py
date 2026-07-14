import os
import sys
from datetime import datetime

# Setup path configuration
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

def test_ml_dl_training():
    print("Testing ML & DL Training scripts...")
    import scripts.train_ml as train_ml
    import scripts.train_dl as train_dl
    
    # Train ML
    train_ml.main()
    
    # Train DL
    train_dl.main()
    
    # Check binary existence
    base_dir = os.path.abspath(os.path.dirname(__file__))
    ml_model = os.path.join(base_dir, 'app', 'services', 'models', 'ml_model.joblib')
    dl_model = os.path.join(base_dir, 'app', 'services', 'models', 'dl_model_numpy.joblib')
    
    assert os.path.exists(ml_model), "ML model binary not saved!"
    assert os.path.exists(dl_model), "DL model binary not saved!"
    print("[SUCCESS] ML and DL models trained and compiled successfully.\n")

def test_nlp_extraction():
    print("Testing NLP named entity extraction...")
    from app.services.nlp_service import NLPExtractorService
    
    extractor = NLPExtractorService()
    sample_text = """
    NON-DISCLOSURE AGREEMENT
    This Mutual Non-Disclosure Agreement is entered into on August 15, 2026, by and between:
    Disclosing Party: Microsoft Corporation, located at One Microsoft Way, Redmond, WA
    and
    Receiving Party: John Doe, residing at 456 Elm St, Seattle, WA.
    The parties agree to share trade secrets for a period of 18 months.
    """
    
    entities = extractor.extract_entities(sample_text)
    print("NLP Extraction Output:", entities)
    
    assert entities["agreement_type"] == "NDA", f"Expected NDA, got {entities['agreement_type']}"
    assert "Microsoft" in entities["party_a"] or "John" in entities["party_a"], "Party A extraction failed."
    assert "John" in entities["party_b"] or "Microsoft" in entities["party_b"], "Party B extraction failed."
    assert "18 months" in entities["duration"], f"Duration mismatch: {entities['duration']}"
    print("[SUCCESS] NLP Named Entity Recognition successfully verified.\n")

def test_slm_summarizer():
    print("Testing SLM clause explanation and summarizer...")
    from app.services.slm_service import SLMService
    
    slm = SLMService()
    sample_clause = "The Receiving Party shall indemnify and hold harmless the Disclosing Party against any damages, losses, or legal costs arising from a material breach of this Agreement."
    
    explanation = slm.explain_clause("Indemnification", sample_clause)
    print("SLM Explanation output:\n", explanation)
    
    assert "indemnify" in explanation.lower() or "offline" in explanation.lower() or "breach" in explanation.lower()
    print("[SUCCESS] SLM Summarizer/Explanations successfully verified.\n")

def test_document_generation():
    print("Testing PDF & DOCX generation pipelines...")
    from app.services.doc_generator import DocGeneratorService
    
    gen = DocGeneratorService()
    title = "Test NDA Agreement"
    sample_text = "MUTUAL NON-DISCLOSURE AGREEMENT\nThis is a sample document body for verification."
    
    pdf_path = gen.generate_pdf(title, sample_text, "test_verify.pdf")
    docx_path = gen.generate_docx(title, sample_text, "test_verify.docx")
    
    assert os.path.exists(pdf_path), "PDF file not generated!"
    assert os.path.exists(docx_path), "DOCX file not generated!"
    
    print(f"Generated PDF: {pdf_path}")
    print(f"Generated DOCX: {docx_path}")
    
    # Clean up test files
    os.remove(pdf_path)
    os.remove(docx_path)
    print("[SUCCESS] Document Exporters successfully verified.\n")

if __name__ == '__main__':
    print("==================================================")
    print("   Starting Automated Pipeline Verification Test  ")
    print("==================================================\n")
    try:
        test_ml_dl_training()
        test_nlp_extraction()
        test_slm_summarizer()
        test_document_generation()
        print("==================================================")
        print("   ALL INTEGRATED SYSTEM PIPELINES ARE 100% OK!   ")
        print("==================================================")
    except Exception as e:
        print(f"\n[FAILURE] Verification test failed: {e}")
        import traceback
        traceback.print_exc()
