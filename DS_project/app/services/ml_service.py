import os
import logging
import joblib

logger = logging.getLogger(__name__)


class MLClassifierService:
    def __init__(self):
        base_dir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        self.model_path = os.path.join(base_dir, "app", "services", "models", "ml_model.joblib")
        self.vec_path = os.path.join(base_dir, "app", "services", "models", "vectorizer.joblib")

        self.model = None
        self.vectorizer = None
        self.load_model()

    def load_model(self):
        """Loads serialized model and vectorizer from disk if they exist."""
        if os.path.exists(self.model_path) and os.path.exists(self.vec_path):
            try:
                self.model = joblib.load(self.model_path)
                self.vectorizer = joblib.load(self.vec_path)
                logger.info("[ML Service] Serialized model and vectorizer loaded successfully.")
            except Exception as e:
                logger.error(
                    "[ML Service] Error loading model: %s. Falling back to rule-based classification.", e
                )
                self.model = None
                self.vectorizer = None
        else:
            logger.warning(
                "[ML Service] Model binaries not found on disk. Rule-based classifier fallback is active."
            )

    def predict(self, text):
        """Classifies raw text into one of the 4 legal document categories."""
        if not text or not isinstance(text, str):
            return "NDA"

        # Use ML classifier if loaded
        if self.model is not None and self.vectorizer is not None:
            try:
                features = self.vectorizer.transform([text])
                prediction = self.model.predict(features)
                return str(prediction[0])
            except Exception as e:
                logger.error("[ML Service] Prediction exception: %s. Falling back.", e)

        # Rule-based fallback if ML model is unavailable
        return self._rule_based_predict(text)

    def _rule_based_predict(self, text):
        """Keyword-based fallback classifier for when the ML model is unavailable."""
        text_lower = text.lower()
        if (
            "lease" in text_lower
            or "tenant" in text_lower
            or "landlord" in text_lower
            or "premises" in text_lower
            or "rental" in text_lower
        ):
            return "Rental Agreement"
        elif (
            "employee" in text_lower
            or "employer" in text_lower
            or "salary" in text_lower
            or "job title" in text_lower
        ):
            return "Employment Contract"
        elif (
            "service provider" in text_lower
            or "client" in text_lower
            or "deliverables" in text_lower
            or "independent contractor" in text_lower
        ):
            return "Service Agreement"
        else:
            return "NDA"
