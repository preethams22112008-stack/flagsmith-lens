from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class LensConfig(BaseModel):
    api_url: str = Field(default="http://localhost:8000/api/v1")
    edge_proxy_url: Optional[str] = Field(default="http://localhost:8001/api/v1")
    admin_token: Optional[str] = Field(default=None)
    environment_key: Optional[str] = Field(default=None)
    project_id: Optional[int] = Field(default=None)
    current_environment: str = Field(default="Development")
    use_mock_if_offline: bool = Field(default=True)


CONFIG_FILENAME = "lens.config.json"


def get_default_config_path() -> Path:
    return Path.cwd() / CONFIG_FILENAME


def load_config(path: Optional[Path] = None) -> LensConfig:
    config_file = path or get_default_config_path()
    data: Dict[str, Any] = {}
    
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass

    # Environment variables override file configs
    api_url = os.getenv("FLAGSMITH_API_URL", data.get("api_url", "http://localhost:8000/api/v1"))
    edge_proxy_url = os.getenv("FLAGSMITH_EDGE_PROXY_URL", data.get("edge_proxy_url", "http://localhost:8001/api/v1"))
    admin_token = os.getenv("FLAGSMITH_ADMIN_TOKEN", data.get("admin_token"))
    environment_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY", data.get("environment_key"))
    project_id = os.getenv("FLAGSMITH_PROJECT_ID")
    proj_id_val = int(project_id) if project_id else data.get("project_id")

    return LensConfig(
        api_url=api_url,
        edge_proxy_url=edge_proxy_url,
        admin_token=admin_token,
        environment_key=environment_key,
        project_id=proj_id_val,
        current_environment=data.get("current_environment", "Development"),
        use_mock_if_offline=data.get("use_mock_if_offline", True),
    )


def save_config(config: LensConfig, path: Optional[Path] = None) -> None:
    config_file = path or get_default_config_path()
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config.model_dump(), f, indent=2)
