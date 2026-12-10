<img src="logo.webp" width="96" height="96" alt="Sculta Studio sculpted S logo">

# Sculta Studio

Create parametric parts and assemblies inside Agent Zero v3. Sculta Studio connects a local 3D workspace and an on-demand agent skill to the same versioned documents.

## Install and open

1. Download `sculta_studio-1.0.0.zip` from the [latest release](https://github.com/TerminallyLazy/a0-sculta-studio/releases/latest), then install it using Agent Zero's Plugins ZIP installer. You can also install the repository URL through the Plugin Hub.
2. Open **Sculta Studio** from the canvas surfaces. Choose **New → Mounting flange**, then **Evaluate**.
3. First use provisions the plugin's own sandbox and installs the integrity-pinned Sculta 0.4.6 npm package. Internet access is needed for that first installation. Subsequent modeling runs locally.

No manual Execute step, API key, external MCP server, or host Node installation is needed for geometry. Agent conversations require a model configured normally in Agent Zero.

Developed against the v3 image containing Agent Zero commit `3b3546880658e3427584b81ed251d22618f675cf` (`pre-v3.4`). Older v3 builds must provide the skill-callable, shared Editor, surfaces, and SandboxWorker APIs used here. The manifest's v3 range is a compatibility family, not a claim that every historical v3 build has been tested.

## Work with a model

- **Model:** orbit, zoom, fit, choose a view, select parts, isolate/hide them, and toggle wireframe. The viewer uses locally bundled Three.js. WebGL failure falls back to the engine's PNG preview.
- **Edit source:** opens `source.sculta` in Agent Zero's shared Editor. Save there, return to Studio, and evaluate. Evaluation refuses to proceed while that Editor tab has unsaved changes.
- **Render / Blueprint:** generate a PNG view or dimensioned SVG. Rendering and exports evaluate the currently saved source and publish a new revision. They do not silently reuse a stale model.
- **Inspect:** select a part to see dimensions, volume, topology, and engine features; diagnostics include lint/contact output. Geometry validity alone is not a fabrication certification.
- **History:** label a successful revision as a checkpoint or restore any earlier source as a new revision. Previous revisions and outputs remain available on disk.
- **Exports:** download full assemblies or selected parts as GLB, STEP, 3MF, STL, OBJ, SVG, or PNG. Unchanged-source exports retain the other formats already generated for that revision.
- **Import:** open a `.sculta` source, or attach a GLB/STL/OBJ asset to the current document. Reference a mesh with `load("filename.glb")`. Asset keys contain only letters, digits, underscores and hyphens; they cannot overwrite existing keys.

The model's `units(...)` declaration is authoritative. GLB exports use metres. STEP and 3MF record model units. STL and OBJ have no unit declaration, so carry the displayed unit into the receiving application. STEP may use planar fallback surfaces.

## Use from chat

Ask for a mounting bracket, printable enclosure, or Sculta model. Agent Zero can discover and load **sculta-modeling** through `skills_tool`; loading it exposes the native `sculta` callable. The skill contains the workflow and links to recipes; `sculta action=spec` reads the installed engine's language reference.

Typical sequence: `list` → `create` → `eval` → `inspect` → `export`. Each mutation requires the latest `base_revision`. Supply a complete replacement script, not a fragment appended to hidden engine state. Temporary helper meshes start with `_`. Full assemblies preserve separately named parts.

Call Sculta directly in the chat that loaded the skill. The core parallel helper creates a different background context without that skill history. Include the current `base_revision` for inspection and export operations too. Use the result's **Open in Sculta Studio** button and **Exports** tab to download artifacts.

The callable supports `list`, `create`, `get`, `eval`, `inspect`, `lint`, `render`, `draw`, `export`, `tx`, `spec`, `status`, and `cancel`. `tx` supports checkpoint, restore, undo and reset. UI imports deliberately stay outside the callable's schema so large binary data is never placed into model tool arguments. Tool Access can deny `plugin:sculta_studio:sculta`; hidden or unloaded skills do not expose the callable.

Studio and the agent share the active project's documents. Without a project, each chat has its own scope. Opening Studio from the welcome screen uses a separate workspace; those documents do not automatically become part of a later chat.

## Storage and execution

Documents live under:

```text
/a0/usr/workdir/sculta_studio/documents/<scope hash>/<document ID>/
  document.json
  source.sculta
  revisions/<number>.json
  assets/<registered name>
  artifacts/<opaque ID>.<format>
```

Each successful revision records source, source hash, imported asset hashes, units, engine/WASM identity, observations, lint and output hashes. Artifact downloads require authentication, the correct context, document, revision and artifact ID. The API never accepts an arbitrary output path. Source files belong to the normal Agent Zero work directory so the shared Editor can open them through its existing permissions.

The owned `service-sculta-studio` sandbox receives read-only plugin source and a private request directory. It does not mount the user's work directory. The WASM engine receives only registered asset bytes; paths such as `/etc/passwd` are not assets. No native CLI or remote HTTP backend is exposed in this release.

One worker executes at a time, with at most eight queued/running jobs. Source is limited to 64 KiB; imports to eight files of 20 MiB each; each export to 16 MiB. Render size is 128–2048 pixels. Settings configure the evaluation deadline (default 30 seconds) and document quota (default 512 MiB). Initial dependency setup has a separate 15-minute deadline and reports progress through runtime status.

Cancellation and deadline expiry stop the owned worker. Failed jobs preserve the previous successful revision. A changed source or asset list at commit time produces a conflict instead of replacing the user's changes. Request IDs are deduplicated while their bounded in-memory job records remain available. A server restart interrupts pending jobs; completed revisions persist.

## Lifecycle and backup

Disable stops current work and the worker. Re-enable starts it on demand. Update calls the same stop path. Uninstall removes only the plugin-owned runtime and plugin installation; **documents, sources and exports are retained**. Reinstall reconnects to those documents. Back up the document directory and Agent Zero's normal user volume. There is no automatic destructive pruning.

The initial development storage location `usr/sculta_studio/documents` is moved to the work directory on install only when the destination does not exist; an existing destination is never overwritten.

See [VALIDATION.md](VALIDATION.md) for tested behavior and limits, and [THIRD_PARTY.md](THIRD_PARTY.md) for dependency pins and attribution. GPL-3.0-or-later; see [LICENSE](LICENSE).
