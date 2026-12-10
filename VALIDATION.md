# Validation

Sculta Studio 1.0.0 was exercised in an isolated Agent Zero v3 lab on 2026-12-08 and rechecked for publication on 2026-12-09. Framework commit: `3b3546880658e3427584b81ed251d22618f675cf` (`pre-v3.4`). Sculta: integrity-pinned `sculta-3d@0.4.6` WASM. No Agent Zero core changes were needed.

## Verified behavior

- Actual engine execution and parsed GLB, STEP, 3MF, STL, OBJ, PNG and SVG outputs; separate named scene parts; GLB metre conversion and 3MF millimetres.
- Registered mesh imports, rejected arbitrary paths/forged artifact IDs, stale-revision conflicts, invalid-source preservation, and scoped artifact retrieval.
- Native skill discovery/load/callable binding, unloaded/hidden/denied Tool Access gates, separate chat scopes and shared project scope.
- Revision history, checkpoints/restore, request deduplication, concurrent source-edit conflict protection, cancellation, actual deadline expiry and recovery.
- Five starter models: flange, enclosure, bolt, mug and gear assembly.
- ZIP installation, disable/re-enable, pre-update stop, uninstall/reinstall with document retention and cleanup of the owned runtime.
- Desktop Chrome: interactive model/part controls, PNG and SVG previews, shared Editor unsaved-change guard, successful saved revision, and command overflow at a 400-pixel viewport.
- One real Codex-connected conversation with the UI model label `gpt-6-astra`: ordinary request loaded the skill and created a four-hole mounting plate; follow-up revised the same document from 6 to 8 mm thick. Chat results opened the matching Studio document. A browser STEP download completed; authenticated GLB/STEP downloads matched their recorded hashes.

The first model conversation exposed missing workflow guidance. The skill now requires direct calls in the loaded chat, current revision arguments for inspection/export, and downloads through Studio Exports. The follow-up was asked to reread that updated skill and completed without a Sculta tool error. This is one assisted acceptance conversation, not a claim about every model or provider.

## Limits

- WASM backend only. Native CLI, remote HTTP and Blender adapters are not included.
- Desktop Chrome evidence; physical mobile devices and light-theme visual acceptance were not part of the test record.
- The manifest declares the v3 compatibility family. Older v3 builds must supply the shared Editor, canvas, native skill-callable and SandboxWorker contracts used here.
- Geometry checks are not fabrication certification. STEP may contain planar fallback surfaces; STL and OBJ do not declare units.
- Quotas apply per document. Documents intentionally survive uninstall; there is no automatic destructive pruning.

The custom logo is included at the repository root and `webui/thumbnail.webp`; the thumbnail is square and below the Plugin Index's 20 KB limit.
