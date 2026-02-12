from functools import lru_cache

class ModelRegistry:
    def __init__(self):
        self.models = {}

    def load(self, name: str, path: str):
        # TODO: load your OCR/ML model here (paddle/torch/etc.)
        # Example placeholder:
        self.models[name] = {"path": path, "ready": True}

    def get(self, name: str):
        return self.models[name]

@lru_cache
def get_registry() -> ModelRegistry:
    return ModelRegistry()
