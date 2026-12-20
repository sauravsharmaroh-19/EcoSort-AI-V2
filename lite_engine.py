"""Small Linux inference runtime for the converted seven-class model."""
import json
import logging
import threading
from pathlib import Path
import numpy as np
from classifier import ModelUnavailable, image_to_array, make_result
from categories import LABELS


class LiteEngine:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.interpreter = None
        self.meta = None

    def load(self):
        if self.interpreter is not None:
            return
        with self.lock:
            if self.interpreter is not None:
                return
            try:
                from ai_edge_litert.interpreter import Interpreter
                meta = json.loads((self.path / "metadata.json").read_text(encoding="utf-8"))
                labels = meta["labels"]
                size = meta["image_size"]
                if meta.get("version") != 2 or sorted(labels) != LABELS or size != 224:
                    raise ValueError("Invalid V2 metadata")
                interpreter = Interpreter(model_path=str(self.path / "waste.tflite"), num_threads=1)
                interpreter.allocate_tensors()
                inputs, outputs = interpreter.get_input_details(), interpreter.get_output_details()
                if len(inputs) != 1 or len(outputs) != 1:
                    raise ValueError("Unexpected number of tensors")
                if tuple(inputs[0]["shape"]) != (1, size, size, 3) or tuple(outputs[0]["shape"]) != (1, len(labels)):
                    raise ValueError("Unexpected model shape")
                if inputs[0]["dtype"] != np.float32 or outputs[0]["dtype"] != np.float32:
                    raise ValueError("Expected float32 input and output")
                self.meta = meta
                self.input_index = inputs[0]["index"]
                self.output_index = outputs[0]["index"]
                self.interpreter = interpreter
            except Exception:
                logging.exception("LiteRT model load failed")
                raise ModelUnavailable("Cloud model is unavailable.") from None

    def status(self):
        try:
            self.load()
        except ModelUnavailable:
            return {"ready": False, "state": "error", "message": "Cloud model could not load."}
        return {"ready": True, "state": "loaded", "message": "Seven-class V2 classifier is ready (LiteRT)."}

    def classify(self, image):
        self.load()
        batch = np.expand_dims(image_to_array(image, self.meta["image_size"]), 0)
        try:
            with self.lock:
                self.interpreter.set_tensor(self.input_index, batch)
                self.interpreter.invoke()
                output = self.interpreter.get_tensor(self.output_index)[0]
        except Exception:
            logging.exception("LiteRT inference failed")
            raise ModelUnavailable("Cloud inference failed.") from None
        return make_result(output, self.meta["labels"])
