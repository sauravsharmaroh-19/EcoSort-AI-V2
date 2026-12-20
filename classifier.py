"""Image validation and model inference. TensorFlow is loaded only when needed."""
import io
import json
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from categories import LABELS

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 8_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

class InvalidImage(ValueError):
    pass

class ModelUnavailable(RuntimeError):
    pass


def decode_image(data):
    if not data or len(data) > MAX_BYTES:
        raise InvalidImage("Choose an image up to 8 MB.")
    try:
        with Image.open(io.BytesIO(data)) as original:
            if original.format not in ALLOWED_FORMATS:
                raise InvalidImage("Only JPEG, PNG and WebP images are supported.")
            if original.width * original.height > MAX_PIXELS:
                raise InvalidImage("Image is too large (maximum 8 megapixels).")
            original.verify()
        with Image.open(io.BytesIO(data)) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")
            image.load()
            return image
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise InvalidImage("This file is not a valid supported image.") from exc


def image_to_array(image, size):
    """Use OpenCV for resizing when installed; Pillow fallback for core tests."""
    rgb = np.asarray(image, dtype=np.uint8)
    try:
        import cv2
        resized = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA if max(rgb.shape[:2]) > size else cv2.INTER_LINEAR)
    except ImportError:
        resized = np.asarray(image.resize((size, size), Image.Resampling.BILINEAR))
    return resized.astype(np.float32)


def make_result(probabilities, labels, threshold=0.65):
    p = np.asarray(probabilities, dtype=np.float64)
    if p.shape != (len(labels),) or not np.isfinite(p).all() or (p < 0).any() or abs(float(p.sum())-1) > 0.02:
        raise ModelUnavailable("The model returned an invalid prediction.")
    scores = sorted(zip(labels, p), key=lambda item: -item[1])
    label, confidence = scores[0]
    return {"label": label, "confidence": round(float(confidence)*100, 1), "uncertain": bool(confidence < threshold or label == "other"),
            "review_reason": "other" if label == "other" else ("low_confidence" if confidence < threshold else None),
            "scores": [{"label": name, "confidence": round(float(score)*100, 1)} for name, score in scores]}

class WasteClassifier:
    def __init__(self, model_dir, threshold=0.65):
        self.path = Path(model_dir)
        self.threshold = threshold
        self._model = None
        self._metadata = None
        self._lock = threading.Lock()

    def status(self):
        if self._model is not None:
            return {"ready": True, "state": "loaded", "message": "Seven-class V2 classifier is ready."}
        if not (self.path / "waste.keras").is_file() or not (self.path / "metadata.json").is_file():
            return {"ready": False, "state": "missing", "message": "Train the new seven-class V2 model to enable AI scans."}
        try:
            self.load()
            return {"ready": True, "state": "loaded", "message": "Seven-class V2 classifier is ready."}
        except ModelUnavailable:
            return {"ready": False, "state": "error", "message": "Model could not load. Check the README and installed dependencies."}

    def load(self):
        with self._lock:
            if self._model is not None:
                return
            if not (self.path / "waste.keras").is_file() or not (self.path / "metadata.json").is_file():
                raise ModelUnavailable("No trained model found. Follow the training steps in README.md.")
            try:
                import tensorflow as tf
                meta = json.loads((self.path / "metadata.json").read_text(encoding="utf-8"))
                labels = meta["labels"]
                size = meta["image_size"]
                if sorted(labels) != LABELS or len(labels) != len(LABELS) or not isinstance(size, int) or not 32 <= size <= 512:
                    raise ValueError("Invalid model metadata")
                model = tf.keras.models.load_model(self.path / "waste.keras", compile=False, safe_mode=True)
                if model.input_shape[1:] != (size, size, 3) or model.output_shape[-1] != len(labels):
                    raise ValueError("Unexpected model shape")
                self._metadata, self._model = meta, model
            except Exception as exc:
                raise ModelUnavailable("The trained model could not be loaded. Check model files and TensorFlow installation.") from exc

    def classify(self, image):
        self.load()
        size = self._metadata["image_size"]
        # Same RGB resize and 0–255 value range as the training pipeline.
        batch = np.expand_dims(image_to_array(image, size), 0)
        try:
            with self._lock:
                output = np.asarray(self._model(batch, training=False))[0]
        except Exception as exc:
            raise ModelUnavailable("Model inference failed.") from exc
        return make_result(output, self._metadata["labels"], self.threshold)
