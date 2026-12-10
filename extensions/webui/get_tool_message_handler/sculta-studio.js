import {drawProcessStep,cleanStepTitle} from '/js/messages.js';
import {open as openSurface} from '/js/surfaces.js';
const seen=new Set();
export default function(context){if(context.tool_name!=='sculta')return;context.handler=async log=>{
  const step=drawProcessStep({id:log.id,title:cleanStepTitle(log.heading),code:'3D',content:log.content,kvps:log.kvps,log});
  const result=log.kvps?.sculta_result;
  step.element.querySelector('[data-sculta-open]')?.remove();
  if(result?.document_id&&result.revision){const button=document.createElement('button');button.type='button';button.dataset.scultaOpen='';button.textContent='Open in Sculta Studio';button.className='button';button.addEventListener('click',()=>openSurface('sculta',result));step.element.appendChild(button);
    const age=Date.now()-Number(result.completed_at)*1000;
    if(!seen.has(log.id)&&age>=0&&age<15000&&result.context_id===globalThis.getContext?.()&&result.auto_open!==false){seen.add(log.id);if(seen.size>200)seen.delete(seen.values().next().value);queueMicrotask(()=>openSurface('sculta',result));}}
  return step;
};}
