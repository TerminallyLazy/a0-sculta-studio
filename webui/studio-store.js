import {createStore} from '/js/AlpineStore.js';
import {callJsonApi,fetchApi} from '/js/api.js';
import {open as openSurface} from '/js/surfaces.js';
import {toastFrontendError,toastFrontendSuccess,toastFrontendInfo} from '/components/notifications/notification-store.js';
import {recipes} from './recipes.js';

const endpoint='plugins/sculta_studio/studio';
let viewer=null,host=null,urls=[],sequence=0,runSequence=0;
const context=()=>globalThis.getContext?.()||'';
async function request(data,ctx=context()){const r=await callJsonApi(endpoint,{context_id:ctx,...data});if(!r?.ok)throw Error(r?.error||'Sculta request failed');return r.data;}
export const store=createStore('scultaStudio',{
  documents:[],doc:null,selectedId:'',recipe:'flange',recipes,tab:'model',view:'quad',size:512,
  selectedPart:'',features:null,png:'',svg:'',busy:false,job:null,config:{},runtime:{},
  wire:false,webgl:true,exportFormat:'glb',exportPart:false,checkpointLabel:'',ctx:'',
  init(){},
  contextChanged(){if(this.ctx!==context()){this.syncContext();queueMicrotask(()=>this.refresh());}},
  launch(){return openSurface('sculta');},
  syncContext(){if(this.ctx===context())return;this.ctx=context();++sequence;++runSequence;this.busy=false;this.job=null;this.doc=null;this.documents=[];this.selectedId='';this.selectedPart='';this.features=null;this.png='';this.svg='';viewer?.clear();urls.forEach(URL.revokeObjectURL);urls=[];},
  async mount(el){if(host&&host!==el){viewer?.dispose();viewer=null;}host=el;await this.refresh();},
  async onOpen(payload={}){if(payload.context_id&&payload.context_id!==context())return;await this.refresh();if(payload.document_id)await this.open(payload.document_id);},
  async refresh(){this.syncContext();const ctx=this.ctx;try{const result=await request({action:'list'},ctx);if(ctx!==context())return;this.documents=result.documents;this.config=result.config;this.runtime=result.runtime;if(this.doc&&this.documents.some(d=>d.id===this.doc.id))await this.open(this.doc.id);else if(this.documents.length)await this.open(this.documents[0].id);else{this.doc=null;this.selectedId='';viewer?.clear();}}catch(e){this.error(e);}},
  error(e){toastFrontendError(e.message||String(e),'Sculta Studio');},
  async create(){try{const recipe=this.recipes[this.recipe];const doc=await request({action:'create',title:recipe.title,script:recipe.source,unit:'mm'});this.documents.unshift(doc);await this.open(doc.id);}catch(e){this.error(e);}},
  async open(id){this.syncContext();const token=++sequence,ctx=context();try{const doc=await request({action:'get',document_id:id},ctx);if(token!==sequence||ctx!==context())return;this.doc=doc;this.selectedId=id;this.selectedPart='';this.features=null;await this.previews(token);}catch(e){this.error(e);}},
  async artifact(item,revision=this.doc.revision){const response=await fetchApi('/api/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'artifact',document_id:this.doc.id,revision,artifact_id:item.id,context_id:context()})});if(!response.ok)throw Error('Artifact could not be downloaded');return response.blob();},
  async previews(token){urls.forEach(URL.revokeObjectURL);urls=[];this.png='';this.svg='';const result=this.doc.result;if(!result){viewer?.clear();return;}
    for(const format of ['png','svg','glb']){const item=result.artifacts.find(a=>a.format===format&&!a.part);if(!item)continue;const blob=await this.artifact(item);if(token!==sequence)return;
      if(format==='glb'&&host){try{if(!viewer){const {ModelViewer}=await import('./viewer.js');const el=host.querySelector('[data-sculta-viewport]');viewer=new ModelViewer(el,name=>this.select(name));}await viewer.load(await blob.arrayBuffer());this.webgl=true;}catch(e){this.webgl=false;this.tab='render';toastFrontendInfo('Interactive view unavailable. The engine render is still available.','Sculta Studio');}}
      else{const url=URL.createObjectURL(blob);urls.push(url);this[format==='png'?'png':'svg']=url;}
    }
  },
  async edit(){try{await openSurface('editor',{path:this.doc.source_path,source:'sculta-studio'});}catch(e){this.error(e);}},
  async savedSource(){const {store:editor}=await import('/plugins/_editor/webui/editor-store.js');const tab=editor.tabs.find(t=>t.path===this.doc.source_path);if(tab&&editor.isTabDirty(tab))throw Error('Save the source in Editor before evaluating. Your unsaved edits are preserved.');},
  async run(action='eval',extra={}){if(this.busy||!this.doc)return;const id=this.doc.id,ctx=context(),operation=++runSequence;try{await this.savedSource();if(ctx!==context()||this.doc?.id!==id)return;this.busy=true;let job=await request({action,document_id:id,base_revision:this.doc.revision,size:Number(this.size),view:this.view,request_id:crypto.randomUUID(),...extra},ctx);if(operation===runSequence)this.job=job;
    while(['queued','running'].includes(job.state)){await new Promise(r=>setTimeout(r,350));job=await request({action:'status',job_id:job.id},ctx);if(operation===runSequence)this.job=job;}
    if(job.state!=='complete')throw Error(job.error||'Job did not complete');
    if(ctx===context()&&this.doc?.id===id){if(action==='inspect'||action==='lint'){this.features=job.result;this.tab='inspect';}else{await this.open(id);toastFrontendSuccess('Revision '+this.doc.revision+' is ready','Sculta Studio');}}
  }catch(e){if(operation===runSequence)this.error(e);}finally{if(operation===runSequence)this.busy=false;}},
  async cancel(){try{if(this.job)await request({action:'cancel',job_id:this.job.id});}catch(e){this.error(e);}},
  async select(name){this.selectedPart=name;viewer?.select(name);},
  inspect(){return this.run('inspect',this.selectedPart?{part:this.selectedPart}:{});},
  fit(){viewer?.fit(this.view==='quad'?'iso':this.view);},
  toggleWire(){this.wire=!this.wire;viewer?.wireframe(this.wire);},
  isolate(){viewer?.isolate(this.selectedPart);},
  hide(){viewer?.hide(this.selectedPart);},
  showAll(){viewer?.isolate('');},
  async export(){await this.run('export',{formats:[this.exportFormat],...(this.exportPart&&this.selectedPart?{part:this.selectedPart}:{})});},
  async download(item,revision=this.doc.revision){try{const blob=await this.artifact(item,revision);const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`${this.doc.title.replace(/[^\w-]+/g,'-')}-r${revision}.${item.format}`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){this.error(e);}},
  downloadSource(){const url=URL.createObjectURL(new Blob([this.doc.source],{type:'text/plain'}));const a=document.createElement('a');a.href=url;a.download='model.sculta';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);},
  async history(operation,revision){if(operation==='checkpoint'){try{await request({action:'tx',operation,document_id:this.doc.id,base_revision:this.doc.revision,label:this.checkpointLabel||'Checkpoint'});await this.open(this.doc.id);}catch(e){this.error(e);}}else await this.run('tx',{operation,revision});},
  async importFile(event){const file=event.target.files[0];if(!file)return;try{if(file.size>20*1024*1024)throw Error('Import exceeds 20 MiB');if(file.name.endsWith('.sculta')){const doc=await request({action:'create',title:file.name,script:await file.text()});this.documents.unshift(doc);await this.open(doc.id);}else{if(!this.doc)throw Error('Create a document before importing a mesh');const bytes=new Uint8Array(await file.arrayBuffer());let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));this.doc=await request({action:'import',document_id:this.doc.id,name:file.name,data:btoa(raw)});toastFrontendInfo(`Use load("${file.name}") in the source to include this asset.`,'Sculta Studio');}}catch(e){this.error(e);}finally{event.target.value='';}},
  parts(){return Object.entries(this.doc?.result?.observation?.parts||{});},
  hasModel(){return !!this.doc?.result?.artifacts?.some(a=>a.format==='glb'&&!a.part);},
  metrics(){return this.doc?.result?.observation?.parts?.[this.selectedPart]||null;},
  pretty(value){return JSON.stringify(value,null,2);},
  cleanup(el){if(host!==el)return;++sequence;viewer?.dispose();viewer=null;host=null;urls.forEach(URL.revokeObjectURL);urls=[];},
});
