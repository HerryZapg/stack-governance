#!/usr/bin/env python3
"""
Plan Context7 spend across turns (3 resolve + 3 query per user message).

Reduces wasted C7 calls and gives the agent a deterministic turn budget before S1.

Usage:
  python scripts/lib/stack_c7_planner.py plan --repo . --from-requirements
  python scripts/lib/stack_c7_planner.py plan --packages next,stripe,@medusajs/medusa
  python scripts/lib/stack_c7_planner.py briefing --repo .
  python scripts/lib/stack_c7_planner.py registry-cmd --repo .
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MAX_C7_PACKAGES_PER_TURN = 3  # each uses 1 resolve + 1 query = 6 MCP calls

# Substring match on normalized package name (order: tier1 first)
TIER1_HINTS = (
    "stripe",
    "openai",
    "anthropic",
    "claude",
    "auth",
    "next-auth",
    "@auth/",
    "passport",
    "clerk",
    "supabase",
    "firebase-auth",
    "medusa",
    "shopify",
    "paypal",
    "braintree",
    "twilio",
    "sendgrid",
    "resend",
    "/ai",
    "ai-sdk",
    "@ai-sdk",
    "langchain",
    "llamaindex",
    "vercel-ai",
)

TIER2_HINTS = (
    "next",
    "nuxt",
    "fastapi",
    "django",
    "flask",
    "express",
    "nestjs",
    "prisma",
    "drizzle",
    "typeorm",
    "sqlalchemy",
    "postgres",
    "mysql",
    "redis",
    "ioredis",
    "kafka",
    "bullmq",
    "spring-boot",
    "spring",
)

TIER3_HINTS = (
    "react",
    "react-dom",
    "typescript",
    "tailwind",
    "zustand",
    "lodash",
    "eslint",
    "prettier",
    "vitest",
    "jest",
    "cypress",
    "playwright",
    "turbo",
    "recharts",
    "lucide",
)


def normalize_pkg(name: str) -> str:
    return name.strip().lower()


TIER1_EXACT = frozenset({"ai", "openai", "stripe"})


def classify_tier(package: str) -> int:
    n = normalize_pkg(package)
    if n in TIER1_EXACT:
        return 1
    for hint in TIER1_HINTS:
        if hint in n:
            return 1
    for hint in TIER2_HINTS:
        if hint in n:
            return 2
    for hint in TIER3_HINTS:
        if hint in n:
            return 3
    # Scoped commerce / AI packages default tier 2
    if n.startswith("@") and any(x in n for x in ("medusa", "stripe", "ai", "auth")):
        return 1 if any(x in n for x in ("stripe", "auth", "ai")) else 2
    return 2  # unknown → C7 if budget (tier 2), not tier 1 by default


def load_packages_from_requirements(repo: Path) -> dict[str, str]:
    path = repo / "docs" / "stack-requirements.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for tech in data.get("required_technologies") or []:
        pkg = tech.get("package") or tech.get("name") or tech.get("id")
        ver = tech.get("recommended") or tech.get("version") or ""
        if pkg:
            out[str(pkg)] = str(ver) if ver else ""
    return out


def load_packages_from_pins(repo: Path, pins_path: Path | None) -> dict[str, str]:
    if pins_path is None:
        path = repo / "docs" / "approved-pins.json"
    else:
        path = pins_path if pins_path.is_absolute() else repo / pins_path
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    pins = data.get("pins") if isinstance(data.get("pins"), dict) else data
    return {str(k): str(v) for k, v in pins.items() if not str(k).startswith("_")}


def parse_package_list(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if "@" in part and not part.startswith("@"):
            pkg, ver = part.rsplit("@", 1)
            out[pkg.strip()] = ver.strip()
        else:
            out[part] = ""
    return out


def build_turn_plan(packages: dict[str, str]) -> dict:
    tier1: list[str] = []
    tier2: list[str] = []
    tier3: list[str] = []
    for pkg in sorted(packages.keys()):
        t = classify_tier(pkg)
        if t == 1:
            tier1.append(pkg)
        elif t == 2:
            tier2.append(pkg)
        else:
            tier3.append(pkg)

    c7_queue = tier1 + tier2
    turns: list[dict] = []
    turn_num = 0
    idx = 0
    while idx < len(c7_queue):
        turn_num += 1
        chunk = c7_queue[idx : idx + MAX_C7_PACKAGES_PER_TURN]
        idx += len(chunk)
        turn: dict = {
            "turn": turn_num,
            "user_phrase": "continuar stack" if turn_num > 1 else "(initial audit message)",
            "c7_packages": [
                {
                    "package": pkg,
                    "version": packages.get(pkg, ""),
                    "tier": classify_tier(pkg),
                    "calls": ["resolve-library-id", "query-docs"],
                }
                for pkg in chunk
            ],
            "registry_packages": [],
        }
        if turn_num == 1 and tier3:
            turn["registry_packages"] = [
                {"package": p, "version": packages.get(p, ""), "tier": 3}
                for p in tier3
            ]
        turns.append(turn)

    if not turns and tier3:
        turns.append(
            {
                "turn": 1,
                "user_phrase": "(initial audit message)",
                "c7_packages": [],
                "registry_packages": [
                    {"package": p, "version": packages.get(p, ""), "tier": 3}
                    for p in tier3
                ],
            }
        )

    return {
        "schema_version": 1,
        "package_count": len(packages),
        "tier1_count": len(tier1),
        "tier2_count": len(tier2),
        "tier3_count": len(tier3),
        "estimated_user_turns": max(1, len(turns)),
        "c7_calls_per_turn": 6,
        "turns": turns,
        "tier1": tier1,
        "tier2": tier2,
        "tier3": tier3,
    }


def registry_batch_cmd(packages: dict[str, str], *, shell: str = "bash") -> str:
    tier3 = [p for p in packages if classify_tier(p) == 3]
    if not tier3:
        tier3 = list(packages.keys())
    parts: list[str] = []
    for pkg in sorted(tier3):
        ver = packages.get(pkg, "")
        spec = f"{pkg}@{ver}" if ver else pkg
        if shell == "powershell":
            parts.append(
                f'npm view "{spec}" version 2>$null; if (-not $?) {{ npm view "{pkg}" version }}'
            )
        else:
            parts.append(f'npm view "{spec}" version 2>/dev/null || npm view "{pkg}" version')
    sep = "; " if shell == "powershell" else " && "
    return sep.join(parts)


def format_briefing(plan: dict, registry_cmd: str) -> str:
    lines = [
        "## C7 turn plan (stack_c7_planner)",
        f"- Packages: **{plan['package_count']}** (tier1={plan['tier1_count']}, "
        f"tier2={plan['tier2_count']}, tier3={plan['tier3_count']})",
        f"- Estimated user messages for C7: **{plan['estimated_user_turns']}** "
        f"(+ `stack approved` when tier1/2 empty in state)",
        "",
    ]
    for turn in plan["turns"]:
        lines.append(f"### Turn {turn['turn']} - {turn['user_phrase']}")
        if turn["c7_packages"]:
            lines.append("**Context7 (max 3 resolve + 3 query):**")
            for item in turn["c7_packages"]:
                ver = f" @ {item['version']}" if item.get("version") else ""
                lines.append(
                    f"- `{item['package']}`{ver} (tier {item['tier']}) -> "
                    + ", ".join(item["calls"])
                )
        if turn.get("registry_packages"):
            lines.append("**Registry only (Shell, same turn):**")
            for item in turn["registry_packages"]:
                ver = f" @ {item['version']}" if item.get("version") else ""
                lines.append(f"- `{item['package']}`{ver}")
        lines.append("")

    if registry_cmd:
        lines.extend(
            [
                "### Registry batch (P-EXEC - paste once in turn 1)",
                "```bash",
                registry_cmd if len(registry_cmd) < 500 else registry_cmd[:500] + " ...",
                "```",
                "",
                "Persist progress: `stack_c7_state.py record --turn N --verified pkg:resolved:/org/lib`",
            ]
        )
    return "\n".join(lines)


def write_plan(repo: Path, plan: dict, dry_run: bool) -> Path:
    path = repo / "docs" / "stack-c7-plan.json"
    if dry_run:
        print(f"[dry-run] would write {path}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] wrote {path}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    base = argparse.ArgumentParser(add_help=False)
    base.add_argument("--repo", default=".", help="Repository root")
    base.add_argument("--dry-run", action="store_true")

    p_plan = sub.add_parser("plan", parents=[base], help="Build and write stack-c7-plan.json")
    p_plan.add_argument("--from-requirements", action="store_true")
    p_plan.add_argument("--pins", default="", help="Path to approved-pins or pin JSON")
    p_plan.add_argument("--packages", default="", help="Comma-separated pkg or pkg@ver")

    p_brief = sub.add_parser("briefing", parents=[base], help="Print markdown briefing from plan file")
    p_reg = sub.add_parser("registry-cmd", parents=[base], help="Print npm view batch for tier-3")
    p_reg.add_argument("--shell", choices=("bash", "powershell"), default="bash")

    args = parser.parse_args()
    repo = Path(args.repo).resolve()

    packages: dict[str, str] = {}
    if args.cmd == "plan":
        if args.packages:
            packages = parse_package_list(args.packages)
        elif args.from_requirements:
            packages = load_packages_from_requirements(repo)
        elif args.pins:
            packages = load_packages_from_pins(repo, Path(args.pins))
        else:
            packages = load_packages_from_requirements(repo) or load_packages_from_pins(repo, None)
        if not packages:
            print(
                "[c7-plan] no packages found — use --packages, --pins, or docs/stack-requirements.json",
                file=__import__("sys").stderr,
            )
            return 2
        plan = build_turn_plan(packages)
        write_plan(repo, plan, args.dry_run)
        print(format_briefing(plan, registry_batch_cmd(packages)))
        return 0

    plan_path = repo / "docs" / "stack-c7-plan.json"
    if plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        pkgs = {t["package"]: t.get("version", "") for turn in plan.get("turns", []) for t in turn.get("c7_packages", [])}
        pkgs.update(
            {t["package"]: t.get("version", "") for turn in plan.get("turns", []) for t in turn.get("registry_packages", [])}
        )
    else:
        pkgs = load_packages_from_requirements(repo) or load_packages_from_pins(repo, None)
        plan = build_turn_plan(pkgs) if pkgs else {}

    if args.cmd == "briefing":
        if not plan:
            print("[c7-plan] no plan; run: stack_c7_planner.py plan --from-requirements")
            return 2
        print(format_briefing(plan, registry_batch_cmd(pkgs)))
        return 0

    if args.cmd == "registry-cmd":
        if not pkgs:
            print("[c7-plan] no packages for registry batch")
            return 2
        print(registry_batch_cmd(pkgs, shell=args.shell))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
