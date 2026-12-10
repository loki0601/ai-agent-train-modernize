#!/usr/bin/env python3
"""Validate Feature-Code-Test mapping and compute git-diff impacted tests."""

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MAPPING_PATH = ROOT_DIR / "harness" / "mapping.json"

ALLOWED_DOMAINS = {"NAV", "BLOG", "BREAD", "LOC", "PAGE", "SEARCH", "FORM", "API", "DATA"}
FEATURE_ID_RE = re.compile(r"^F-([A-Z]+)-(\d{3})$")
TEST_ID_RE = re.compile(r"^T-([A-Z]+)-(\d{3})-(FUNC|INT|REG|PERF)-(\d{3})$")


def collect_test_methods(module_path: Path) -> set[tuple[str, str]]:
    """Return {(ClassName, method_name)} pairs defined in a Python test file via AST."""
    tree = ast.parse(module_path.read_text(encoding="utf-8"), filename=str(module_path))
    methods: set[tuple[str, str]] = set()
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    methods.add((node.name, item.name))
    return methods


def validate_mapping(mapping: dict) -> list[str]:
    """Validate harness/mapping.json against CLAUDE.md conventions."""
    errors: list[str] = []
    features = mapping.get("features")
    if not isinstance(features, list) or not features:
        return ["mapping.json must contain a non-empty 'features' list."]

    seen_feature_ids: set[str] = set()
    seen_test_ids: set[str] = set()
    ast_cache: dict[Path, set[tuple[str, str]]] = {}

    for idx, feat in enumerate(features):
        fid = feat.get("id", "")
        fmatch = FEATURE_ID_RE.match(fid)
        if not fmatch:
            errors.append(f"features[{idx}]: invalid Feature ID format '{fid}'")
            f_domain, f_num = None, None
        else:
            f_domain, f_num = fmatch.group(1), fmatch.group(2)
            if f_domain not in ALLOWED_DOMAINS:
                errors.append(f"features[{idx}]: domain '{f_domain}' not in allowed glossary")
        if fid in seen_feature_ids:
            errors.append(f"Duplicate Feature ID: '{fid}'")
        seen_feature_ids.add(fid)

        sources = feat.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{fid}: 'sources' must be a non-empty list")
        else:
            for src in sources:
                src_path = ROOT_DIR / src
                if not src_path.exists():
                    errors.append(f"{fid}: source file not found on disk: '{src}'")

        tests = feat.get("tests")
        if not isinstance(tests, list) or not tests:
            errors.append(f"{fid}: 'tests' must be a non-empty list")
        else:
            for tidx, test_entry in enumerate(tests):
                tid = test_entry.get("id", "")
                target = test_entry.get("target", "")
                tmatch = TEST_ID_RE.match(tid)
                if not tmatch:
                    errors.append(f"{fid}.tests[{tidx}]: invalid Test ID format '{tid}'")
                else:
                    t_domain, t_num = tmatch.group(1), tmatch.group(2)
                    if t_domain not in ALLOWED_DOMAINS:
                        errors.append(f"{tid}: domain '{t_domain}' not in allowed glossary")
                    if f_domain and f_num and (t_domain != f_domain or t_num != f_num):
                        errors.append(
                            f"{tid}: domain/number ({t_domain}-{t_num}) does not match parent Feature ID '{fid}'"
                        )
                if tid in seen_test_ids:
                    errors.append(f"Duplicate Test ID: '{tid}'")
                seen_test_ids.add(tid)

                parts = target.split(".")
                if len(parts) < 3:
                    errors.append(f"{tid}: invalid test target '{target}' (expected module.Class.method)")
                    continue
                module_rel = Path(*parts[:-2]).with_suffix(".py")
                cls_name, method_name = parts[-2], parts[-1]
                module_path = ROOT_DIR / module_rel
                if not module_path.exists():
                    errors.append(f"{tid}: test module not found on disk: '{module_rel}'")
                    continue
                if module_path not in ast_cache:
                    ast_cache[module_path] = collect_test_methods(module_path)
                if (cls_name, method_name) not in ast_cache[module_path]:
                    errors.append(
                        f"{tid}: test method '{cls_name}.{method_name}' not found in '{module_rel}'"
                    )

    return errors


def compute_diff_targets(mapping: dict, git_ref: str) -> tuple[bool, list[str], list[str], list[str]]:
    """Inspect git diff --name-only <git_ref> and return impacted Feature IDs and test targets."""
    proc = subprocess.run(
        ["git", "diff", "--name-only", git_ref],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    changed_files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if not changed_files:
        return False, [], [], []

    source_to_features: dict[str, list[dict]] = {}
    for feat in mapping["features"]:
        for src in feat["sources"]:
            source_to_features.setdefault(src, []).append(feat)

    impacted_fids: list[str] = []
    impacted_targets: list[str] = []
    full_regression = False

    for path in changed_files:
        # Documentation-only changes do not trigger code regression
        if path.startswith("notes/") or path.startswith(".claude/") or path == "CLAUDE.md":
            continue
        if path in source_to_features:
            for feat in source_to_features[path]:
                if feat["id"] not in impacted_fids:
                    impacted_fids.append(feat["id"])
                for test_entry in feat["tests"]:
                    if test_entry["target"] not in impacted_targets:
                        impacted_targets.append(test_entry["target"])
        else:
            # Shared/unmapped code, settings, requirements, or tests changed
            full_regression = True

    return full_regression, changed_files, impacted_fids, impacted_targets


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate harness/mapping.json and resolve diff-based tests.")
    parser.add_argument(
        "--diff",
        metavar="GIT_REF",
        help="Inspect 'git diff --name-only <GIT_REF>' and print impacted Feature IDs and test targets.",
    )
    args = parser.parse_args()

    if not MAPPING_PATH.exists():
        print(f"ERROR: mapping file not found: {MAPPING_PATH}", file=sys.stderr)
        return 1

    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    errors = validate_mapping(mapping)
    if errors:
        print("MAPPING VALIDATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    feature_count = len(mapping["features"])
    test_count = sum(len(f["tests"]) for f in mapping["features"])
    print(f"OK: {feature_count} features, {test_count} tests validated (0 errors).")

    if args.diff:
        full_reg, changed, fids, targets = compute_diff_targets(mapping, args.diff)
        print(f"Changed files vs {args.diff}: {len(changed)}")
        if full_reg:
            print("MODE: FULL_REGRESSION")
            print("TARGETS: tests")
        elif targets:
            print("MODE: SELECTIVE")
            print("IMPACTED_FEATURES:", " ".join(fids))
            print("TARGETS:", " ".join(targets))
        else:
            print("MODE: NONE (no mapped code changes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
