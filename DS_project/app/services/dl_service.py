import os
import logging
import numpy as np
import joblib

logger = logging.getLogger(__name__)


def relu(x):
    """ReLU activation: max(0, x) element-wise."""
    return np.maximum(0, x)


def softmax(x):
    """Numerically stable softmax along axis=1."""
    # Subtract row-wise max for numerical stability (prevents exp overflow)
    shift_x = x - np.max(x, axis=1, keepdims=True)
    exps = np.exp(shift_x)
    return exps / np.sum(exps, axis=1, keepdims=True)


class DLClassifierService:
    def __init__(self):
        base_dir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        self.model_path = os.path.join(
            base_dir, "app", "services", "models", "dl_model_numpy.joblib"
        )
        self.vec_path = os.path.join(
            base_dir, "app", "services", "models", "dl_vectorizer_numpy.joblib"
        )

        self.weights = None
        self.vectorizer = None
        self.label_map = {
            0: "NDA",
            1: "Employment Contract",
            2: "Rental Agreement",
            3: "Service Agreement",
        }
        self.load_model()

    def load_model(self):
        """Loads serialized Deep Learning model weights and vectorizer from disk."""
        if os.path.exists(self.model_path) and os.path.exists(self.vec_path):
            try:
                self.weights = joblib.load(self.model_path)
                self.vectorizer = joblib.load(self.vec_path)
                logger.info("[DL Service] NumPy DNN weights loaded successfully.")
            except Exception as e:
                logger.error("[DL Service] Error loading NumPy weights: %s", e)
                # FIX: Explicitly reset to None on failure so is-not-None checks work correctly
                self.weights = None
                self.vectorizer = None
        else:
            logger.warning("[DL Service] NumPy DNN binaries not found. DL predictions will use fallback.")

    def predict(self, text):
        """Classifies raw text into one of the 4 legal document categories using NumPy DNN."""
        if not text or not isinstance(text, str):
            return "NDA"

        # FIX: Use `is not None` instead of truthiness check on dict.
        # A dict falsy check fails if the dict is empty ({} is falsy but still a valid weights object).
        if self.weights is not None and self.vectorizer is not None:
            try:
                # Transform text using loaded vectorizer
                features = self.vectorizer.transform([text]).toarray()  # Shape: (1, N)

                # Retrieve weights
                W1 = self.weights["W1"]
                b1 = self.weights["b1"]
                W2 = self.weights["W2"]
                b2 = self.weights["b2"]
                W3 = self.weights["W3"]
                b3 = self.weights["b3"]

                # Forward Pass: Layer 1
                Z1 = np.dot(features, W1) + b1
                A1 = relu(Z1)

                # Forward Pass: Layer 2
                Z2 = np.dot(A1, W2) + b2
                A2 = relu(Z2)

                # Forward Pass: Output Layer
                Z3 = np.dot(A2, W3) + b3
                A3 = softmax(Z3)

                # Get predicted label index
                class_id = int(np.argmax(A3, axis=1)[0])
                return self.label_map.get(class_id, "NDA")
            except Exception as e:
                logger.error("[DL Service] DNN numpy inference exception: %s", e)

        # Fallback to simple keyword logic
        return self._rule_based_predict(text)

    def _rule_based_predict(self, text):
        """Keyword-based fallback classifier for when the DL model is unavailable."""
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
