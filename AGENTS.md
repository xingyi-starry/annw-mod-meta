# ANNW metadata and tooling

- CLI source, author/maintainer documentation and actual Skills live here; shared models and safety rules come from the independent annw-mod-schema Git dependency. Do not depend on the desktop manager repository for publication.
- Fix shared rule changes upstream and pin a reviewed commit in both consumers. Export editor schemas using the same CLI; do not hand-maintain a divergent model.
- Mod manifests and release artifacts are immutable after publication. Ordinary mods only own approved BepInEx payload directories; runtimes own BepInEx core and Doorstop.
- Keep public registry data CC0-1.0 and CLI, tools, Skills, development docs and exported schemas MIT; individual Mod licenses remain explicit.
- Only the protected publication workflow handles production signing. Never generate or commit maintainer private keys, disable signature/hash validation or force-push registry history.
- Tests use synthetic archives and temporary roots, never real game directories. Skills must preserve user intent and existing publication authorization rather than inventing additional approval flows.
