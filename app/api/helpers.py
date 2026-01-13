from urllib.parse import urlencode
from fastapi import FastAPI
from typing import Any, Callable, Optional, Protocol
from app.config import app_settings


class BuildURL(Protocol):
    def __call__(self, name: str, /, **path_params: Any) -> str: ...
    
_build_url: BuildURL | None = None


## Function to initialize the URL helper
def init_url_helper(app: FastAPI):
    global _build_url
    def build_url(name, **kwargs):
        clean = {k: v for k, v in kwargs.items() if v is not None}
        params = f"?{urlencode(clean, doseq=True)}" if clean else ""

        path = app.url_path_for(name) + params

        return f"{app_settings.BASE_URL}{path}"
    
    _build_url = build_url



## Function to get the URL helper
def get_url_helper() -> BuildURL:
    if _build_url is None:
        raise RuntimeError("URL helper not initialized. Call init_url_helper first.")
    return _build_url