---
name: sculta-modeling
description: Create, revise, inspect and export 3D parts, printable models and assemblies in Sculta Studio using parametric Sculta-Pipe scripts.
triggers: [Sculta, 3D model, mounting bracket, printable enclosure, CAD part, mesh import, gear assembly]
metadata:
  tool:
    name: sculta
    parameters:
      type: object
      properties:
        action: {type: string, enum: [list, create, get, eval, inspect, lint, render, draw, export, tx, spec, status, cancel]}
        document_id: {type: string}
        title: {type: string}
        script: {type: string}
        unit: {type: string, enum: [mm, cm, m, in, um, ft]}
        base_revision:
          type: integer
          description: Current document revision returned by get or the last successful operation. Required for eval, inspect, lint, render, draw, export and tx.
        revision: {type: integer}
        formats: {type: array, items: {type: string, enum: [glb, step, 3mf, stl, obj, png, svg]}}
        part: {type: string}
        view: {type: string, enum: [quad, front, back, right, left, top, iso]}
        size: {type: integer, minimum: 128, maximum: 2048}
        operation: {type: string, enum: [checkpoint, restore, undo, reset]}
        label: {type: string}
        topic: {type: string, enum: [deform, curves, uv, normals, remesh, scene]}
        job_id: {type: string}
        request_id: {type: string}
      required: [action]
      additionalProperties: false
---

# Sculta modeling

Use `sculta` after loading this skill. The tool and Studio share documents in the current project, or current chat if there is no project. Use `list` first when continuing existing work; `get` gives the complete source and latest revision. Do not guess document IDs or file paths.

Call `sculta` directly from the chat that loaded this skill. Agent Zero's `parallel` helper creates a separate background context without the loaded skill history, so it cannot use this chat's Sculta binding or document scope. Keep dependent modeling operations sequential; do not change Tool Access rules to work around that boundary.

1. Establish dimensions, units, and whether the goal is visual or printable. Default new mechanical models to `units("mm")`. Read `spec` for the installed engine's syntax, and a `topic` only when needed.
2. `create` a document with a complete script. Use declarative pipes and semantic selectors, not vertex indices. Temporary helper meshes start with `_`; only final named parts should appear in the assembly. See `references/recipes.md`.
3. `eval` with `document_id`, the latest `base_revision`, the complete replacement script, and `formats:["glb","png","svg"]`. Full scenes are exported by default. Specify `part` only for an intentional single-part output. Never boolean-merge separate objects merely to preview them together.
4. Check watertightness, zero non-manifold/boundary edges, dimensions, volume, genus, and the engine's lint/contact output. `inspect` with a part returns features and thickness estimates. Always pass the latest `base_revision` for `inspect`, `lint`, `render`, `draw`, `export`, and `tx`, as well as `eval`. Use the revision from the last result or refresh with `get`; omission is not a request to use the latest revision. Strict evaluation is always enabled. A failed operation preserves the previous successful revision.
5. Inspect the engine PNG visually where available. Use section/clearance queries in source for geometric questions; lint alone does not certify fabrication suitability.
6. Re-export after changing source. Use `tx` with a named checkpoint, undo, or restore for durable revision history. Conflicts require `get` and reconciliation with the user's latest source; never retry by blindly overwriting it.

The callable waits for queued evaluations and returns the result. Status/cancel are available for an explicit job ID. First use provisions the owned sandbox automatically. Do not run shell installers or alter global MCP/model configuration.

Successful modeling results include an **Open in Sculta Studio** button in the chat. The user downloads generated files from the Studio's **Exports** tab. Artifact IDs are scoped handles, not public URLs: do not invent download links or read private artifact storage to construct them. Report the available formats and direct the user to the result button and Exports tab.

```json
{"tool_name":"sculta","tool_args":{"action":"create","title":"Mounting flange","unit":"mm","script":"units(\"mm\")\nflange = box(40,20,4) | cut(cyl(5,10)) | cut(cyl(2.5,10), at=[(-14,-5,0),(-14,5,0),(14,-5,0),(14,5,0)])"}}
```

Use the ID and revision from that response:

```json
{"tool_name":"sculta","tool_args":{"action":"eval","document_id":"<returned ID>","base_revision":0,"formats":["glb","png","svg"]}}
```

GLB converts geometry to metres. STEP and 3MF record the model unit. STL and OBJ retain coordinates without a unit field: state the intended units when handing them off. STEP may use planar fallback surfaces. Imported assets must be explicitly uploaded through Studio; `load("registered_name.glb")` can access only registered asset bytes.

Detailed language guidance is returned by the installed engine. Adapted from wrong-nebula/Sculta's GPL-3.0-or-later SKILL.md and AGENTS.md; see the plugin's THIRD_PARTY.md.
