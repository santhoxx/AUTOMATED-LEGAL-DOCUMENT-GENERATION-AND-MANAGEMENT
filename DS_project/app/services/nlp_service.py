import re
import sys
import logging
import spacy

logger = logging.getLogger(__name__)


class NLPExtractorService:
    def __init__(self):
        self.nlp = None
        self.load_spacy()

    def load_spacy(self):
        """Attempts to load en_core_web_sm, downloads it if missing, or falls back to a blank model."""
        try:
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("[NLP Service] Loaded spaCy model en_core_web_sm successfully.")
        except OSError:
            logger.warning("[NLP Service] spaCy model en_core_web_sm not found. Attempting to download...")
            try:
                import subprocess

                # FIX: Use sys.executable instead of "python" to ensure the correct Python
                # interpreter is used, especially when multiple Python versions are installed
                # or when running inside a virtual environment on Windows.
                subprocess.run(
                    [sys.executable, "-m", "spacy", "download", "en_core_web_sm"],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("[NLP Service] Downloaded and loaded en_core_web_sm.")
            except subprocess.CalledProcessError as e:
                logger.error(
                    "[NLP Service] spaCy download failed (exit code %d). Falling back to blank model. stderr: %s",
                    e.returncode,
                    e.stderr,
                )
                self.nlp = spacy.blank("en")
            except Exception as e:
                logger.error(
                    "[NLP Service] Failed to download spaCy model. Falling back to blank English model: %s", e
                )
                self.nlp = spacy.blank("en")

    def extract_entities(self, text):
        """Extracts Person, Company, Address, Date, Duration, and identifies Agreement Type."""
        results = {
            "party_a": "N/A",
            "party_b": "N/A",
            "company_names": [],
            "address": "N/A",
            "start_date": "N/A",
            "duration": "N/A",
            "agreement_type": "N/A",
        }

        if not text or not isinstance(text, str):
            return results

        # FIX: Guard against NLP being None (e.g. if spacy itself failed to import)
        if self.nlp is None:
            logger.warning("[NLP Service] NLP model is not loaded; returning empty results.")
            return results

        try:
            doc = self.nlp(text)
        except Exception as e:
            logger.error("[NLP Service] spaCy processing error: %s", e)
            return results

        # 1. Extract Parties (Persons / Organizations)
        persons = []
        organizations = []
        dates = []
        gpes = []

        for ent in doc.ents:
            if ent.label_ == "PERSON":
                persons.append(ent.text.strip())
            elif ent.label_ == "ORG":
                organizations.append(ent.text.strip())
            elif ent.label_ in ["DATE", "TIME"]:
                dates.append(ent.text.strip())
            elif ent.label_ in ["GPE", "LOC", "FAC"]:
                gpes.append(ent.text.strip())

        # Remove duplicates preserving order
        persons = list(dict.fromkeys(persons))
        organizations = list(dict.fromkeys(organizations))
        dates = list(dict.fromkeys(dates))
        gpes = list(dict.fromkeys(gpes))

        # Filter out generic contract terminology
        generic_terms = {
            "disclosing party",
            "receiving party",
            "first party",
            "second party",
            "employer",
            "employee",
            "landlord",
            "tenant",
            "client",
            "service provider",
            "licensor",
            "licensee",
            "agreement",
            "effective date",
            "confidential information",
            "party a",
            "party b",
        }

        filtered_persons = [p for p in persons if p.lower() not in generic_terms]
        filtered_orgs = [o for o in organizations if o.lower() not in generic_terms]

        results["company_names"] = filtered_orgs

        # Determine Party A and Party B from extracted names
        combined_parties = filtered_persons + filtered_orgs
        if len(combined_parties) >= 1:
            results["party_a"] = combined_parties[0]
        if len(combined_parties) >= 2:
            results["party_b"] = combined_parties[1]

        # 2. Extract Address
        # Heuristic: search around "located at", "residing at", "premises at"
        address_match = re.search(
            r"(?:located at|residing at|premises at|address of)\s+([^,\.\n]{10,100})",
            text,
            re.IGNORECASE,
        )
        if address_match:
            results["address"] = address_match.group(1).strip()
        elif gpes:
            results["address"] = ", ".join(gpes[:2])

        # 3. Extract Start Date
        date_match = re.search(
            r"(?:effective as of|commencing on|dated|date of|starting on)\s+([A-Za-z]+ \d+, \d{4}|\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})",
            text,
            re.IGNORECASE,
        )
        if date_match:
            results["start_date"] = date_match.group(1).strip()
        elif dates:
            # Look for date-like items in the first occurrences
            for d in dates:
                if re.search(r"\d{4}", d):  # Must contain a year
                    results["start_date"] = d
                    break

        # 4. Extract Duration
        # Regex search for years/months/days duration definitions
        duration_match = re.search(
            r"(?:term of|period of|duration of|for a period of)\s+(\d+\s+(?:years?|months?|days?|weeks?))",
            text,
            re.IGNORECASE,
        )
        if duration_match:
            results["duration"] = duration_match.group(1).strip()
        else:
            # Look for numbers followed by time duration in text
            dur_match_alt = re.search(r"\b\d+\s+(?:year|month|day|week)s?\b", text, re.IGNORECASE)
            if dur_match_alt:
                results["duration"] = dur_match_alt.group(0).strip()

        # 5. Classify Agreement Type based on title headings
        header_text = text[:300].lower()
        if "non-disclosure" in header_text or "confidentiality" in header_text:
            results["agreement_type"] = "NDA"
        elif "lease" in header_text or "rental" in header_text:
            results["agreement_type"] = "Rental Agreement"
        elif "employment" in header_text or "hire" in header_text:
            results["agreement_type"] = "Employment Contract"
        elif (
            "service agreement" in header_text
            or "consulting agreement" in header_text
            or "contractor" in header_text
        ):
            results["agreement_type"] = "Service Agreement"

        return results
