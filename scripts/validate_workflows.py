#!/usr/bin/env python3
"""Validate the workflow exports in workflows/ before committing.

Errors (exit 1):
  - invalid JSON, or missing name/nodes/connections
  - duplicate node names, or connections pointing at unknown nodes
  - a node credential with a non-null id (live credential IDs must never
    be committed; templates use id=null placeholders)
  - meta.instanceId present (identifies the exporting n8n instance)
  - a Slack channel ID stored as a resource-locator value
  - obvious secret values (Slack webhook URLs, sk- keys, bearer tokens)

Warnings (exit 0):
  - "Lorem ipsum" placeholder copy still present (e.g. email templates)
  - Google Sheets nodes with no document selected yet (expected in a
    template export — the user must pick their sheet after importing)

Usage:
    python3 scripts/validate_workflows.py [workflows-dir]
"""

import json
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    ("Slack webhook URL", re.compile(r"https://hooks\.slack\.com/\S+")),
    ("OpenAI-style API key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}")),
    ("HubSpot private-app token", re.compile(r"\bpat-[a-zA-Z0-9\-]{16,}")),
    ("Bearer token value", re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{16,}")),
]
CHANNEL_ID = re.compile(r"^C[A-Z0-9]{8,}$")


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)


def check_file(path: Path):
    errors, warnings = [], []
    name = path.name
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{name}: unreadable/invalid JSON ({exc})"], warnings

    for key in ("name", "nodes", "connections"):
        if key not in data:
            errors.append(f"{name}: missing top-level '{key}'")
    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        errors.append(f"{name}: 'nodes' must be a non-empty list")
        return errors, warnings

    node_names = [n.get("name") for n in data["nodes"]]
    if len(set(node_names)) != len(node_names):
        dupes = sorted({n for n in node_names if node_names.count(n) > 1})
        errors.append(f"{name}: duplicate node name(s): {dupes}")
    known = set(node_names)

    for source, conns in (data.get("connections") or {}).items():
        if source not in known:
            errors.append(f"{name}: connection source '{source}' is not a node")
        for outputs in (conns or {}).values():
            for out in outputs or []:
                for link in out or []:
                    if link.get("node") not in known:
                        errors.append(
                            f"{name}: connection target '{link.get('node')}' is not a node"
                        )

    if "instanceId" in (data.get("meta") or {}):
        errors.append(f"{name}: meta.instanceId present — remove it before committing")

    for node in data["nodes"]:
        node_name = node.get("name", "?")
        for cred_type, cred in (node.get("credentials") or {}).items():
            if isinstance(cred, dict) and cred.get("id") is not None:
                errors.append(
                    f"{name}: node '{node_name}' credential '{cred_type}' has a "
                    "non-null id — use a placeholder (id=null)"
                )
        if "googleSheets" in (node.get("type") or ""):
            doc = (node.get("parameters") or {}).get("documentId") or {}
            if not doc.get("value"):
                warnings.append(
                    f"{name}: node '{node_name}' has no Google Sheet selected "
                    "(expected in templates; select one after importing)"
                )

    for obj in walk(data):
        if obj.get("__rl") is True and isinstance(obj.get("value"), str):
            if CHANNEL_ID.match(obj["value"]):
                errors.append(f"{name}: Slack channel ID committed as a locator value")

    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            errors.append(f"{name}: possible secret found ({label})")

    if "lorem ipsum" in text.lower():
        warnings.append(
            f"{name}: contains 'Lorem ipsum' placeholder copy — "
            "replace email templates/subjects before activating"
        )

    return errors, warnings


def main(argv):
    root = Path(__file__).resolve().parent.parent
    directory = Path(argv[1]) if len(argv) > 1 else root / "workflows"
    files = sorted(directory.glob("*.json"))
    if not files:
        print(f"No workflow JSON files found in {directory}", file=sys.stderr)
        return 1

    all_errors, all_warnings = [], []
    for path in files:
        errors, warnings = check_file(path)
        all_errors += errors
        all_warnings += warnings
        status = "ERROR" if errors else "OK"
        print(f"{status}  {path.name} ({len(warnings)} warning(s))")

    for warning in all_warnings:
        print(f"warning: {warning}")
    for error in all_errors:
        print(f"error: {error}", file=sys.stderr)

    if all_errors:
        print(f"\n{len(all_errors)} error(s) in {len(files)} file(s).", file=sys.stderr)
        return 1
    print(f"\nAll {len(files)} workflow file(s) valid "
          f"({len(all_warnings)} warning(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
