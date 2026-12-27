import * as T from './package/build/three.module.js'
import scene from './scene.json'
const $=s=>document.getElementById(s), P=scene.poses, s=new T.Scene(), panel=$('scene'),v=a=>new T.Vector3(...a),Z=v([0,0,1]),target=v([0,132,279]),camera=new T.OrthographicCamera(-500,500,500,-500,1,4700)
camera.up.copy(Z)
let r,hero=true,mode=0,yaw=-.63,elev=.503,scale=1,shapes=[],materials=new Map(),parts=new Map(),items=[],axis={},arm=new T.Group(),stage=new T.Group()
let line
function build(entries,layer){
 for (const [name,t,c,pos,d,x,z] of entries){
  let key=t+d.join(' ')
  if(!parts.has(key)){
   let f=t==='b'?new T.BoxGeometry(...d):new T.CylinderGeometry(d[0],d[0],d[1],48,1,false)
   if(t==='c') f.rotateX(Math.PI/2)
   parts.set(key,f)
  }
  let material=materials.get(c)
  if(!material){material=new T.MeshStandardMaterial({color:'#'+c,metalness:.08,roughness:.66});materials.set(c,material)}
  const m=new T.Mesh(parts.get(key),material)
  m.setRotationFromMatrix(new T.Matrix4().makeBasis(v(x),v(z).cross(v(x)).normalize(),v(z)))
  m.position.copy(v(pos));m.name=name;m.castShadow=true;m.receiveShadow=true;layer.add(m)
 }
}
function start(){
 r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
 r.setPixelRatio(Math.min(devicePixelRatio,2));panel.prepend(r.domElement)
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap
 s.add(new T.HemisphereLight(0xf1faff,0xcadce0,1.65))
 let l=new T.DirectionalLight(0xfff7ee,2.0);l.position.set(-560,-400,1240);l.castShadow=true;l.shadow.mapSize.set(2048,2048)
 Object.assign(l.shadow.camera,{left:-740,right:740,top:880,bottom:-720,near:10,far:3000});l.shadow.normalBias=.35;l.shadow.bias=-.0001;s.add(l)
 l=new T.DirectionalLight(0xeaf8ff,1.35);l.position.set(350,600,800);s.add(l)
 s.add(arm,stage);build(scene.fixed,stage)
 const pts=[]
 for(let t=-120;t<=120;t+=1){const h=t*Math.PI/180;pts.push(v([350*Math.sin(h),350*Math.cos(h),2]))}
 line=new T.Line(new T.BufferGeometry().setFromPoints(pts),new T.LineDashedMaterial({color:0x087b78,dashSize:9,gapSize:6}));line.computeLineDistances();s.add(line)
 resize()
}
function resize(){if(!r)return;let w=panel.clientWidth,h=panel.clientHeight;r.setSize(w,h);draw()}
function draw(){
 if(!r)return
 const aspect=panel.clientWidth/panel.clientHeight
 const span= Math.max(960,1230/aspect)/scale
 camera.left=-span*aspect/2;camera.right=-camera.left;camera.top=span/2;camera.bottom=-camera.top
 camera.position.copy(target).addScaledVector(v([Math.sin(yaw)*Math.cos(elev),-Math.cos(yaw)*Math.cos(elev),Math.sin(elev)]),1900)
 camera.lookAt(target);camera.updateProjectionMatrix();r.render(s,camera);legends()
}
function focus(n){
 mode=n;let po=P[n];if(r && scale>1.55)target.copy(v(po.joints[4])).addScaledVector(Z,-71)
 arm.clear();if(r){build(po.pieces,arm);draw()}
 $('pose').textContent=po.desc
 $('tool').textContent=po.t==='pinch'?'T1   平行夹爪':'T2   双吸盘'
 $('xyz').innerHTML=['X','Y','Z'].map((s,i)=>'<div><small>'+s+'</small><strong>'+po.tcp[i]+'</strong></div>').join('')
 $('angles').innerHTML=po.q.map((val,j)=>'<div><small>J'+(j+1)+'</small><b>'+val.toFixed(1)+'°</b></div>').join('')
 $('range').textContent=Math.hypot(po.tcp[0],po.tcp[1]).toFixed(1)+' mm'
 $('tip').textContent=['夹住托片两侧的夹持耳。板上元件留在夹爪内侧。','TCP 抬至 110 mm 的周转示例。移动前仍需核对整条轨迹。','左盘用于合格件。落位后先确认物料受托，再开爪。','左座承托 T1，先确认落座，再请求解锁。','右座承托 T2。核对工具 ID、锁止和气密后再抬离。','只吸取平整、密封、已核实表面的轻件。','右盘可用于另一料号。无法识别的工件原地保留并提示。','工具退出上方拍摄区，等振动衰减后采图。','外缘半径 350 mm，腕心至肩心 370 mm，距完全伸直剩 30 mm。'][n]
 document.querySelectorAll('.p').forEach((b,j)=>{b.classList.toggle('selected',j===n);b.setAttribute('aria-pressed',j===n)})
 $('dot').setAttribute('cx',po.tcp[0]);$('dot').setAttribute('cy',-po.tcp[1])
 $('reach').setAttribute('x2',po.tcp[0]);$('reach').setAttribute('y2',-po.tcp[1])
 if(!r)$('fallback').src='views/'+n+'.jpg'
}
$('choices').innerHTML=P.map((po,i)=>'<button class="p" type="button" aria-label="'+po.desc+'">'+po.title+'</button>').join('')
document.querySelectorAll('.p').forEach((b,i)=>b.onclick=()=>focus(i))
function switchView(i){
 let v0=[[-1.21,.48,.9,[0,128,283]],[0,1.5706,1.30,[0,147,0]],[Math.PI/2,.03,1.09,[0,130,345]],[1.40,.36,2.65,[P[mode].tcp[0],P[mode].tcp[1],P[mode].tcp[2]+106]]][i]
 yaw=v0[0];elev=v0[1];scale=v0[2];target.copy(v(v0[3]));draw()
}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>switchView(Number(b.dataset.view)))
function zoom(f){scale=T.MathUtils.clamp(scale*f,.65,3.8);draw()}
$('plus').onclick=()=>zoom(1.24);$('minus').onclick=()=>zoom(.805)
let hold=null
panel.addEventListener('pointerdown',e=>{if(e.target.tagName!=='CANVAS')return;panel.setPointerCapture(e.pointerId);hold=[e.clientX,e.clientY]})
panel.addEventListener('pointermove',e=>{if(!hold)return;yaw-=(e.clientX-hold[0])*.009;elev=T.MathUtils.clamp(elev+(e.clientY-hold[1])*.008,.02,1.5706);hold=[e.clientX,e.clientY];draw()})
for(let ev of ['pointerup','pointercancel','lostpointercapture'])panel.addEventListener(ev,()=>{hold=null})
panel.addEventListener('wheel',e=>{if(!e.ctrlKey&&!e.shiftKey)return;e.preventDefault();zoom(e.deltaY<0?1.1:.91)},{passive:false})
function solve(){
 const payload=Number($('mass').value),tool=Number($('weight').value)
 $('load').textContent=payload+' g';$('wt').textContent=tool+' g'
 let q=[[.30,105],[.621,210],[.23,305],[.31,320],[.31,400],[.243,466],[.13,430],[tool/1000,534],[payload/1000,580],[.1,300]]
 $('torques').innerHTML=[0,210,400].map((r,j)=>{let m=q.reduce((a,[w,d])=>a+9.81*w*Math.max(d-r,0)/1000,0)
 return '<div><small>'+['J2 肩','J3 肘','J5 腕'][j]+'</small><b>'+m.toFixed(2)+'</b> N·m</div>'}).join('')
 $('flag').textContent=payload>300||tool>280?'已超出概念质量预算，仅作敏感性分析。':'全伸水平假设，独立于上方姿态。未计冲击、加速和摩擦。'
}
$('mass').oninput=solve;$('weight').oninput=solve;solve()
try{start();switchView(0);addEventListener('resize',resize);new ResizeObserver(resize).observe(panel)}catch(err){console.warn('3D fallback',String(err));r=null;panel.classList.add('offline');$('fallback').hidden=false;$('hint').textContent='当前使用静态视图，仍可切换工位'}
focus(0);window.readyArm=true


