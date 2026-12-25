from fastapi import Request

from application.features.ml_model.singleton import ModelRegistry


def get_model_registry(request: Request) -> ModelRegistry:
    return request.app.state.model_registry
