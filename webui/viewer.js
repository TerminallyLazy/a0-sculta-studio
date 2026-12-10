import * as THREE from './vendor/three.module.js';
import {OrbitControls} from './vendor/OrbitControls.js';
import {GLTFLoader} from './vendor/GLTFLoader.js';

export class ModelViewer {
  constructor(element,onSelect) {
    this.element=element; this.onSelect=onSelect;
    this.scene=new THREE.Scene();
    this.scene.background=new THREE.Color('#111820');
    this.camera=new THREE.PerspectiveCamera(42,1,.00001,10000);
    this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});
    this.renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    this.renderer.outputColorSpace=THREE.SRGBColorSpace;
    this.renderer.toneMapping=THREE.ACESFilmicToneMapping;
    element.replaceChildren(this.renderer.domElement);
    this.controls=new OrbitControls(this.camera,this.renderer.domElement);
    this.controls.addEventListener('change',()=>this.render());
    this.scene.add(new THREE.HemisphereLight(0xd7eaff,0x494139,3));
    const light=new THREE.DirectionalLight(0xffffff,4);light.position.set(3,5,4);this.scene.add(light);
    const fill=new THREE.DirectionalLight(0x80b6ff,2);fill.position.set(-3,2,-4);this.scene.add(fill);
    this.resize=new ResizeObserver(()=>{const r=element.getBoundingClientRect();if(r.width&&r.height){this.renderer.setSize(r.width,r.height);this.camera.aspect=r.width/r.height;this.camera.updateProjectionMatrix();this.render();}});
    this.resize.observe(element);
    this.pointer=e=>{this.start=[e.clientX,e.clientY];};
    this.pick=e=>{if(!this.model||!this.start||Math.hypot(e.clientX-this.start[0],e.clientY-this.start[1])>5)return;const rect=element.getBoundingClientRect();const ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),this.camera);const hit=ray.intersectObject(this.model,true).find(h=>h.object.visible);if(hit){let obj=hit.object;while(obj.parent&&obj.parent!==this.model&&!obj.name)obj=obj.parent;this.onSelect(obj.name);}};
    this.renderer.domElement.addEventListener('pointerdown',this.pointer);
    this.renderer.domElement.addEventListener('pointerup',this.pick);
  }
  async load(bytes) {
    const generation=this.loadGeneration=(this.loadGeneration||0)+1;
    // Only self-contained engine GLBs. Do not allow a model to fetch external resources.
    const manager=new THREE.LoadingManager();manager.setURLModifier(url=>{if(url.startsWith('blob:')||url.startsWith('data:'))return url;throw Error('External model resources are disabled');});
    const gltf=await new GLTFLoader(manager).parseAsync(bytes,'');
    if(this.disposed||generation!==this.loadGeneration){this.release(gltf.scene);return;}
    this.clear();this.model=gltf.scene;this.scene.add(this.model);
    this.box=new THREE.Box3().setFromObject(this.model);this.center=this.box.getCenter(new THREE.Vector3());
    this.radius=Math.max(this.box.getSize(new THREE.Vector3()).length(),.001);
    this.grid=new THREE.GridHelper(this.radius*2,20,0x52616e,0x28343f);this.grid.position.set(this.center.x,this.box.min.y-.0001,this.center.z);this.scene.add(this.grid);
    this.axes=new THREE.AxesHelper(this.radius*.25);this.axes.position.copy(this.box.min);this.scene.add(this.axes);
    this.fit();
  }
  render(){if(!this.disposed)this.renderer.render(this.scene,this.camera);}
  fit(view='iso') {
    if(!this.model)return;
    const vectors={iso:[1,.8,1],front:[0,0,1],back:[0,0,-1],right:[1,0,0],left:[-1,0,0],top:[0,1,.0001]};
    const vertical=THREE.MathUtils.degToRad(this.camera.fov)/2;
    const horizontal=Math.atan(Math.tan(vertical)*this.camera.aspect);
    const distance=(this.radius/2)/Math.sin(Math.min(vertical,horizontal))*1.15;
    this.camera.position.copy(this.center).add(new THREE.Vector3(...(vectors[view]||vectors.iso)).normalize().multiplyScalar(distance));
    this.camera.near=this.radius/10000;this.camera.far=this.radius*100;this.camera.updateProjectionMatrix();this.controls.target.copy(this.center);this.controls.update();this.render();
  }
  select(name){this.model?.traverse(o=>{if(o.isMesh&&o.material){for(const m of Array.isArray(o.material)?o.material:[o.material])if(m.emissive)m.emissive.set(o.name===name?0x183d46:0x000000);}});this.render();}
  wireframe(value){this.model?.traverse(o=>{if(o.isMesh)for(const m of Array.isArray(o.material)?o.material:[o.material])m.wireframe=value;});this.render();}
  isolate(name){this.model?.traverse(o=>{if(o.isMesh)o.visible=!name||o.name===name;});this.render();}
  hide(name){this.model?.traverse(o=>{if(o.isMesh&&o.name===name)o.visible=false;});this.render();}
  release(item){item.traverse(o=>{o.geometry?.dispose();if(o.material)for(const m of Array.isArray(o.material)?o.material:[o.material])m.dispose();});}
  clear(){this.loadGeneration=(this.loadGeneration||0)+1;for(const item of [this.model,this.grid,this.axes]){if(!item)continue;this.scene.remove(item);this.release(item);}this.model=null;this.grid=null;this.axes=null;}
  dispose(){this.disposed=true;this.resize.disconnect();this.controls.dispose();this.renderer.domElement.removeEventListener('pointerdown',this.pointer);this.renderer.domElement.removeEventListener('pointerup',this.pick);this.clear();this.renderer.dispose();this.element.replaceChildren();}
}