function legends(){
 const svg=$('legend'),w=panel.clientWidth,h=panel.clientHeight
 svg.innerHTML=''
 if(w<800||scale>1.06||Math.abs(yaw+1.21)>.005||Math.abs(elev-.48)>.005)return
 let data=[
 ['俯视相机','320 × 240 mm 视野',[0,230,663],0,.19],
 ['S2 控制器','独立的逻辑供电',[272,358,78],0,.45],
 ['待分拣托盘','坐标标定区',[-98,262,13],0,.70],
 ['J3　肘部','RS06 / 俯仰',P[mode].joints[2],1,.26],
 ['J2　肩部','RS03 / 俯仰',P[mode].joints[1],1,.55],
 ['T1　工具座','夹爪自动对接',[-250,-55,102],1,.81]]
 let str=''
 for(let [title,sub,point,l,f]of data){
  let a=v(point).project(camera),x=(1+a.x)*w/2,y=(1-a.y)*h/2,b=l?w-151:151,c=l?w-138:28,k=h*f
  if(l&&x>b||!l&&x<b)continue
  str+='<path d="M'+x+','+y+' L'+(l?b-22:b+22)+','+k+' L'+b+','+k+'" fill="none" stroke="#588089" stroke-width="1"/><circle r="3.6" cx="'+x+'" cy="'+y+'" stroke="white" fill="#008479"/><text x="'+c+'" y="'+(k-4)+'" fill="#153746" style="font:600 13px Microsoft YaHei,sans-serif">'+title+'</text><text x="'+c+'" y="'+(k+16)+'" fill="#527481" style="font:12px Microsoft YaHei,sans-serif">'+sub+'</text>'
 }
 svg.innerHTML=str
}
