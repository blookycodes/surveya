from abc import ABC, abstractmethod
import base64
import json
import re
from typing import Literal
import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import settings

FIELD_NAMES: tuple[str, ...] = ("owner", "survey_no", "area", "encumbrance")


class ExtractedFieldData(BaseModel):
    name: Literal["owner", "survey_no", "area", "encumbrance"]
    value: str
    confidence: float = Field(ge=0.0, le=1.0)


class VisionExtractionSchema(BaseModel):
    fields: list[ExtractedFieldData]


class ExtractionResult(BaseModel):
    fields: list[ExtractedFieldData]
    engine: str
    overall_confidence: float


def _mean_confidence(fields: list[ExtractedFieldData]) -> float:
    return round(sum(f.confidence for f in fields) / len(fields), 4) if fields else 0.0


def _low_confidence_fallback(engine: str) -> ExtractionResult:
    fields = [ExtractedFieldData(name=n, value="", confidence=0.10) for n in FIELD_NAMES]
    return ExtractionResult(fields=fields, engine=engine, overall_confidence=0.10)


class Extractor(ABC):
    """Base interface for land-record field extractors."""

    @abstractmethod
    def extract(
        self, scan_path: str, language: str = "eng", metadata: dict | None = None
    ) -> ExtractionResult:
        raise NotImplementedError


class TesseractExtractor(Extractor):
    """OCR extractor using OpenCV preprocessing and Tesseract (eng+tam+tel+hin)."""

    def extract(
        self, scan_path: str, language: str = "eng", metadata: dict | None = None
    ) -> ExtractionResult:
        try:
            import cv2  # lazy import so tests run without OpenCV/Tesseract installed
            import pytesseract
        except Exception:
            return _low_confidence_fallback("tesseract-unavailable")

        img = cv2.imread(scan_path)
        if img is None:
            return _low_confidence_fallback("tesseract-unreadable")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        try:
            data = pytesseract.image_to_data(
                thresh, lang="eng+tam+tel+hin", output_type=pytesseract.Output.DICT
            )
            text = " ".join(w for w in data.get("text", []) if w and w.strip())
            confs = [
                float(c) / 100.0 for c in data.get("conf", []) if str(c).isdigit() and int(c) >= 0
            ]
            avg_conf = round(sum(confs) / len(confs), 4) if confs else 0.25
        except Exception:
            return _low_confidence_fallback("tesseract-error")

        patterns = {
            "owner": r"Owner[:\s]+([A-Za-z.\s]+)",
            "survey_no": r"Survey(?:\s*No\.?)?[:\s]+([A-Za-z0-9/\-]+)",
            "area": r"Area[:\s]+([0-9]+(?:\.[0-9]+)?)",
            "encumbrance": r"Encumbrance[:\s]+([A-Za-z0-9\s]+)",
        }
        fields = []
        for name in FIELD_NAMES:
            match = re.search(patterns[name], text, re.IGNORECASE)
            val = match.group(1).strip() if match else ""
            conf = avg_conf if val else 0.20
            fields.append(
                ExtractedFieldData(name=name, value=val, confidence=min(max(conf, 0.0), 1.0))
            )
        return ExtractionResult(
            fields=fields, engine="tesseract", overall_confidence=_mean_confidence(fields)
        )


