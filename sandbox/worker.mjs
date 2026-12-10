import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {loadSculta} from '/opt/sculta/node_modules/sculta-3d/lib/index.mjs';

const home = '/var/lib/a0-worker';
const packageInfo = JSON.parse(fs.readFileSync('/opt/sculta/node_modules/sculta-3d/package.json'));
const wasmHash = createHash('sha256').update(fs.readFileSync('/opt/sculta/node_modules/sculta-3d/wasm/sculta.wasm')).digest('hex');
const engine = await loadSculta();
function write(name, data) {
  fs.writeFileSync(`${home}/${name}.tmp`, JSON.stringify(data));
  fs.renameSync(`${home}/${name}.tmp`, `${home}/${name}.json`);
}
const identity = {mode:'wasm', package:packageInfo.name, version:packageInfo.version, wasm_sha256:wasmHash};
const formats = ['glb','step','3mf','stl','obj','svg','png'];
function handle(p) {
  if (p.action === 'spec') return {text: p.topic ? engine.specTopic(p.topic) : engine.spec(), engine:identity};
  const session = engine.createSession();
  try {
    const methods = ['insertAsset','eval','inspect','invariants','features','lint','exportSceneBytes','exportSceneSvg','exportViewPngBytes'];
    for (const name of methods) if (typeof session[name] !== 'function') throw Error(`Pinned Sculta package lacks ${name}`);
    if (p.action === 'probe') return {engine:identity, methods};
    if (typeof p.source !== 'string' || Buffer.byteLength(p.source) > 65536) throw Error('Source exceeds 64 KiB');
    session.setUnit(p.unit || 'mm');
    for (const asset of p.assets || []) {
      if (!/^[a-zA-Z0-9_-]+\.(glb|obj|stl)$/.test(asset.name)) throw Error('Invalid asset key');
      const bytes = Buffer.from(asset.data, 'base64');
      if (bytes.length > 20*1024*1024) throw Error('Import exceeds 20 MiB');
      session.insertAsset(asset.name, bytes);
    }
    // The WASM session sees inserted asset bytes only, never host filesystem paths.
    const observation = session.eval(p.source, {strict:true});
    if (!observation.ok) throw Error((observation.text || 'Strict evaluation failed').slice(0,8000));
    const lint = session.lint();
    const features = {};
    if (p.part) {
      if (!Object.hasOwn(observation.parts, p.part)) throw Error('Part not found');
      features[p.part] = session.features(p.part);
    }
    const outputs = [];
    for (const format of [...new Set(p.formats || [])]) {
      if (!formats.includes(format)) throw Error('Unsupported export format');
      const options = {size:p.size || 512, view:p.view || 'quad', part:p.part, scene:!p.part};
      let raw;
      if (format === 'png') raw = session.exportViewPngBytes(options);
      else if (format === 'svg' && !p.part) raw = Buffer.from(session.exportSceneSvg());
      else raw = p.part ? session.exportBytes(format, options) : session.exportSceneBytes(format);
      const bytes = typeof raw === 'string' ? Buffer.from(raw) : Buffer.from(raw);
      if (!bytes.length || bytes.length > 16*1024*1024) throw Error('Export is empty or exceeds 16 MiB');
      outputs.push({format, data:bytes.toString('base64'), bytes:bytes.length, sha256:createHash('sha256').update(bytes).digest('hex')});
    }
    return {engine:identity, observation, lint, features, outputs};
  } finally {session.free();}
}
const first = JSON.parse(fs.readFileSync('/request/request.json','utf8'));
handle({action:'probe'});
write('ready', {boot:first.boot, engine:identity});
let last = null;
while (true) {
  let request = {};
  try {request = JSON.parse(fs.readFileSync('/request/request.json','utf8'));} catch {}
  if (request.id && request.id !== last) {
    last = request.id;
    try {write('response', {id:last, result:handle(request.payload)});}
    catch (e) {write('response', {id:last, error:String(e.message).slice(0,8000)});}
  } else if (!request.id && last) {
    fs.rmSync(`${home}/response.json`, {force:true});
    write('ack', {id:last});
    last = null;
  }
  await new Promise(resolve=>setTimeout(resolve,40));
}
