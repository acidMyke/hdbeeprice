from typing import Annotated

from fastapi import Depends, Request

from application.features.ml_model.singleton import ModelRegistry


def get_model_registry(request: Request) -> ModelRegistry:
    return request.app.state.model_registry


ModelRegistryDep = Annotated[ModelRegistry, Depends(get_model_registry)]
