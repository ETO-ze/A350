/* Deterministic orbit shots of the CAD viewer, encoded directly into H.264.
   node movie.cjs --proof   writes review images only. */
const {chromium}=require('playwright'),{browserOptions}=require('./check.cjs'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),{spawn}=require('node:child_process'),{once}=require('node:events');
const proof=process.argv.includes('--proof'),out=path.resolve(__dirname,'../build/film');
fs.mkdirSync(out,{recursive:true});
const shots=[
 [0,570,'视觉定位','工作台基准 · 空腕姿态检查',[0,150,380,30,20,1270],[0,150,380,54,23,1270],true],
 [570,1810,'换装夹爪','空主盘移向左侧工具座',[0,145,180,56,28,814],[0,145,180,23,21,830]],
 [1810,2340,'接合 T1','沿工具轴插入 · 锁紧后试提',[-267,-60,145,-47,18,339],[-267,-60,143,-23,20,343]],
 [2340,3010,'接近托片','工具保持竖直 · 经过高位转运区',[0,137,188,-28,30,842],[0,138,182,-63,26,805]],
 [3010,3470,'托住提手','指钩伸入两侧凹槽 · 闭合后试提',[-56,217,48,-125,19,176],[-56,217,43,-153,14,155]],
 [3470,4350,'转运与放置','转至左侧料盘 · 先落座再张开',[0,144,185,-52,23,837],[0,148,184,-11,27,811]],
 [4350,4920,'归还夹爪','带空夹具返回左侧工位',[0,140,182,12,24,847],[0,130,182,32,24,830]],
 [4920,5480,'释放 T1','托板受支撑后解锁 · 沿原轴退出',[-267,-60,151,-16,16,364],[-267,-60,146,-39,24,372]],
 [5480,6590,'切换工位','空主盘绕开底座前往右侧', [0,141,177,26,33,895],[0,141,177,55,31,850]],
 [6590,7220,'接合 T2','快换主盘对接 · 双吸盘随腕移动',[257,-60,144,43,24,387],[257,-60,143,19,14,358]],
 [7220,7860,'接近试片','接近右侧上料盘',[0,140,187,28,28,842],[0,140,182,52,24,822]],
 [7860,8420,'双吸盘取料','保持试片平行 · 检查真空后试提',[55,239,47,129,20,168],[55,239,46,149,14,162]],
 [8420,9520,'放置试片','移至右侧料盘 · 托稳后破真空',[0,140,182,62,23,828],[0,140,182,35,30,807]],
 [9520,10360,'归还吸具','低速进入导向销 · 检查工具座',[0,155,152,15,25,835],[0,140,147,-15,22,850]],
 [10360,10896,'返回观察位','两套工具已归位 · 工件已分拣',[0,149,371,16,22,1290],[0,145,369,38,20,1290],true]
];
async function main(){
 const b=await chromium.launch(browserOptions),W=1600,H=900;
 let processVideo=null;
 try{
 const p=await b.newPage({viewport:{width:W,height:H}});
 await p.goto(pathToFileURL(path.resolve(__dirname,'A350.html')).href);
 await p.waitForFunction(()=>window.A350,undefined,{timeout:20000});
 if(proof){
  await p.evaluate(()=>{A350.clean();A350.view("cell");A350.photo(3500,[0,150,367,44,23,1360])});
  await p.screenshot({path:path.join(__dirname,'../docs/images/Studio.jpg'),type:'jpeg',quality:94});
  await p.evaluate(()=>A350.assembly(4));
  await p.screenshot({path:path.join(__dirname,'../docs/images/Exploded.jpg'),type:'jpeg',quality:94});
  await p.evaluate(()=>A350.cycle());
 }
 await p.evaluate(([W,H])=>{
   A350.clean();let screen=document.createElement('canvas');screen.width=W;screen.height=H;
   let ctx=screen.getContext('2d'),grad=ctx.createRadialGradient(.49*W,.45*H,0,W/2,H/2,W*.69);
   grad.addColorStop(0,'#f8fafb');grad.addColorStop(1,'#dce2e7');
   let last=null;
   const label=(t,x,y,sz,wt='normal',color='#172330',font='"Microsoft YaHei"')=>{
     ctx.fillStyle=color;ctx.font=wt+' '+sz+'px '+font;ctx.fillText(t,x,y)
   };
   window.film=({tick,n,view,title,detail,mast})=>{
     if(last!==mast){A350.view(mast?'cell':'home');last=mast}
     A350.photo(tick,view);
     let st=A350.state(),mono='"Cascadia Mono",Consolas';
     ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);ctx.drawImage(document.querySelector('#scene canvas'),0,0,W,H);
     ctx.fillStyle='#f9fbfcdb';ctx.beginPath();ctx.roundRect(24,21,429,196,17);ctx.fill();
     ctx.fillStyle='#ec692f';ctx.fillRect(49,48,9,29);
     label('A350',73,75,34,'bold','#182d3b','"Segoe UI"');
     label('P1    /    SIMULATION',180,73,17,500,'#597180',mono);
     label(title,49,147,43,700);
     label(detail,51,188,21,500,'#435b69');
     ctx.textAlign='right';label(('0'+(n+1)).slice(-2)+'  /  15',W-48,72,22,600,'#243d50',mono);
     label('3×  ·  运动仿真',W-48,105,18,500,'#627888');ctx.textAlign='left';
     const h=806;
     ctx.fillStyle='#162837';ctx.fillRect(0,h,W,H);
     ctx.fillStyle='#43525f';ctx.fillRect(0,h,W,4);ctx.fillStyle='#ef773f';ctx.fillRect(0,h,W*tick/10896,4);
     label((tick/100).toFixed(2)+' s',46,866,26,600,'#f5f8fa',mono);
     for(let j=0;j<6;j++){
       let x=266+j*216;
       label('J'+(j+1),x,863,18,400,'#9bb3c4',mono);
       label((st.q[j]>.001?'+':'')+st.q[j].toFixed(1)+'°',x+40,865,24,500,j===0?'#ff9a61':'#e2eaf0',mono)
     }
     return screen.toDataURL('image/jpeg',.96).split(',')[1]
   }
 },[W,H]);
 if(!proof){
  processVideo=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','pipe:0','-c:v','libx264','-threads','6','-pix_fmt','yuv420p','-crf','17','-preset','medium','-movflags','+faststart','-metadata','title=A350 / P1 • CAD motion study',path.join(__dirname,'A350-cycle.mp4')],{windowsHide:true,stdio:['pipe','ignore','inherit']});
 }
 for(let n=0;n<shots.length;n++){
  const [a,z,title,detail,src,dst,mast=false]=shots[n];
  let ticks=proof?[Math.round((a+z)/2)]:Array.from({length:Math.ceil((z-a)/10)},(_,i)=>a+i*10);
  if(!proof&&n===shots.length-1)ticks.push(10896,...Array(28).fill(10896));
  for(const tick of ticks){
   let u=(tick-a)/(z-a);u=u*u*(3-2*u);
   let view=src.map((v,i)=>v+(dst[i]-v)*u);
   if(view[5]>760){view[2]-=mast?54:23;view[5]*=mast?1.12:1.16}
   let encoded=await p.evaluate(args=>window.film(args),{tick,n,view,title,detail,mast});
   let bytes=Buffer.from(encoded,'base64');
   if(proof)fs.writeFileSync(path.join(out,n+'.jpg'),bytes);
   else if(!processVideo.stdin.write(bytes))await once(processVideo.stdin,'drain')
  }
  console.log(String(n+1).padStart(2,'0'),title);
 }
 if(processVideo){processVideo.stdin.end();const [code]=await once(processVideo,'close');if(code!==0)throw Error('ffmpeg '+code);processVideo=null}
 }finally{if(processVideo)processVideo.kill();await b.close()}
}
main().catch(e=>{console.error(String(e).slice(0,380));process.exitCode=1})
