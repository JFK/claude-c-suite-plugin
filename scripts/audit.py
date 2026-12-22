#!/usr/bin/env python3
"""Conformance audit for Claude C-Suite Plugin command files.

Verifies that every command file under commands/ adheres to the
conventions defined in v1.4 (Consistency Pass) and documented in
AUDIT.md and CONTRIBUTING.md.

Usage:
    python3 scripts/audit.py            # report only
    python3 scripts/audit.py --matrix   # also print the conformance matrix

Exit code 0 if all checks pass, 1 otherwise.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMD_DIR = os.path.join(ROOT, "commands")
SKILLS_DIR = os.path.join(ROOT, "skills")

COMMAND_NAMES = (
    "qa-lead", "dx-lead", "config", "audit", "caio", "ask", "cdo", "ceo",
    "cfo", "cio", "clo", "cmo", "coo", "cso", "cto", "pm",
)

# A bare `/cto` does not name a plugin command; the invocable form is
# `/claude-c-suite:cto`. Paths such as `commands/ceo.md` are not matched.
BARE_REF = re.compile(
    r"(?<![A-Za-z0-9:/_.-])/(" + "|".join(COMMAND_NAMES) + r")(?![A-Za-z0-9_/:-])"
)


def _frontmatter(content: str) -> str:
    """Return the YAML frontmatter block, or an empty string."""
    if not content.startswith("---\n"):
        return ""
    end = content.find("\n---\n", 4)
    return content[4:end] if end != -1 else ""


# Each check is (key, label, predicate). The predicate receives the file
# content as a string and returns True if the check passes.
COMMAND_CHECKS = [
    ("frontmatter",
     "Frontmatter (description + argument-hint)",
     lambda c: c.startswith("---\n")
               and "description:" in _frontmatter(c)
               and "argument-hint:" in _frontmatter(c)),
    ("read_only_tools",
     "Frontmatter blocks edit tools (disallowed-tools)",
     lambda c: "disallowed-tools: Edit, Write, NotebookEdit" in _frontmatter(c)),
    ("namespaced_refs",
     "Sibling commands referenced as /claude-c-suite:<name>",
     lambda c: not BARE_REF.search(c)),
    ("trust_boundary",
     "## Trust boundary section",
     lambda c: "## Trust boundary" in c),
    ("language_section",
     "## Language section",
     lambda c: "## Language" in c),
    ("mode_detection",
     "## Mode detection section",
     lambda c: "## Mode detection" in c),
    ("question_mode",
     "## Question Mode section",
     lambda c: "## Question Mode" in c),
    ("review_mode",
     "## Review Mode section",
     lambda c: "## Review Mode" in c),
    ("scope_args",
     "Argument convention is scope-keyword (no owner/repo)",
     lambda c: "owner/repo" not in c),
    ("cross_reference",
     "Cross-references peer roles",
     lambda c: "cross-reference" in c.lower()),
    ("phd_panel_ref",
     "References PhD Panel plugin",
     lambda c: "claude-phd-panel" in c),
    ("ai_disclaimer",
     "AI-generated advice disclaimer footer",
     lambda c: "AI-generated advice" in c),
    ("analysis_only",
     "Analysis-only guarantee (Do NOT execute / move)",
     lambda c: "Do NOT execute" in c or "Do NOT move" in c),
]

# Role commands are full executive perspectives subject to all conventions.
ROLE_COMMANDS = {
    "ceo.md", "cto.md", "pm.md", "cdo.md", "cso.md",
    "clo.md", "coo.md", "cmo.md", "caio.md", "cfo.md",
    "cio.md", "qa-lead.md", "dx-lead.md",
}

# Utility commands are maintainer / configuration tools (e.g., the audit
# gate itself, or the user config helper). They share the safety
# conventions (Trust boundary, AI disclaimer) but are exempt from
# role-specific conventions (Question/Review modes, Top 3 cross-references,
# PhD Panel cross-references, scope-keyword args, Language section).
UTILITY_COMMANDS = {
    "audit.md",
    "config.md",
}

# Router commands are user-facing dispatchers that delegate to role
# commands rather than performing analysis themselves (e.g., /ask).
# They must satisfy nearly all role conventions — they are user-facing
# and produce analysis output via the role they adopt — but they have
# no Review Mode by design (reviews live on the individual role
# commands and on /ceo).
ROUTER_COMMANDS = {
    "ask.md",
}

EXPECTED_COMMANDS = ROLE_COMMANDS | UTILITY_COMMANDS | ROUTER_COMMANDS
EXPECTED_SKILLS = {name.replace(".md", "") for name in EXPECTED_COMMANDS}

# Subset of COMMAND_CHECKS that applies to utility commands.
UTILITY_CHECK_KEYS = {"frontmatter", "trust_boundary", "ai_disclaimer",
                      "namespaced_refs"}

# Subset of COMMAND_CHECKS that applies to router commands.
# Same as role commands minus review_mode.
ROUTER_CHECK_KEYS = {
    "frontmatter", "read_only_tools", "namespaced_refs",
    "trust_boundary", "language_section", "mode_detection",
    "question_mode", "scope_args", "cross_reference", "phd_panel_ref",
    "ai_disclaimer", "analysis_only",
}


def audit_commands() -> tuple[dict[str, dict[str, bool | None]], list[str]]:
    """Run all checks against every command file. Returns (results, errors)."""
    results: dict[str, dict[str, bool | None]] = {}
    errors: list[str] = []

    found = {f for f in os.listdir(CMD_DIR) if f.endswith(".md")}
    missing = EXPECTED_COMMANDS - found
    extra = found - EXPECTED_COMMANDS
    if missing:
        errors.append(f"Missing expected command files: {sorted(missing)}")
    if extra:
        errors.append(f"Unexpected command files: {sorted(extra)}")

    for fname in sorted(found):
        with open(os.path.join(CMD_DIR, fname), encoding="utf-8") as f:
            content = f.read()
        if fname in UTILITY_COMMANDS:
            applicable: set[str] = set(UTILITY_CHECK_KEYS)
        elif fname in ROUTER_COMMANDS:
            applicable = set(ROUTER_CHECK_KEYS)
        else:
            applicable = {key for key, _, _ in COMMAND_CHECKS}
        per_file: dict[str, bool | None] = {}
        for key, _, predicate in COMMAND_CHECKS:
            per_file[key] = predicate(content) if key in applicable else None
        results[fname] = per_file

    return results, errors


def audit_metadata() -> tuple[list[str], int]:
    """Run repository-level metadata checks. Returns (errors, check_count)."""
    errors: list[str] = []
    check_count = 0
    plugin_path = os.path.join(ROOT, ".claude-plugin", "plugin.json")
    market_path = os.path.join(ROOT, ".claude-plugin", "marketplace.json")
    codex_plugin_path = os.path.join(ROOT, ".codex-plugin", "plugin.json")

    def check(condition: bool, message: str) -> None:
        nonlocal check_count
        check_count += 1
        if not condition:
            errors.append(message)

    with open(plugin_path, encoding="utf-8") as f:
        plugin = json.load(f)
    with open(market_path, encoding="utf-8") as f:
        market = json.load(f)

    plugin_version = plugin.get("version")
    market_version = market.get("plugins", [{}])[0].get("version")
    check(
        plugin_version == market_version,
        f"plugin.json version ({plugin_version}) != "
        f"marketplace.json version ({market_version})",
    )

    # /config init writes a version stamp; it must follow the plugin version.
    with open(os.path.join(CMD_DIR, "config.md"), encoding="utf-8") as f:
        check(
            f'"version": "{plugin_version}"' in f.read(),
            f"commands/config.md template version stamp != "
            f"plugin.json version ({plugin_version})",
        )

    for required in ("SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
                     "README.md", "README.ja.md", "AUDIT.md"):
        check(
            os.path.exists(os.path.join(ROOT, required)),
            f"Missing required document: {required}",
        )

    check(
        os.path.exists(codex_plugin_path),
        "Missing Codex plugin manifest: .codex-plugin/plugin.json",
    )
    if os.path.exists(codex_plugin_path):
        with open(codex_plugin_path, encoding="utf-8") as f:
            codex_plugin = json.load(f)
        check(
            codex_plugin.get("name") == plugin.get("name"),
            ".codex-plugin/plugin.json name must match .claude-plugin/plugin.json",
        )
        check(
            codex_plugin.get("version") == plugin_version,
            ".codex-plugin/plugin.json version must match .claude-plugin/plugin.json",
        )
        check(
            codex_plugin.get("skills") == "./skills/",
            ".codex-plugin/plugin.json must point skills to ./skills/",
        )
        interface = codex_plugin.get("interface", {})
        for field in ("displayName", "shortDescription", "longDescription",
                      "developerName", "category"):
            check(
                bool(interface.get(field)),
                f".codex-plugin/plugin.json interface.{field} is required",
            )

    shared_adapter = os.path.join(ROOT, ".codex-plugin", "codex-adapter.md")
    check(
        os.path.exists(shared_adapter),
        "Missing shared Codex adapter: .codex-plugin/codex-adapter.md",
    )

    found_skills: set[str] = set()
    if os.path.isdir(SKILLS_DIR):
        found_skills = {
            name for name in os.listdir(SKILLS_DIR)
            if os.path.isdir(os.path.join(SKILLS_DIR, name))
        }
    check(
        not (EXPECTED_SKILLS - found_skills),
        f"Missing Codex skill adapters: {sorted(EXPECTED_SKILLS - found_skills)}",
    )
    check(
        not (found_skills - EXPECTED_SKILLS),
        f"Unexpected Codex skill adapters: {sorted(found_skills - EXPECTED_SKILLS)}",
    )

    for skill in sorted(EXPECTED_SKILLS & found_skills):
        skill_path = os.path.join(SKILLS_DIR, skill, "SKILL.md")
        check(os.path.exists(skill_path), f"Missing Codex skill file: skills/{skill}/SKILL.md")
        if not os.path.exists(skill_path):
            continue
        with open(skill_path, encoding="utf-8") as f:
            content = f.read()
        check(
            f"name: claude-c-suite-{skill}" in content,
            f"skills/{skill}/SKILL.md has wrong skill name",
        )
        check(
            "../../.codex-plugin/codex-adapter.md" in content,
            f"skills/{skill}/SKILL.md must reference the shared Codex adapter",
        )
        check(
            f"../../commands/{skill}.md" in content,
            f"skills/{skill}/SKILL.md must reference commands/{skill}.md",
        )

    return errors, check_count


def render_matrix(results: dict[str, dict[str, bool | None]]) -> str:
    headers = ["Command"] + [label for _, label, _ in COMMAND_CHECKS]
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("|" + "|".join([" :--- "] + [" :-: " for _ in COMMAND_CHECKS]) + "|")
    for fname in sorted(results):
        cells = ["`/" + fname.replace(".md", "") + "`"]
        for key, _, _ in COMMAND_CHECKS:
            value = results[fname][key]
            if value is None:
                cells.append("N/A")
            elif value:
                cells.append("PASS")
            else:
                cells.append("FAIL")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> int:
    show_matrix = "--matrix" in sys.argv
    results, structural_errors = audit_commands()
    metadata_errors, metadata_check_count = audit_metadata()

    failures: list[str] = list(structural_errors)
    total_checks = 0
    for fname, checks in results.items():
        for key, label, _ in COMMAND_CHECKS:
            value = checks[key]
            if value is None:
                continue
            total_checks += 1
            if not value:
                failures.append(f"{fname}: {label}")
    total_checks += metadata_check_count
    failures.extend(metadata_errors)

    if show_matrix:
        print(render_matrix(results))
        print()

    if failures:
        print("AUDIT FAILED:")
        for f in failures:
            print(f"  FAIL {f}")
        return 1

    role_count = sum(1 for f in results if f in ROLE_COMMANDS)
    util_count = sum(1 for f in results if f in UTILITY_COMMANDS)
    router_count = sum(1 for f in results if f in ROUTER_COMMANDS)
    print(f"All {total_checks} conformance checks passed "
          f"({role_count} role commands x {len(COMMAND_CHECKS)} checks "
          f"+ {util_count} utility commands x {len(UTILITY_CHECK_KEYS)} checks "
          f"+ {router_count} router commands x {len(ROUTER_CHECK_KEYS)} checks "
          f"+ metadata).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
