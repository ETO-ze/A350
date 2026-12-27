import * as T from "three";
const $=id=>document.getElementById(id),panel=$("scene"),actions=$("chapters"),rad=Math.PI/180;
const paths={go:"M7 4v16l13-8z",pause:"M6 4h4v16H6zm8 0h4v16h-4z",prev:"M5 5v14M19 5l-11 7 11 7z",next:"M19 5v14M5 5l11 7-11 7z",reset:"M3 11a9 9 0 1 1 2 7M3 5v6h6",trail:"M4 18c23 4 14-13 8-4-3 4-16-9 7-9M17 3l3 2-3 3",labels:"M4 4h16v12h-8l-5 4v-4H4zM8 8h8m-8 4h4",full:"M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"};
function icon(id,type=id){$(id).innerHTML='<svg viewBox="0 0 24 24" width="19" height="19" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" fill="'+(["go","pause"].includes(type)?"currentColor":"none")+'"><path d="'+paths[type]+'"/></svg>'}
for(let key of Object.keys(paths))if($(key))icon(key);
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),mt=()=>new T.Matrix4(),move=(x,y,z)=>mt().makeTranslation(x,y,z);
const rx=q=>mt().makeRotationX(q*rad),ry=q=>mt().makeRotationY(q*rad),rz=q=>mt().makeRotationZ(q*rad);
const mul=(...arr)=>arr.reduce((a,b)=>a.multiply(b),mt()),world=new T.Scene(),cam=new T.OrthographicCamera(-500,500,500,-500,1,6000);
const field=new T.Group(),extras=new T.Group(),tags=new T.Group(),trail=new T.Group();
world.add(field,extras,tags,trail);cam.up.set(0,0,1);trail.visible=tags.visible=false;
const human=["空主盘","T1 · 常闭夹具","T2 · 双吸盘"],jobs=["空载","托片","试片"],codes=["none","T1","T2"];
let data,render,cancel=false,anim=false,last=0,phase=0,current=-1,mode=0,parts=[],sections=[],batches=[],geos={},mats=new Map(),F={},row=[],tracks=[],selected=null,hovered=null;
let zoom=1,yaw=32,pitch=24,span=742,at=V(2,120,240),look="home",focus=null,width=0,height=0,markTime=0,distance=.48;
const Z=V(0,0,1),markPlane={};
const filters=[
 ["整机联接","按传动顺序拆分",()=>true],
 ["回转底座","回转支承与浮动联轴盘",p=>["01","10"].includes(p.stage)],
 ["肩部与上臂","固定环、隔套和承力梁",p=>["02","03"].includes(p.stage)],
 ["肘与前臂","肘轴与旋转轴接口",p=>["03","04"].includes(p.stage)||p.code=="A21"],
 ["腕部与末轴","J5、J6 及腕侧快换",p=>["05","06","07"].includes(p.stage)],
 ["快换接口","主盘、工具盘与立套",p=>p.stage=="07"||["A61","QC-T","M02","QDP","T11"].includes(p.code)&&p.g!="T2"],
 ["T1 · 托片夹具","常闭指与提手",p=>p.stage=="08"],
 ["T2 · 真空吸具","吸盘与可调支架",p=>p.stage=="09"],
 ["停放与感应","导入销及接近开关",p=>p.stage=="12"&&p.name.startsWith("T1")||p.code=="T11"],
 ["视觉支架","悬梁、环形灯和相机",p=>p.stage=="13"],
 ["底座外罩","透气槽和双侧安装耳",p=>["K01","K02","K03","B01"].includes(p.code)]];
