# Third-party components

Sculta Studio is distributed under GPL-3.0-or-later; see LICENSE.

- Sculta by wrong-nebula: `sculta-3d@0.4.6`, GPL-3.0-or-later, https://github.com/wrong-nebula/sculta . Downloaded automatically inside the owned guest using the integrity-pinned lockfile. The package includes its license and source references. Recipes and skill guidance adapt its SKILL.md and AGENTS.md. Engine WASM SHA-256 verified in the lab: `ecc2059dc9b40a2a5a0be4de0147a12227dbd45405714ecfccac6bb23f4513d3`.
- Three.js 0.180.0 by the Three.js authors, MIT. Selected distribution files are served locally under webui/vendor; see THREE-LICENSE.txt there. Bare module imports were changed to relative local imports. No CDN requests are required.
- Runtime and UI integration use the host Agent Zero framework. The sandbox adapter specializes its existing SandboxWorker lifecycle for a custom-plugin source mount; it does not replace the sandbox manager.

Upstream model-format caveats apply: STEP may contain planar fallback geometry; GLB uses metres; STL and OBJ do not declare units. Sculta is a polyhedral modeler, not a full replacement for every CAD or Blender operation.
