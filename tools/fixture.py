#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build deterministic, local-only archive/manifest fixtures with stdlib only."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile

ASSEMBLY = "b10f623d82bd1307c334d8ae9ebc5e24c7d8c94d1f4bfff91bfbd25666d7dfba"


def package_payloads(mod_id: str, version: str) -> dict[str, bytes]:
    if mod_id == "example.library":
        return {
            "BepInEx/plugins/Example.Library/library.txt": (
                b"ANNW synthetic library fixture 1.2.0\n"
                b"Text only: no executable payload.\n"
            )
        }
    if mod_id == "example.text" and version == "1.0.0":
        return {
            "BepInEx/config/example.text.cfg": b"[Fixture]\nChannel = stable\n",
            "BepInEx/plugins/Example.Text/hello.txt": b"Hello from synthetic example.text 1.0.0.\n",
        }
    if mod_id == "example.text" and version == "1.1.0":
        return {
            "BepInEx/config/example.text.cfg": b"[Fixture]\nChannel = stable\nDetails = true\n",
            "BepInEx/plugins/Example.Text/hello.txt": b"Hello from synthetic example.text 1.1.0.\n",
            "BepInEx/plugins/Example.Text/optional-integration.txt": (
                b"Optional integration example.integration >=1.0 <2 is only resolver metadata.\n"
            ),
        }
    raise ValueError(f"Unknown fixture package {mod_id}@{version}")


def make_zip(destination: Path, payloads: dict[str, bytes]) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Stored entries and fixed metadata make bytes independent of zlib versions.
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(payloads):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payloads[name])


def file_record(path: str, data: bytes) -> dict[str, object]:
    return {
        "archive_path": path,
        "install_path": path,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def build_manifest(mod_id: str, version: str, archive_path: Path) -> dict[str, object]:
    payloads = package_payloads(mod_id, version)
    manifest: dict[str, object] = {
        "schema_version": 1,
        "kind": "mod",
        "mod": {
            "id": mod_id,
            "name": "ANNW Synthetic Text Fixture" if mod_id == "example.text" else "ANNW Synthetic Library Fixture",
            "version": version,
            "description": "Local deterministic text-only CI fixture; never publish as a real mod.",
            "authors": ["ANNW CI fixture"],
            "license": "CC0-1.0",
            "homepage": "https://github.com/xingyi-starry/annw-mod-meta",
        },
        "game": {
            "game_id": "tactical-annihilation",
            "steam_app_id": 3345550,
            "assembly_sha256": [ASSEMBLY],
            "display_version": "fixture-only",
        },
        "runtime": {"bepinex_version": ">=5.4.23.5, <6.0.0"},
        "artifact": {
            "urls": [archive_path.resolve().as_uri()],
            "size": archive_path.stat().st_size,
            "sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        },
        "files": [file_record(path, payloads[path]) for path in sorted(payloads)],
        "plugin_guids": [mod_id],
        "exclusive_directories": [
            str(PurePosixPath("BepInEx/plugins") / ("Example.Text" if mod_id == "example.text" else "Example.Library"))
        ],
    }
    if mod_id == "example.text":
        manifest["dependencies"] = [
            {"mod_id": "example.library", "version": ">=1.2.0, <2"},
            {"mod_id": "example.integration", "version": "^1.0", "optional": True},
        ]
        if version == "1.1.0":
            manifest["conflicts"] = [{"mod_id": "example.legacy", "version": "<1"}]
    return manifest


def build(output: Path) -> None:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for mod_id, version in (
        ("example.library", "1.2.0"),
        ("example.text", "1.0.0"),
        ("example.text", "1.1.0"),
    ):
        payloads = package_payloads(mod_id, version)
        if any(PurePosixPath(name).suffix.lower() in {".dll", ".exe", ".bat", ".cmd", ".ps1", ".sh"} for name in payloads):
            raise AssertionError("fixture unexpectedly contains executable/script content")
        archive_path = output / "artifacts" / f"{mod_id}-{version}.zip"
        make_zip(archive_path, payloads)
        manifest = build_manifest(mod_id, version, archive_path)
        manifest_path = output / "mods" / mod_id / f"{version}.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(manifest_path)
    print(
        "Local-only archive URL fixture ready. Validate each manifest with "
        "annw-mod-tool using --allow-file-urls, verify its archive, then build an index. "
        "For a signed end-to-end test use the manager/core fixed test fixture key only; "
        "do not generate or substitute a production key. Fixtures are not copied into the repository root."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser("build", help="Rebuild all local fixture ZIPs and manifests")
    build_parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.output)


if __name__ == "__main__":
    main()
