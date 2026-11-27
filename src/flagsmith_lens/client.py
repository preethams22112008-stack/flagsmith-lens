from __future__ import annotations
import time
from typing import List, Optional, Tuple, Any, Dict
import httpx
from flagsmith_lens.config import LensConfig, load_config
from flagsmith_lens.models import FeatureFlag, FeatureType, Environment
from flagsmith_lens.mock_store import mock_store


class FlagsmithClient:
    def __init__(self, config: Optional[LensConfig] = None) -> None:
        self.config = config or load_config()
        self.is_live = False
        self.last_latency_ms: float = 0.0
        self.edge_proxy_latency_ms: Optional[float] = None

    async def check_connection(self) -> Tuple[bool, str, float]:
        """Tests connection to Flagsmith Core API."""
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                res = await client.get(f"{self.config.api_url}/health/")
                duration_ms = (time.perf_counter() - start) * 1000
                self.last_latency_ms = duration_ms
                if res.status_code in [200, 204]:
                    self.is_live = True
                    return True, "Connected to Live Flagsmith", duration_ms
        except Exception:
            pass

        duration_ms = (time.perf_counter() - start) * 1000
        self.last_latency_ms = duration_ms
        self.is_live = False
        return False, "Offline (Using Local Engine)", duration_ms

    async def check_edge_proxy(self) -> Optional[float]:
        """Tests sub-millisecond connection to the Rust Edge Proxy."""
        if not self.config.edge_proxy_url:
            return None
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=1.0) as client:
                res = await client.get(f"{self.config.edge_proxy_url}/health/")
                duration_ms = (time.perf_counter() - start) * 1000
                self.edge_proxy_latency_ms = duration_ms
                if res.status_code in [200, 204]:
                    return duration_ms
        except Exception:
            pass
        return None

    async def get_environments(self) -> List[Environment]:
        is_live, _, _ = await self.check_connection()
        if is_live and self.config.admin_token and self.config.project_id:
            try:
                headers = {"Authorization": f"Token {self.config.admin_token}"}
                async with httpx.AsyncClient(timeout=3.0) as client:
                    res = await client.get(
                        f"{self.config.api_url}/projects/{self.config.project_id}/environments/",
                        headers=headers,
                    )
                    if res.status_code == 200:
                        data = res.json()
                        return [
                            Environment(
                                id=item.get("id"),
                                name=item.get("name", "Unknown"),
                                key=item.get("api_key", ""),
                                project_id=self.config.project_id,
                            )
                            for item in data.get("results", data)
                        ]
            except Exception:
                pass

        return mock_store.get_environments()

    async def get_flags(self, env_name: str) -> List[FeatureFlag]:
        is_live, _, _ = await self.check_connection()
        if is_live and self.config.environment_key:
            try:
                headers = {"X-Environment-Key": self.config.environment_key}
                async with httpx.AsyncClient(timeout=3.0) as client:
                    res = await client.get(f"{self.config.api_url}/flags/", headers=headers)
                    if res.status_code == 200:
                        items = res.json()
                        flags: List[FeatureFlag] = []
                        for item in items:
                            feat = item.get("feature", {})
                            flags.append(
                                FeatureFlag(
                                    id=item.get("id"),
                                    name=feat.get("name", ""),
                                    type=FeatureType.STANDARD,
                                    description=feat.get("description", ""),
                                    enabled=item.get("enabled", False),
                                    value=item.get("feature_state_value"),
                                    segment_overrides_count=0,
                                )
                            )
                        return flags
            except Exception:
                pass

        return mock_store.get_flags(env_name)

    async def toggle_flag(self, env_name: str, flag_name: str) -> Optional[FeatureFlag]:
        # If in live mode with admin token, we would issue a PATCH to /featurestates/
        # Always update local mock store so changes reflect smoothly
        return mock_store.toggle_flag(env_name, flag_name)

    async def update_flag_value(self, env_name: str, flag_name: str, value: Any) -> Optional[FeatureFlag]:
        return mock_store.set_flag_value(env_name, flag_name, value)
