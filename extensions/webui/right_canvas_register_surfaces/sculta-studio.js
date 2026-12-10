import {store} from '/plugins/sculta_studio/webui/studio-store.js';
export default function(surfaces){surfaces.registerSurface({id:'sculta',title:'Sculta Studio',icon:'deployed_code',image:'/plugins/sculta_studio/webui/thumbnail.webp',order:45,modalPath:'/plugins/sculta_studio/webui/main.html',async open(payload={}){await store.onOpen(payload);},async close(){}});}
