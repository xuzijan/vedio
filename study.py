"""Local configuration checks and deterministic, offline video job planning."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = ("DASHSCOPE_API_KEY", "API_HOST", "DASHSCOPE_BASE_URL",
          "OPENAI_COMPATIBLE_BASE_URL", "VIDEO_MODEL")
PHASES = ("smoke", "single", "paired")


def read_settings(path: Path) -> dict[str, str]:
    """Read the exporter-compatible, unquoted KEY=value format without shell evaluation."""
    settings = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            name, sep, value = line.partition("=")
            if not sep or name not in FIELDS or name in settings:
                raise ValueError("Invalid configuration field")
            settings[name] = value.strip()
    return {name: os.getenv(name, settings.get(name, "")) for name in FIELDS}


def check(settings: dict[str, str]) -> bool:
    # Deliberately do not display the key, even partially, or the tenant host.
    key = settings["DASHSCOPE_API_KEY"]
    host = settings["API_HOST"].lower()
    status = {
        "DASHSCOPE_API_KEY": bool(re.fullmatch(r"sk-[a-zA-Z0-9._=-]+", key)),
        "API_HOST": bool(re.fullmatch(r"[a-z0-9.-]+\.aliyuncs\.com", host)),
    }
    for name, suffix in [("DASHSCOPE_BASE_URL", "/api/v1"),
                         ("OPENAI_COMPATIBLE_BASE_URL", "/compatible-mode/v1")]:
        url = urlsplit(settings[name])
        status[name] = (url.scheme == "https" and bool(host) and url.netloc.lower() == host
                        and not url.query and not url.fragment and url.path.rstrip("/") == suffix)
    for field, ok in status.items():
        print(field, "OK" if ok else "missing or invalid")
    print("VIDEO_MODEL", "set" if settings["VIDEO_MODEL"] else "pending")
    print("Offline configuration check only. No authentication or billable calls.")
    return all(status.values())


def jobs(plan: dict, phase: str) -> list[dict]:
    """Cumulative jobs, with stable identifiers across phases. No provider calls."""
    groups, repeats = plan["groups"], plan["repeats"]
    if not isinstance(groups, dict) or not groups or type(repeats) is not int or repeats < 1:
        raise ValueError("Invalid plan")
    if phase not in PHASES:
        raise ValueError("Unknown phase")
    seen = set()
    result = []
    for group, items in groups.items():
        if not isinstance(items, list) or not items:
            raise ValueError("Every group needs cases")
        for i, case in enumerate(items):
            if not all(isinstance(v, str) and re.fullmatch("[a-z0-9-]+", v) for v in (group, case)):
                raise ValueError("Invalid case or group ID")
            if case in seen:
                raise ValueError("Duplicate case")
            seen.add(case)
            if phase == "smoke" and i:
                continue
            for action in (("primary", "alternate") if phase == "paired" else ("primary",)):
                for repeat in range(1, 1 + (1 if phase == "smoke" else repeats)):
                    result.append({"id": f"{case}-{action}-{repeat}", "group": group,
                                   "case": case, "action": action, "repeat": repeat})
    return result


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check local configuration offline")
    planner = commands.add_parser("plan", help="preview jobs without reading credentials")
    planner.add_argument("--phase", choices=PHASES, default="smoke")
    planner.add_argument("--json", action="store_true", help="print the job list")
    args = cli.parse_args()
    try:
        if args.command == "check":
            return 0 if check(read_settings(ROOT / ".env")) else 1
        path = ROOT / "config/plan.local.json"
        if not path.exists():
            path = ROOT / "config/plan.example.json"
        planned = jobs(json.loads(path.read_text(encoding="utf-8-sig")), args.phase)
        if args.json:
            print(json.dumps(planned, indent=2))
        else:
            print(f"Offline plan ({path.name}): {args.phase}, {len(planned)} total jobs")
        return 0
    except (OSError, ValueError, TypeError, KeyError):
        print("Invalid local configuration. Review the example files. No requests sent.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())