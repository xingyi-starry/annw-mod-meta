#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Orchestrate the pinned annw-mod-tool without replacing core validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT / ".tmp"


def run(*args: object) -> None:
    command = [str(arg) for arg in args]
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def active_manifests() -> list[tuple[str, Path]]:
    result = [( "runtime", path) for path in sorted((ROOT / "runtimes").glob("*/*.json"))]
    mod_root = ROOT / "mods"
    if mod_root.is_dir():
        result.extend(("mod", path) for path in sorted(mod_root.glob("*/*.json")))
    return result


def check_schema_export(tool: str) -> None:
    generated = TEMP / "schemas-generated"
    if generated.exists():
        shutil.rmtree(generated)
    run(tool, "schema", "export", "--output-dir", generated)
    for name in ("mod-manifest.schema.json", "runtime-manifest.schema.json", "index.schema.json"):
        generated_schema = json.loads((generated / name).read_text(encoding="utf-8"))
        committed_schema = json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8"))
        if generated_schema != committed_schema:
            raise RuntimeError(f"schema/{name} differs from fixed core export; regenerate and review it")


def verify_remote_artifact(tool: str, kind: str, manifest_path: Path, document: dict) -> None:
    artifact = document["artifact"]
    url = artifact["urls"][0]
    if urlsplit(url).scheme != "https":
        raise RuntimeError(f"refusing non-HTTPS production artifact URL {url!r}")
    destination = TEMP / "downloaded" / f"{artifact['sha256']}.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": "annw-mod-meta-validation/1"})
    maximum = int(artifact["size"])
    written = 0
    with urlopen(request, timeout=90) as response:
        if urlsplit(response.geturl()).scheme.lower() != "https":
            raise RuntimeError(f"redirect left HTTPS for {url!r}")
        if response.headers.get("Content-Length") and int(response.headers["Content-Length"]) != maximum:
            raise RuntimeError(f"artifact Content-Length differs for {url!r}")
        with destination.open("wb") as output:
            while True:
                chunk = response.read(min(1024 * 1024, maximum + 1 - written))
                if not chunk:
                    break
                written += len(chunk)
                if written > maximum:
                    raise RuntimeError(f"artifact exceeds declared size for {url!r}")
                output.write(chunk)
    if written != maximum:
        raise RuntimeError(f"artifact size differs for {url!r}: {written} != {maximum}")
    run(tool, "archive", "verify", destination, manifest_path, "--kind", kind)


def validate(tool: str, remote: bool) -> None:
    run(sys.executable, "tools/check_repository.py")
    check_schema_export(tool)
    for kind, path in active_manifests():
        document = json.loads(path.read_text(encoding="utf-8"))
        run(tool, "manifest", "validate", path, "--kind", kind)
        if remote:
            verify_remote_artifact(tool, kind, path, document)

    fixture = TEMP / "fixture"
    run(sys.executable, "tools/fixture.py", "build", "--output", fixture)
    for path in sorted((fixture / "mods").glob("*/*.json")):
        run(tool, "manifest", "validate", path, "--kind", "mod", "--allow-file-urls")
        archive = fixture / "artifacts" / f"{path.parent.name}-{path.stem}.zip"
        run(tool, "archive", "verify", archive, path, "--kind", "mod", "--allow-file-urls")
    registry = fixture / "registry"
    run(
        tool,
        "index",
        "build",
        fixture / "mods",
        registry,
        "https://raw.githubusercontent.com/xingyi-starry/annw-mod-meta/registry",
        "--allow-file-urls",
    )
    index = json.loads((registry / "v1" / "index.json").read_text(encoding="utf-8"))
    assert index["generation"] == 1
    assert sorted(index["mods"]["example.text"], key=lambda item: item["version"])[0]["version"] == "1.0.0"
    assert len(index["mods"]["example.text"]) == 2
    first = next(item for item in index["mods"]["example.text"] if item["version"] == "1.0.0")
    assert first["manifest_url"].endswith("/v1/manifests/example.text/1.0.0.json")
    assert (registry / "v1/manifests/example.text/1.0.0.json").is_file()
    print("Local deterministic fixture passed manifest/archive/index validation; no production signature was generated.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", default="annw-mod-tool")
    parser.add_argument("--remote", action="store_true", help="Download only active manifests' first HTTPS artifact URL")
    args = parser.parse_args()
    validate(args.tool, args.remote)


if __name__ == "__main__":
    main()
