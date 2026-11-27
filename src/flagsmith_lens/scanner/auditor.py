from __future__ import annotations
import re
from pathlib import Path
from typing import List, Dict, Set, Tuple
from flagsmith_lens.models import AuditIssue, IssueSeverity, FeatureFlag
from flagsmith_lens.mock_store import mock_store

# Match common Flagsmith SDK calling conventions in JS/TS/Python
PATTERN_FLAG_CALLS = [
    # flagsmith.isFeatureEnabled('flag_name') or flagsmith.hasFeature('flag_name')
    re.compile(r'(?:flagsmith|flags|client)\.(?:isFeatureEnabled|hasFeature|has_feature|getFeatureValue|getValue)\s*\(\s*[\'"]([a-zA-Z0-9_\-\.]+)[\'"]'),
    # useFlags(['flag_1', 'flag_2'])
    re.compile(r'useFlags\s*\(\s*\[([^\]]+)\]'),
    # isFeatureEnabled('flag_name') standalone helper
    re.compile(r'(?:isFeatureEnabled|getFeatureValue)\s*\(\s*[\'"]([a-zA-Z0-9_\-\.]+)[\'"]'),
]


def extract_flags_from_file(file_path: Path) -> List[Tuple[str, int, str]]:
    """
    Extracts (flag_key, line_number, raw_line) from a source code file.
    """
    results: List[Tuple[str, int, str]] = []
    seen: Set[Tuple[str, int]] = set()
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for idx, line in enumerate(f, 1):
                # Check for direct calls
                for pattern in PATTERN_FLAG_CALLS:
                    matches = pattern.findall(line)
                    for match in matches:
                        if "," in match:
                            # multiple flags in useFlags(['a', 'b'])
                            sub_flags = re.findall(r'[\'"]([a-zA-Z0-9_\-\.]+)[\'"]', match)
                            for sf in sub_flags:
                                if (sf, idx) not in seen:
                                    seen.add((sf, idx))
                                    results.append((sf, idx, line.strip()))
                        else:
                            if (match, idx) not in seen:
                                seen.add((match, idx))
                                results.append((match, idx, line.strip()))
    except Exception:
        pass
    return results


class CodebaseAuditor:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir

    def scan(self, flagsmith_flags: List[FeatureFlag]) -> List[AuditIssue]:
        valid_keys: Set[str] = {f.name for f in flagsmith_flags}
        issues: List[AuditIssue] = []

        # Find candidate files
        extensions = {".ts", ".tsx", ".js", ".jsx", ".py"}
        ignore_dirs = {"node_modules", ".git", ".venv", "dist", "build", "__pycache__"}

        found_in_code: Dict[str, List[Tuple[Path, int]]] = {}

        for path in self.root_dir.rglob("*"):
            if path.is_file() and path.suffix in extensions:
                if any(ignored in path.parts for ignored in ignore_dirs):
                    continue

                occurrences = extract_flags_from_file(path)
                for flag_key, line_no, raw_line in occurrences:
                    if flag_key not in found_in_code:
                        found_in_code[flag_key] = []
                    found_in_code[flag_key].append((path, line_no))

                    # 1. Detect Ghost Flag (Used in code, but not present in Flagsmith)
                    if flag_key not in valid_keys:
                        rel_path = path.relative_to(self.root_dir) if path.is_relative_to(self.root_dir) else path
                        issues.append(
                            AuditIssue(
                                severity=IssueSeverity.ERROR,
                                flag_key=flag_key,
                                file_path=str(rel_path),
                                line_number=line_no,
                                message=f"Ghost Flag detected: '{flag_key}' does not exist in Flagsmith environment.",
                                suggestion=f"Create '{flag_key}' in Flagsmith or remove it from code to avoid runtime fallback bugs.",
                            )
                        )

        # 2. Detect Dead Flags (Flag is enabled 100% everywhere in Flagsmith, but still cluttering code)
        # Check all environments in mock_store
        for flag in flagsmith_flags:
            if flag.name in found_in_code:
                # Check if it is enabled in all environments and has no multivariate testing
                all_envs = mock_store.get_environments()
                all_enabled = True
                for env in all_envs:
                    env_flags = {f.name: f for f in mock_store.get_flags(env.name)}
                    ef = env_flags.get(flag.name)
                    if not ef or not ef.enabled:
                        all_enabled = False
                        break

                if all_enabled and flag.type.value == "STANDARD" and "legacy" in flag.tags:
                    for path, line_no in found_in_code[flag.name]:
                        rel_path = path.relative_to(self.root_dir) if path.is_relative_to(self.root_dir) else path
                        issues.append(
                            AuditIssue(
                                severity=IssueSeverity.WARNING,
                                flag_key=flag.name,
                                file_path=str(rel_path),
                                line_number=line_no,
                                message=f"Dead Flag technical debt: '{flag.name}' is enabled 100% across all environments.",
                                suggestion=f"Safely prune '{flag.name}' from code and retire the flag in Flagsmith.",
                            )
                        )

        return issues