class VisionLLMExtractor(Extractor):
    """Vision LLM extractor requesting strict Pydantic-validated JSON; never guesses."""

    def extract(
        self, scan_path: str, language: str = "eng", metadata: dict | None = None
    ) -> ExtractionResult:
        if not settings.vision_api_url or not settings.vision_api_key:
            return _low_confidence_fallback("vision-unconfigured")
        try:
            with open(scan_path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
        except OSError:
            return _low_confidence_fallback("vision-unreadable")

        schema_json = json.dumps(VisionExtractionSchema.model_json_schema())
        payload = {
            "model": settings.vision_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"Extract land record fields strictly matching JSON schema: {schema_json}"
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Language hint: {language}. Return JSON only."},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    ],
                },
            ],
        }
        try:
            resp = httpx.post(
                settings.vision_api_url,
                headers={"Authorization": f"Bearer {settings.vision_api_key}"},
                json=payload,
                timeout=30.0,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = VisionExtractionSchema.model_validate_json(content)
            return ExtractionResult(
                fields=parsed.fields,
                engine="vision_llm",
                overall_confidence=_mean_confidence(parsed.fields),
            )
        except (httpx.HTTPError, KeyError, IndexError, ValidationError, json.JSONDecodeError):
            return _low_confidence_fallback("vision-invalid-json")


SEED_PRESETS: dict[str, list[dict]] = {
    "clean": [
        {"name": "owner", "value": "Murugan K.", "confidence": 0.95},
        {"name": "survey_no", "value": "112/3A", "confidence": 0.96},
        {"name": "area", "value": "2.40", "confidence": 0.93},
        {"name": "encumbrance", "value": "None", "confidence": 0.92},
    ],
    "mismatch": [
        {"name": "owner", "value": "Selvi R.", "confidence": 0.74},
        {"name": "survey_no", "value": "87/1", "confidence": 0.76},
        {"name": "area", "value": "1.80", "confidence": 0.63},
        {"name": "encumbrance", "value": "SBI Bank Lien", "confidence": 0.71},
    ],
    "double_sale": [
        {"name": "owner", "value": "Rao P.", "confidence": 0.58},
        {"name": "survey_no", "value": "204/2B", "confidence": 0.60},
        {"name": "area", "value": "0.95", "confidence": 0.57},
        {"name": "encumbrance", "value": "None", "confidence": 0.57},
    ],
}


class MockExtractor(Extractor):
    """Deterministic extractor returning seed-compatible fields for offline runs and tests."""

    def __init__(
        self, preset_fields: list[ExtractedFieldData] | None = None, engine_name: str = "mock"
    ) -> None:
        self.preset_fields = preset_fields
        self.engine_name = engine_name

    def extract(
        self, scan_path: str, language: str = "eng", metadata: dict | None = None
    ) -> ExtractionResult:
        if self.preset_fields is not None:
            fields = self.preset_fields
        else:
            key = "clean"
            low_path = (scan_path or "").lower()
            if "mismatch" in low_path or "87_1" in low_path:
                key = "mismatch"
            elif "double_sale" in low_path or "204_2b" in low_path:
                key = "double_sale"
            elif metadata and metadata.get("preset") in SEED_PRESETS:
                key = metadata["preset"]
            fields = [ExtractedFieldData(**item) for item in SEED_PRESETS[key]]
        return ExtractionResult(
            fields=fields, engine=self.engine_name, overall_confidence=_mean_confidence(fields)
        )


def extract_with_routing(
    scan_path: str,
    language: str = "eng",
    metadata: dict | None = None,
    primary: Extractor | None = None,
    fallback: Extractor | None = None,
    threshold: float | None = None,
) -> ExtractionResult:
    """Run primary extractor and fall back to vision extractor when any field < threshold."""
    cutoff = settings.ocr_fallback_threshold if threshold is None else threshold
    if primary is None and fallback is None:
        mode = settings.extractor_mode.lower()
        if mode == "mock":
            return MockExtractor().extract(scan_path, language, metadata)
        if mode == "tesseract":
            return TesseractExtractor().extract(scan_path, language, metadata)
        if mode == "vision":
            return VisionLLMExtractor().extract(scan_path, language, metadata)
        primary = TesseractExtractor()
        fallback = VisionLLMExtractor()

    assert primary is not None
    result = primary.extract(scan_path, language, metadata)
    if fallback is not None and any(f.confidence < cutoff for f in result.fields):
        return fallback.extract(scan_path, language, metadata)
    return result
