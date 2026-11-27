from __future__ import annotations
from typing import List, Dict, Optional, Any
from flagsmith_lens.models import FeatureFlag, FeatureType, MultivariateOption, Environment, Project


SAMPLE_FLAGS: List[FeatureFlag] = [
    FeatureFlag(
        id=101,
        name="new_checkout_flow",
        type=FeatureType.STANDARD,
        description="Streamlined 1-click checkout with fraud scoring",
        enabled=True,
        value="v2_active",
        tags=["core", "checkout"],
        segment_overrides_count=2,
    ),
    FeatureFlag(
        id=102,
        name="ai_assistant_model",
        type=FeatureType.MULTIVARIATE,
        description="Dynamic model routing between Claude, GPT, and Gemini",
        enabled=True,
        value="claude-3-5-sonnet",
        multivariate_options=[
            MultivariateOption(id=1, value="claude-3-5-sonnet", percentage_allocation=50.0),
            MultivariateOption(id=2, value="gpt-4o", percentage_allocation=30.0),
            MultivariateOption(id=3, value="gemini-1.5-pro", percentage_allocation=20.0),
        ],
        tags=["ai", "agents"],
        segment_overrides_count=1,
    ),
    FeatureFlag(
        id=103,
        name="rate_limit_rpm",
        type=FeatureType.CONFIG,
        description="API rate limit requests per minute",
        enabled=True,
        value=1200,
        tags=["infra", "gateway"],
        segment_overrides_count=0,
    ),
    FeatureFlag(
        id=104,
        name="kill_switch_recommendations",
        type=FeatureType.STANDARD,
        description="Emergency circuit breaker to degrade recommendation service",
        enabled=False,
        value=None,
        tags=["infra", "circuit-breaker"],
        segment_overrides_count=0,
    ),
    FeatureFlag(
        id=105,
        name="dark_mode_theme",
        type=FeatureType.STANDARD,
        description="Modern dark mode UI toggle (100% rollout - candidate for cleanup)",
        enabled=True,
        value="midnight-blue",
        tags=["ui", "legacy"],
        segment_overrides_count=0,
    ),
    FeatureFlag(
        id=106,
        name="search_algorithm_version",
        type=FeatureType.CONFIG,
        description="Search ranking algorithm variant (bm25 vs hybrid_vector)",
        enabled=True,
        value="hybrid_vector_v1",
        tags=["search", "ml"],
        segment_overrides_count=1,
    ),
    FeatureFlag(
        id=107,
        name="experimental_edge_cache",
        type=FeatureType.STANDARD,
        description="Enables edge caching via Rust Edge Proxy",
        enabled=False,
        value=None,
        tags=["infra", "edge"],
        segment_overrides_count=0,
    ),
]

SAMPLE_ENVIRONMENTS: List[Environment] = [
    Environment(id=1, name="Development", key="ser.dev_environment_key_sample_123", server_side_key="ser.dev_srv_key_456"),
    Environment(id=2, name="Staging", key="ser.staging_environment_key_sample_789", server_side_key="ser.staging_srv_key_012"),
    Environment(id=3, name="Production", key="ser.prod_environment_key_sample_345", server_side_key="ser.prod_srv_key_678"),
]


class MockFlagsmithStore:
    def __init__(self) -> None:
        self.environments = {env.name: env for env in SAMPLE_ENVIRONMENTS}
        # Deep clone flags per environment
        self.flags_by_env: Dict[str, Dict[str, FeatureFlag]] = {
            "Development": {f.name: f.model_copy(deep=True) for f in SAMPLE_FLAGS},
            "Staging": {
                f.name: f.model_copy(
                    update={"enabled": f.enabled if f.name != "kill_switch_recommendations" else False},
                    deep=True,
                )
                for f in SAMPLE_FLAGS
            },
            "Production": {
                f.name: f.model_copy(
                    update={"enabled": f.enabled and f.name != "experimental_edge_cache"},
                    deep=True,
                )
                for f in SAMPLE_FLAGS
            },
        }

    def get_environments(self) -> List[Environment]:
        return list(self.environments.values())

    def get_flags(self, env_name: str) -> List[FeatureFlag]:
        env_flags = self.flags_by_env.get(env_name, {})
        return list(env_flags.values())

    def toggle_flag(self, env_name: str, flag_name: str) -> Optional[FeatureFlag]:
        env_flags = self.flags_by_env.get(env_name)
        if not env_flags or flag_name not in env_flags:
            return None
        flag = env_flags[flag_name]
        flag.enabled = not flag.enabled
        return flag

    def set_flag_value(self, env_name: str, flag_name: str, value: Any) -> Optional[FeatureFlag]:
        env_flags = self.flags_by_env.get(env_name)
        if not env_flags or flag_name not in env_flags:
            return None
        flag = env_flags[flag_name]
        flag.value = value
        return flag


# Global mock store instance
mock_store = MockFlagsmithStore()