function matrix(a){return mt().set(...a,0,0,0,1)}
function setWorld(m,A){m.matrixAutoUpdate=false;m.matrix.copy(A);m.matrixWorldNeedsUpdate=true}
function getmat(col,method,n){
 let key=col+method+n.substring(0,1);
 if(!mats.has(key)){
 const metal=method==="紧固件"?.59:method==="FDM"?.09:.32;
 const b=new T.MeshStandardMaterial({color:col,metalness:metal,roughness:method==="紧固件"?.36:.56});
 mats.set(key,b)}
 return mats.get(key)
}
function gradient(width=256,height=256){
 let e=document.createElement("canvas");e.width=width;e.height=height;return [e,e.getContext("2d")]
}
function texture(canvas){
 let map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;return map;
}
function badge(parent,txt,x,y,z,w,h,col="#23384a",bg="#ffffff",what=""){
 let [c,b]=gradient(452,96);b.fillStyle=bg;b.fillRect(0,0,452,96);
 b.fillStyle=col;b.font='bold 47px "Segoe UI", "Microsoft YaHei"';b.textBaseline="middle";b.textAlign="center";b.fillText(txt,226,47,420);
 let g=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:texture(c),transparent:true,side:T.DoubleSide,depthWrite:false}));
 parent.add(g);g.position.set(x,y,z);if(what==="front")g.rotation.x=Math.PI/2;return g
}
function sprite(n,pos){
 let [e,b]=gradient(510,120);b.fillStyle="#203140";b.beginPath();b.roundRect(8,4,494,98,19);b.fill();b.fillStyle="#f07c44";b.fillRect(35,33,11,38);b.fillStyle="#fff";b.font='500 44px "Microsoft YaHei"';b.textBaseline="middle";b.fillText(n,68,52,400);
 let m=new T.Sprite(new T.SpriteMaterial({map:texture(e),depthTest:false,depthWrite:false}));m.renderOrder=200;m.scale.set(126,29,1);
 m.position.set(...pos);tags.add(m);
}
function labeling(){
 for(const [k,xy]of Object.entries(data.marks)){
  const [e,b]=gradient(96,96),m=data.codes[k];b.fillStyle="white";b.fillRect(0,0,96,96);b.fillStyle="#10161b";
  m.forEach((v,i)=>{if(!v)b.fillRect((i%6)*16,Math.floor(i/6)*16,16,16)});
  let g=new T.Mesh(new T.PlaneGeometry(24,24),new T.MeshBasicMaterial({map:texture(e)}));g.position.set(...xy,.29);extras.add(g)
 }
 badge(extras,"A 3 5 0   /   P1",289,-128,.1,114,18,"#eef5fa","#2a4051");
 badge(extras,"T1   •   GRIP",-267,-102,.1,74,14,"#fff","#951524");
 badge(extras,"T2   •   VAC",267,-102,.1,74,14,"#fff","#795325");
 badge(extras,"01    OUT",-214,88,.1,70,14,"#324a60","#ffffff80");
 badge(extras,"02    OUT",214,88,.1,70,14,"#324a60","#ffffff80");
 sprite("T1   夹爪位",[-267,-70,193]);sprite("T2   吸具位",[267,-70,193]);
 sprite("相机    12 mm",[0,230,834]);sprite("托片输出",[-214,145,73]);sprite("试片输出",[214,145,73]);sprite("来料区",[0,266,64]);
 // Engraving and the limits of the working area.
 for(let [start,end,r,opacity]of [[-118,118,350,.64],[-114,114,347,.3]]){
  let pts=[];for(let i=start;i<=end;i++)pts.push(V(r*Math.sin(i*rad),r*Math.cos(i*rad),.12));
  let line=new T.Line(new T.BufferGeometry().setFromPoints(pts),new T.LineDashedMaterial({color:0xffffff,dashSize:7,gapSize:6,opacity,transparent:true}));line.computeLineDistances();extras.add(line)
 }
 let lastTrail=null,vs=[];
 function commit(){if(vs.length>1)trail.add(new T.Line(new T.BufferGeometry().setFromPoints(vs),new T.LineBasicMaterial({color:lastTrail==="T1"?0xf05613:lastTrail==="T2"?0x008a87:0x718ca6,transparent:true,opacity:.87})))}
 for(const [x,y,z,k]of data.trail){if(lastTrail!==k){commit();vs=[];lastTrail=k}vs.push(V(x,y,z))}
 commit();
}
function addEnvironment(){
 const ambient=new T.HemisphereLight(0xffffff,0xe1e7ef,1.32);
 ambient.position.set(0,0,1);world.add(ambient);
 let key=new T.DirectionalLight(0xfff9ee,2.34);key.position.set(-390,-490,1100);key.castShadow=true;
 key.shadow.mapSize.set(1536,1536);Object.assign(key.shadow.camera,{left:-630,right:650,top:785,bottom:-470,near:60,far:2300});
 key.shadow.normalBias=.42;key.shadow.bias=-.00028;key.shadow.radius=2.4;
 world.add(key);
 let rim=new T.DirectionalLight(0xeaf6ff,1.1);rim.position.set(660,480,650);world.add(rim);
 let fill=new T.DirectionalLight(0xf1f3fa,.37);fill.position.set(530,-810,100);world.add(fill);
 const [env,ctx]=gradient(768,384);let grad=ctx.createLinearGradient(0,0,0,384);
 grad.addColorStop(0,"#e8f1ff");grad.addColorStop(.34,"#c7d3e0");grad.addColorStop(.5,"#707882");grad.addColorStop(.57,"#d3e1ea");grad.addColorStop(1,"#fbfbff");ctx.fillStyle=grad;ctx.fillRect(0,0,768,384);ctx.fillStyle="white";ctx.fillRect(124,28,128,180);ctx.fillRect(490,44,32,180);
 let map=texture(env);map.mapping=T.EquirectangularReflectionMapping;world.environment=map;world.environmentIntensity=.58;
 let [e,b]=gradient(768,640);b.shadowOffsetX=4;b.shadowOffsetY=14;b.shadowBlur=30;b.shadowColor="#27354490";b.fillStyle="#131b23";b.beginPath();b.roundRect(104,110,560,420,20);b.fill();
 let plane=new T.Mesh(new T.PlaneGeometry(1097,914),new T.MeshBasicMaterial({map:texture(e),transparent:true,depthWrite:false}));
 plane.position.set(0,150,-86.4);extras.add(plane);
 const shadow=new T.Mesh(new T.PlaneGeometry(2500,2400),new T.ShadowMaterial({opacity:.09}));shadow.position.z=-86.8;shadow.receiveShadow=true;extras.add(shadow);
}
function geometry(){
 for(let [code,item]of Object.entries(data.parts)){
  const g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute(item.v.map(x=>x/1000),3));g.setIndex(item.i);g.computeVertexNormals();g.computeBoundingBox();geos[code]=g;delete item.v;delete item.i;
 }
 for(const [name,code,g,arr,stage] of data.objects){
  let p=data.parts[code],paint=p.color;

  let mat=getmat(paint,p.kind,code);
  let mesh=new T.Mesh(geos[code],mat);mesh.castShadow=mesh.receiveShadow=true;
  const model=matrix(arr),center=mesh.geometry.boundingBox.getCenter(V()).applyMatrix4(model);
  let record={name,code,g,stage,model,mesh,mat,center,extra:V()};
  mesh.userData.item=record;parts.push(record);field.add(mesh)
 }
}
const looms=[],ring=10,toolsigns=[];
function cables(){
 for(let [k,id,size,xyz]of [["loadT1",11,12,[-24,0,-21.954]],["loadT2",12,12,[0,15,.046]],...Object.entries(data.witness).map(([id,[x,y,z]])=>["0",id,12,[x,y,z+.015]])]){
  let [e,b]=gradient(128,128);b.fillStyle="#ffffff";b.fillRect(0,0,128,128);b.fillStyle="#10161b";
  data.codes[id].forEach((v,i)=>{if(!v)b.fillRect(16+(i%6)*16,16+Math.floor(i/6)*16,16,16)});
  let g=new T.Mesh(new T.PlaneGeometry(size*4/3,size*4/3),new T.MeshBasicMaterial({map:texture(e)}));
  toolsigns.push([k,g,move(...xyz)]);extras.add(g)
 }
 for(const [key,d]of Object.entries(data.wires)){
  const n=d.pts[0].length/3,g=new T.BufferGeometry(),idx=[];
  for(let i=0;i<n-1;i++)for(let j=0;j<ring;j++){
   let a=i*ring+j,b=i*ring+(j+1)%ring;idx.push(a,b,a+ring,b,b+ring,a+ring)
  }
  g.setIndex(idx);
  for(let k of ["position","normal"])g.setAttribute(k,new T.BufferAttribute(new Float32Array(n*ring*3),3));
  const mesh=new T.Mesh(g,getmat(d.color,"线束","W"));mesh.castShadow=mesh.receiveShadow=true;
  mesh.frustumCulled=false;extras.add(mesh);
  looms.push({key,mesh,d,n,p:Array.from({length:n},()=>V())})
 }
}
function bend(t){
 for(let [k,g,tr]of toolsigns)setWorld(g,mul(F[k],tr));
 for(let h of looms){
  const {key,mesh,d,n,p}=h;
  mesh.visible=key!=="V1"&&key!=="V2"||["cell","front"].includes(look);
  setWorld(mesh,F[d.g]);
  if(!mesh.visible||h.done&&d.pts.length===1)continue;
  let step=t/8,index=d.pts.length===1?0:Math.floor(step),u=step-Math.floor(step),a=d.pts[index],b=d.pts[index+1]||a;
  for(let i=0;i<n;i++)for(let l=0;l<3;l++){let j=i*3+l;p[i].setComponent(l,(a[j]+(b[j]-a[j])*u)/100)}
  let attrs=mesh.geometry.attributes,dir=V(),v=V(),w=V(),nn=V(),pt=V();
  for(let i=0;i<n;i++){
   dir.subVectors(p[Math.min(i+1,n-1)],p[Math.max(i-1,0)]).normalize();
   if(i===0)v.copy(Math.abs(dir.z)<.8?Z:V(1,0,0));
   v.addScaledVector(dir,-v.dot(dir)).normalize();w.crossVectors(dir,v);
   for(let j=0;j<ring;j++){
    let phi=j*2*Math.PI/ring;
    nn.copy(v).multiplyScalar(Math.cos(phi)).addScaledVector(w,Math.sin(phi));
    pt.copy(p[i]).addScaledVector(nn,d.r);
    attrs.position.setXYZ(i*ring+j,pt.x,pt.y,pt.z);attrs.normal.setXYZ(i*ring+j,nn.x,nn.y,nn.z)
   }
  }
  attrs.normal.needsUpdate=attrs.position.needsUpdate=true;h.done=true
 }
}
function derive(s){
 const [a,b,c,d,e,f,k,held,placed,jaw,bits,gap1,gap2]=s;
 const [H,L,P]=data.joints;
 let A={"0":mt(),"1":rz(-a)};
 A[2]=mul(A[1],move(0,0,H),rx(b));A[3]=mul(A[2],move(0,L,0),rx(c));
 A[4]=mul(A[3],ry(d));A[5]=mul(A[4],move(0,P,0),rx(e));A[6]=mul(A[5],ry(f));
 for(let h of [1,2]){
  let key=codes[h],[x,y,z]=data.docks[key];
  A[key]=k===h?A[6]:mul(move(x,y,z+(h===1?gap1:gap2)),rx(-90));
  A["load"+key]=held===h?mul(A[6],move(0,data.tcp[key],0),rx(90)):move(...(placed>=h?data.drop:data.pick)[key]);
 }
 A.L=mul(A.T1,move(-jaw,0,0));A.R=mul(A.T1,move(jaw,0,0));return A;
}
function exploded(p){
 if(mode!==1||distance===0)return V();
 let c=p.center.clone().applyMatrix4(F[p.g]),g=p.g,k=p.code;
 let vec=c.clone().sub(focus||at);
 if(current===0){
  if(g==="0")vec.multiplyScalar(.16);
  else vec.multiplyScalar(.64);
 }else vec.multiplyScalar(.92);
 let m=data.parts[k];
 if(m.kind==="紧固件"||k==="QS14")vec.add(V(0,0,1).transformDirection(mul(F[g],p.model)).multiplyScalar(current===0?36:59));
 else if(m.kind==="外购")vec.multiplyScalar(1.08);
 return vec.multiplyScalar(distance)
}
function fmt(x){
 return String(Math.floor(x/6000)).padStart(2,"0")+":"+String(Math.floor(x/100)%60).padStart(2,"0")+"."+String(Math.floor(x)%100).padStart(2,"0")
}
function setFrame(tick){
 phase=Math.max(0,Math.min(data.timing,tick));let frame=data.samples[Math.round(phase)];row=frame;F=derive(frame);if(!mode)bend(Math.round(phase));
 for(let p of parts){if(!p.mesh.visible)continue;let mat=mul(F[p.g],p.model);if(mode===1)mat.premultiply(move(...exploded(p).toArray()));setWorld(p.mesh,mat)}
 if(!mode){
  let cur=sections.findLastIndex(s=>s.start<=phase);
  if(cur!==current){current=cur;selectCurrent()}
  $("scrub").value=phase;$("played").style.width=(phase*100/data.timing)+"%";$("clock").textContent=fmt(phase);
  $("stageSub").innerHTML=human[row[6]]+"<b> &nbsp;/&nbsp; </b>"+jobs[row[7]];
  let tcp=V(0,data.tcp[codes[row[6]]],0).applyMatrix4(F[6]);$("xyz").textContent="TCP  "+tcp.toArray().map(n=>n.toFixed(1)).join("   ")+" mm";
  for(let i=0;i<6;i++){
   const [a,b]=data.limits[i],n=row[i],t=(n-a)/(b-a)*100,z=Math.max(0,Math.min(100,-a/(b-a)*100));
   const g=$("j"+i),fill=g.querySelector("i");fill.style.left=Math.min(z,t)+"%";fill.style.width=Math.abs(t-z)+"%";
   g.querySelector(".deg").textContent=(n>0?"+":"")+n.toFixed(1)+"°"
  }
 }
}
function resize(){
 let w=panel.clientWidth,h=panel.clientHeight;
 if(w!==width||h!==height){width=w;height=h;render.setSize(w,h,false)}
}
function cameraAt(x,y,z,az,el,heightMm){
 const scale=heightMm/zoom,aspect=width/height;
 cam.top=scale/2;cam.bottom=-cam.top;cam.right=cam.top*aspect;cam.left=-cam.right;
 const a=az*rad,b=el*rad;
 let direction=V(Math.sin(a)*Math.cos(b),-Math.cos(a)*Math.cos(b),Math.sin(b));
 cam.position.set(x,y,z).addScaledVector(direction,2500);cam.lookAt(x,y,z);cam.updateProjectionMatrix();
}
function renderScene(custom){
 resize();
 let point=at.clone(),h=span;
 if(!mode&&look==="wrist"){
  point=V(0,data.tcp[codes[row[6]]]*.72,0).applyMatrix4(F[6]);h=Math.max(355,370*height/width)
 }else if(!mode&&look==="home"){h=Math.max(765,1088*height/width)}
 else if(!mode&&look==="cell"){h=Math.max(1160,1090*height/width)}
 else if(!mode&&look==="front"){h=Math.max(970,996*height/width)}
 else if(!mode&&look==="top"){h=Math.max(776,1060*height/width)}
 if(custom)cameraAt(...custom);else cameraAt(...point.toArray(),yaw,pitch,h);
 render.render(world,cam)
}
function update(t=phase){
 setFrame(t);renderScene()
}
function view(k){
 look=k;zoom=1;
 let angles={home:[59,24],cell:[48,22],front:[0,0],top:[0,89.97],wrist:[38,16]}[k];
 [yaw,pitch]=angles;
 if(!mode){
   at=k==="home"?V(0,150,169):k==="cell"?V(0,150,335):k==="top"?V(0,150,0):V(0,127,395);
   for(let p of parts)p.mesh.visible=p.stage!=="13"||["cell","front"].includes(k);
   tags.children[2].visible=["cell","front"].includes(k);setFrame(phase);
 }
 document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("active",b.dataset.view===k));
 renderScene()
}
function list(){
 let all=mode?filters.map((f,i)=>[f[0],String(parts.filter(p=>i?f[2](p):true).length)+" 件"]):sections.map(x=>[x.section,fmt(x.start).slice(0,7)]);
 actions.replaceChildren();
 $("chapterName").textContent=mode?"分组查看":"任务步骤";
 $("chapterMeta").textContent=mode?parts.length+" INSTANCES":data.stages.length+" SEGMENTS";
 all.forEach(([name,u],i)=>{
  let b=document.createElement("button");b.className="chapter";b.innerHTML='<small>'+String(i+1).padStart(2,"0")+'</small><b>'+name+'</b><time>'+u+'</time>';
  b.onclick=()=>jump(i);actions.append(b)
 });
}
function clearSelection(){if(selected)selected.mesh.material=selected.mat;selected=null;$("note").classList.remove("show")}
function selectCurrent(){
 for(const [i,b]of [...actions.children].entries())b.classList.toggle("active",i===current);
 let y=actions.children[current];
 if(y&&(y.offsetTop-actions.scrollTop>actions.offsetTop+actions.clientHeight-35||y.offsetTop<actions.scrollTop+actions.offsetTop))actions.scrollTop=y.offsetTop-actions.offsetTop-16;
 $("index").textContent=(mode?"ASSEMBLY":"SEQUENCE")+"   /   "+String(current+1).padStart(2,"0")+" — "+String(actions.children.length).padStart(2,"0");
 $("stage").textContent=mode?filters[current][0]:sections[current].section;
 if(mode)$("stageSub").textContent=filters[current][1]
}
function assembly(i){
 pause();clearSelection();mode=1;current=i;
 document.body.classList.add("assembly");$("playTab").classList.remove("active");$("partsTab").classList.add("active");
 $("scrub").disabled=true;$("speed").disabled=true;$("clock").textContent="CAD";$("xyz").textContent="P1 / mm";
 trail.visible=extras.visible=tags.visible=false;list();selectCurrent();
 // Inspect tool assemblies at their own dock, away from the arm.
 const chosen=i===8?0:i===5?3329:i===9?0:3500;
 for(const p of parts)p.mesh.visible=filters[i][2](p);
 distance=0;setFrame(chosen);field.updateMatrixWorld(true);
 const bb=new T.Box3();for(const p of parts)if(p.mesh.visible)bb.expandByObject(p.mesh);focus=bb.getCenter(V());at=focus.clone();distance=+$("explode").value/100;
 const size=bb.getSize(V());span=Math.max(100,size.length()*(i===9?1.75:1.62))*Math.max(1,height/width);
 zoom=1;yaw=i<=4?62:28;pitch=23;look="home";if(i===0){yaw=32;span=Math.max(1190,1370*height/width)}
 for(let b of document.querySelectorAll("[data-view]"))b.classList.toggle("active",b.dataset.view==="home");
 update(chosen)
}
function cycle(start=0){
 pause();clearSelection();mode=0;current=-1;document.body.classList.remove("assembly");$("playTab").classList.add("active");$("partsTab").classList.remove("active");$("scrub").disabled=false;$("speed").disabled=false;
 for(const p of parts)p.mesh.visible=true;
 extras.visible=true;tags.visible=$("labels").classList.contains("on");trail.visible=$("trail").classList.contains("on");
 list();update(start);view("home")
}
function jump(i){
 pause();clearSelection();if(i<0)i=0;
 if(mode){assembly(Math.min(i,filters.length-1));return}
 update(i>=sections.length?data.timing:sections[i].start)
}
function loop(now){
 if(!anim)return;
 let dt=Math.min((now-last)/1000,.35);last=now;
 if(!document.hidden)update(phase+dt*(+$("speed").value)*100);
 if(phase>=data.timing){pause()}else requestAnimationFrame(loop)
}
function pause(){anim=false;icon("go");$("go").setAttribute("aria-pressed","false")}
function play(){
 if(mode)cycle();if(anim){pause();return}
 clearSelection();if(phase>=data.timing)update(0);last=performance.now();anim=true;icon("go","pause");$("go").setAttribute("aria-pressed","true");requestAnimationFrame(loop)
}
function pick(e){
 let c=render.domElement.getBoundingClientRect(),pointer=new T.Vector2((e.clientX-c.left)/c.width*2-1,1-(e.clientY-c.top)/c.height*2);
 let ray=new T.Raycaster();ray.setFromCamera(pointer,cam);let hit=ray.intersectObjects(parts.filter(x=>x.mesh.visible).map(x=>x.mesh),false)[0];
 clearSelection();if(!hit)return;pause();
 let u=hit.object.userData.item,d=data.parts[u.code];selected=u;
 let hi=u.mat.clone();hi.emissive.setHex(0xf4692d);hi.emissiveIntensity=.50;u.mesh.material=hi;
 $("noteHead").textContent=u.name+"   ·   "+d.title;
 $("noteBody").textContent=d.kind+"  /  "+d.stock+"  /  "+(1000*d.kg).toFixed(1)+" g    "+d.note;
 $("note").classList.add("show");renderScene()
}
function events(){
 $("scrub").max=data.timing;$("end").textContent=fmt(data.timing);
 for(let i=0;i<6;i++){
  const [a,b]=data.limits[i];
  $("jointList").insertAdjacentHTML("beforeend",'<div class="joint" id="j'+i+'"><b>J'+(i+1)+'</b><span class="bar" style="--zero:'+Math.min(100,Math.max(0,-a*100/(b-a)))+'%"><i></i></span><span class="deg"></span></div>');
 }
 for(let s of data.stages){
  if(!sections.length||s.section!==sections.at(-1).section)sections.push(s)
 }
 for(let s of sections.slice(1))$("ticks").insertAdjacentHTML("beforeend",'<i style="left:'+s.start/data.timing*100+'%"></i>');
 $("go").onclick=play;$("playTab").onclick=()=>cycle();$("partsTab").onclick=()=>assembly(0);$("prev").onclick=()=>jump(current-1);$("next").onclick=()=>jump(current+1);
 $("explode").oninput=e=>{distance=+e.target.value/100;$("explValue").textContent=e.target.value+"%";update()};
 $("scrub").oninput=e=>{pause();clearSelection();update(+e.target.value)};
 document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>view(b.dataset.view));
 $("reset").onclick=()=>mode?assembly(current):view("home");
 $("full").onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
 $("trail").onclick=()=>{if(mode)return;trail.visible=$("trail").classList.toggle("on");renderScene()};
 $("labels").onclick=()=>{if(mode)return;tags.visible=$("labels").classList.toggle("on");renderScene()};
 $("deselect").onclick=()=>{clearSelection();renderScene()};
 const c=render.domElement;let positions=new Map(),dragged=false;
 c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);positions.set(e.pointerId,[e.clientX,e.clientY]);dragged=false};
 c.onpointermove=e=>{
  if(!positions.has(e.pointerId))return;
  let [u,v]=positions.get(e.pointerId),x=e.clientX,y=e.clientY;
  if(positions.size>1){
   let [u2,v2]=[...positions.entries()].find(t=>t[0]!==e.pointerId)[1];
   zoom=Math.max(.48,Math.min(7,zoom*Math.hypot(x-u2,y-v2)/Math.max(1,Math.hypot(u-u2,v-v2))));dragged=true;
  }else if(Math.abs(x-u)+Math.abs(y-v)>1||dragged){
   if(e.buttons===2||e.shiftKey){
    at.addScaledVector(V(1,0,0).applyQuaternion(cam.quaternion),(u-x)*(cam.right-cam.left)/width);at.addScaledVector(V(0,1,0).applyQuaternion(cam.quaternion),(y-v)*(cam.top-cam.bottom)/height)
   }else{yaw-=(x-u)*.36;pitch=Math.max(-48,Math.min(89.97,pitch+(y-v)*.30))}
   dragged=true;
  }
  positions.set(e.pointerId,[x,y]);if(dragged)renderScene()
 };
 c.oncontextmenu=e=>e.preventDefault();c.onpointercancel=e=>positions.delete(e.pointerId);
 c.onpointerup=e=>{positions.delete(e.pointerId);if(!dragged&&positions.size===0){pick(e);renderScene()}};
 c.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(.45,Math.min(7,zoom*Math.exp(-e.deltaY*.00115)));renderScene()},{passive:false});
 window.addEventListener("keydown",e=>{if(e.target.tagName==="SELECT"||e.target.tagName==="INPUT")return;
  if(e.key===" "){e.preventDefault();play()}else if(e.key==="ArrowRight")jump(current+1);else if(e.key==="ArrowLeft")jump(current-1);else if(e.key==="Escape"){clearSelection();renderScene()}});
 new ResizeObserver(()=>renderScene()).observe(panel)
}
async function boot(){
 let packed=Uint8Array.from(atob($("dataset").textContent.trim()),c=>c.charCodeAt(0));
 const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream("gzip"));
 data=await new Response(stream).json();
 render=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:"high-performance",preserveDrawingBuffer:true});
 render.setPixelRatio(Math.min(2,window.devicePixelRatio||1));render.shadowMap.enabled=true;render.shadowMap.type=T.PCFShadowMap;
 render.outputColorSpace=T.SRGBColorSpace;render.toneMapping=T.ACESFilmicToneMapping;render.toneMappingExposure=.98;
 panel.prepend(render.domElement);addEnvironment();geometry();cables();labeling();events();$("hint").hidden=true;
 const seek=+(new URL(location.href).searchParams.get("tick")||8370);
 cycle(seek);window.A350={seek:t=>{pause();update(t)},assembly,cycle,view,pause,sections,
 state:()=>({tick:Math.round(phase),parts:parts.length,leads:looms.length,mode,visible:parts.filter(x=>x.mesh.visible).length,name:$("stage").textContent,q:row.slice(0,6),pos:V(0,data.tcp[codes[row[6]]],0).applyMatrix4(F[6]).toArray(),playing:anim}),
 clean:(enabled=true)=>{document.body.classList.toggle("clean",enabled);resize();renderScene()},
 photo:(t,how,shadow=true)=>{pause();zoom=1;clearSelection();render.shadowMap.enabled=shadow;setFrame(t);renderScene(how)},
 film:(t,how)=>{setFrame(t);renderScene(how);return render.domElement.toDataURL("image/jpeg",.94).split(",")[1]}}
}
boot().catch(e=>{$("hint").hidden=false;$("hint").textContent="无法加载三维图。请用开启 WebGL 2 的新版 Chrome 或 Edge 打开，或查看同目录的演示视频。";console.error(e)})
