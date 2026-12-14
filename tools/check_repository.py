#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Dependency-free source checks; annw-mod-tool remains authoritative."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ID_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}\Z")
HASH_RE = re.compile(r"[0-9a-f]{64}\Z")
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


class CheckError(ValueError):
    pass


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise CheckError(f"{path.relative_to(ROOT)}: invalid UTF-8 JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise CheckError(f"{path.relative_to(ROOT)}: JSON root must be an object")
    return value


def check_path(value: str, allowed: str) -> None:
    path = PurePosixPath(value)
    if not value or value.startswith(("/", "\\")) or "\\" in value or ":" in value or "\x00" in value:
        raise CheckError(f"unsafe archive/install path: {value!r}")
    if any(part in {"", ".", ".."} for part in path.parts):
        raise CheckError(f"non-normal archive/install path: {value!r}")
    for part in path.parts:
        if part.endswith((".", " ")) or part.split(".", 1)[0].rstrip().upper() in RESERVED:
            raise CheckError(f"Windows-incompatible path: {value!r}")
    if allowed == "mod":
        if not (len(path.parts) >= 3 and path.parts[0] == "BepInEx" and path.parts[1] in {"plugins", "patchers", "config"}):
            raise CheckError(f"ordinary mod path outside plugins/patchers/config: {value!r}")
    elif allowed == "runtime":
        is_core = len(path.parts) >= 3 and path.parts[:2] == ("BepInEx", "core")
        if not is_core and value not in {".doorstop_version", "doorstop_config.ini", "winhttp.dll"}:
            raise CheckError(f"runtime path outside core/Doorstop allow-list: {value!r}")


def check_common(document: dict, path: Path, kind: str, expected_id: str, version: str) -> list[dict]:
    relative = path.relative_to(ROOT)
    if document.get("schema_version") != 1 or document.get("kind") != kind:
        raise CheckError(f"{relative}: expected schema_version=1 kind={kind}")
    metadata = document[kind]
    if metadata.get("id") != expected_id or metadata.get("version") != version:
        raise CheckError(f"{relative}: path and id/version differ")
    if kind == "runtime":
        components = version.split(".")
        if (
            len(components) not in {3, 4}
            or any(not item.isascii() or not item.isdigit() for item in components)
            or any(len(item) > 1 and item.startswith("0") for item in components)
        ):
            raise CheckError(f"{relative}: runtime version must have three/four canonical numeric components")
    if not ID_RE.fullmatch(expected_id):
        raise CheckError(f"{relative}: invalid id {expected_id!r}")
    game = document.get("game", {})
    if game.get("game_id") != "tactical-annihilation" or game.get("steam_app_id") != 3345550:
        raise CheckError(f"{relative}: wrong game identity")
    if not game.get("assembly_sha256") or any(not HASH_RE.fullmatch(item) for item in game["assembly_sha256"]):
        raise CheckError(f"{relative}: game requires lower-case full SHA-256 hashes")
    artifact = document.get("artifact", {})
    urls = artifact.get("urls", [])
    if not urls or not isinstance(artifact.get("size"), int) or artifact["size"] <= 0 or not HASH_RE.fullmatch(artifact.get("sha256", "")):
        raise CheckError(f"{relative}: incomplete artifact identity")
    for url in urls:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise CheckError(f"{relative}: production artifact URL must be credential-free HTTPS: {url!r}")
    files = document.get("files")
    if not isinstance(files, list) or not files:
        raise CheckError(f"{relative}: files must not be empty")
    seen_archive: set[str] = set()
    seen_install: set[str] = set()
    for item in files:
        archive_path = item.get("archive_path", "")
        install_path = item.get("install_path", "")
        check_path(archive_path, kind)
        check_path(install_path, kind)
        if item.get("size", 0) <= 0 or not HASH_RE.fullmatch(item.get("sha256", "")):
            raise CheckError(f"{relative}: invalid payload identity for {archive_path!r}")
        if archive_path.casefold() in seen_archive or install_path.casefold() in seen_install:
            raise CheckError(f"{relative}: duplicate/case-colliding path {archive_path!r}")
        seen_archive.add(archive_path.casefold())
        seen_install.add(install_path.casefold())
    return files


def check_active_documents() -> None:
    for path in sorted((ROOT / "mods").glob("*/*.json")) if (ROOT / "mods").is_dir() else []:
        check_common(read_json(path), path, "mod", path.parent.name, path.stem)
    for path in sorted((ROOT / "runtimes" / "bepinex").glob("*.json")):
        document = read_json(path)
        files = check_common(document, path, "runtime", "bepinex", path.stem)
        required = {".doorstop_version", "doorstop_config.ini", "winhttp.dll"}
        installed = {item["install_path"] for item in files}
        if not required.issubset(installed) or not any(item.startswith("BepInEx/core/") for item in installed):
            raise CheckError(f"{path.relative_to(ROOT)}: incomplete core/Doorstop runtime")
        if document.get("ignored_archive_entries", []) != ["changelog.txt"]:
            raise CheckError(f"{path.relative_to(ROOT)}: only explicit official changelog.txt may be ignored")
    pending_path = ROOT / "examples" / "xingyistarry.mp" / "0.11.3.json"
    pending = read_json(pending_path)
    if pending.get("publication_status") != "pending_standard_asset" or "artifact" in pending:
        raise CheckError("real MP inventory must stay non-active and contain no fabricated artifact URL")
    if len(pending.get("files", [])) != 8 or any("Uninstall" in item["archive_path"] for item in pending["files"]):
        raise CheckError("real MP inventory must contain only the verified seven DLLs plus cfg")


def check_base_immutable(base_ref: str) -> None:
    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=MD", f"{base_ref}..HEAD", "--", "mods", "runtimes"],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    changed = [line for line in result.stdout.splitlines() if line]
    if changed:
        raise CheckError("existing version manifests are immutable; modified/deleted: " + ", ".join(changed))


def refs_by_version(index: dict, kind: str) -> dict[tuple[str, str], dict]:
    refs: dict[tuple[str, str], dict] = {}
    for mod_id, versions in index.get(kind, {}).items():
        for item in versions:
            key = (mod_id, item["version"])
            if key in refs:
                raise CheckError(f"duplicate index reference {key}")
            refs[key] = item
    return refs


def check_previous_index(previous_path: Path, new_path: Path) -> None:
    previous = json.loads(previous_path.read_text(encoding="utf-8"))
    new = json.loads(new_path.read_text(encoding="utf-8"))
    if new.get("generation", 0) <= previous.get("generation", 0):
        raise CheckError("new registry generation must be previous generation + at least one")
    for kind in ("mods", "runtimes"):
        old_refs = refs_by_version(previous, kind)
        new_refs = refs_by_version(new, kind)
        for key, old in old_refs.items():
            # Delisting is allowed, but a retained immutable id@version cannot change.
            if key in new_refs and new_refs[key] != old:
                raise CheckError(f"immutable index reference changed: {kind}/{key[0]}@{key[1]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", help="Reject modification/deletion of manifests already in this Git ref")
    parser.add_argument("--previous-index", type=Path)
    parser.add_argument("--new-index", type=Path)
    args = parser.parse_args()
    if bool(args.previous_index) != bool(args.new_index):
        parser.error("--previous-index and --new-index must be supplied together")
    try:
        for path in sorted(ROOT.rglob("*.json")):
            if ".git" not in path.parts and not any(part in {".tmp", "v1"} for part in path.parts):
                read_json(path)
        check_active_documents()
        if args.base_ref:
            check_base_immutable(args.base_ref)
        if args.previous_index and args.new_index:
            check_previous_index(args.previous_index, args.new_index)
    except (CheckError, OSError, json.JSONDecodeError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
    print("Repository source checks passed (core schema/archive validation is still required).")


if __name__ == "__main__":
    main()
