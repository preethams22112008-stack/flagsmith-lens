from flagsmith_lens.models import FeatureFlag, FeatureType, MultivariateOption
from flagsmith_lens.codegen.generator import (
    generate_typescript_definitions,
    generate_python_definitions,
)


def test_typescript_codegen():
    flags = [
        FeatureFlag(name="checkout_v2", type=FeatureType.STANDARD, enabled=True, value="on"),
        FeatureFlag(name="rate_limit", type=FeatureType.CONFIG, enabled=True, value=500),
    ]
    ts_code = generate_typescript_definitions(flags)
    assert 'export type FeatureFlagKey =' in ts_code
    assert '"checkout_v2"' in ts_code
    assert '"rate_limit"' in ts_code
    assert '"rate_limit": number;' in ts_code
    assert 'export function isFeatureEnabled(key: FeatureFlagKey): boolean;' in ts_code


def test_python_codegen():
    flags = [
        FeatureFlag(name="new_ai_agent", type=FeatureType.STANDARD, enabled=True, value="active"),
        FeatureFlag(name="search_score", type=FeatureType.CONFIG, enabled=True, value=42),
    ]
    py_code = generate_python_definitions(flags)
    assert 'class FeatureFlag(StrEnum):' in py_code
    assert 'NEW_AI_AGENT = "new_ai_agent"' in py_code
    assert 'SEARCH_SCORE = "search_score"' in py_code
    assert 'class FeatureFlagValues(TypedDict, total=False):' in py_code
