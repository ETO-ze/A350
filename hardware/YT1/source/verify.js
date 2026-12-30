const args=__CLI__.args;
function ok(v,n){if(!v)throw new Error(n)}
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const tidy=o=>JSON.parse(JSON.stringify(o));
ok(args.path.endsWith('/A350-YT1/A350-YT1.eprj3')&&args.path.includes('/tests/')&&['read','preview','final','export'].includes(args.mode),'independent development file');
ok(await eda.dmt_Project.waitForReady(args.path,30000),'load');
const pr=await eda.dmt_Project.getCurrentProjectInfo(),boards=await eda.dmt_Board.getAllBoardsInfo();
ok(pr?.uuid&&boards.length===1&&boards[0].uuid===args.board&&boards[0].schematic?.uuid===args.sch&&boards[0].pcb?.uuid===args.pcb,'board mismatch');
async function guard(id,tab){
 const d=await eda.dmt_SelectControl.getCurrentDocumentInfo();
 ok(d.uuid===id&&d.parentProjectUuid===pr.uuid&&d.tabId===tab&&d.documentType===(id===args.pcb?3:1),'context mismatch')
}
async function open(id){
 const tab=await eda.dmt_EditorControl.openDocument(id);
 ok(tab&&await eda.dmt_EditorControl.waitForDocumentReady(tab,28000),'tab');
 await guard(id,tab);return tab
}
async function file64(f) {
 ok(f&&f.size>0,'file missing')
 let t='';const bytes=new Uint8Array(await f.arrayBuffer());
 for(let i=0;i<bytes.length;i+=16384)t+=String.fromCharCode(...bytes.subarray(i,i+16384));
 return btoa(t)
}
async function netlist(api){
 const f=await api.getNetlistFile('A350-YT1','JLCEDA');
 ok(f&&f.size,'netlist');
 const n=JSON.parse(await f.text());
 ok(n.projectId===pr.uuid,'netlist project');
 const all={};
 for(let c of Object.values(n.components)){
  let p=c.props,r=p.Designator;
  ok(r&&!all[r],'duplicate '+r);
  let pins={};
  for(let t of Object.values(c.pinInfoMap||{})){
    ok(t.number,'connector pin number');
    ok(!Object.hasOwn(pins,t.number),'duplicate pin');pins[t.number]=t.net||''
  }
  all[r]={name:p.Name,uid:p['Unique ID'],chan:p['Channel ID'],fp:p.Footprint,dev:p.Device,pins,mpn:p["BOM MPN"],lcsc:p["BOM Code"]};
 }
 return all
}
async function drc(api){
 const a=await api.check(true,false,false),b=await api.check(true,false,true);
 ok(typeof a==='boolean'&&Array.isArray(b),'missing strict DRC');
 return {gate:a,details:tidy(b)}
}
async function board(){
 let pack={};
 for(let [key,api,fields] of [
 ['components',eda.pcb_PrimitiveComponent,'designator x y layer rotation'],
 ['pads',eda.pcb_PrimitivePad,'padNumber net x y layer rotation hole pad metallization'],
 ['lines',eda.pcb_PrimitiveLine,'net layer startX startY endX endY lineWidth'],
 ['vias',eda.pcb_PrimitiveVia,'net x y holeDiameter diameter'],
 ['poly',eda.pcb_PrimitivePolyline,'layer polygon lineWidth'],
 ['pours',eda.pcb_PrimitivePour,'net layer complexPolygon pourName preserveSilos'],
 ['strings',eda.pcb_PrimitiveString,'layer text x y rotation fontSize lineWidth']
 ]){
  let items=tidy(await api.getAll());
  pack[key]=items.map(it=>fields.split(' ').map(f=>it[f])).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
 }
 // Board-level boss holes are checked separately from signal pins.
 // Preserve the entire raw view for change detection. Check every coordinate here
 // and require one physical NC drill per location when reading the exported CAM.
 const seen=new Map(),mount=[[3,4],[3,26],[31,4],[31,26],[8.5,6.1],[25.5,6.1],[7.7,23.9],[14.7,23.9],[18.3,23.9],[27.3,23.9]];
 for(const [pin,net,x,y,l,a,hole,pad,pth] of pack.pads){
   if(pth){ok(pin && +pin>0,'unknown signal pad');continue}
   const i=mount.findIndex(([u,v])=>Math.hypot(x*.0254-u,30-y*.0254-v)<.003);
   ok(i>=0 && !pin && !net && hole[0]==='ROUND' && Math.abs(hole[1]*.0254-(i<4?2.3:1.15))<.002,'mechanical pad changed');
   seen.set(i,(seen.get(i)||0)+1)
 }
 ok(seen.size===10 && [...seen].every(([i,n])=>n===1) && pack.pads.filter(p=>p[8]).length===15,'incorrect holes '+JSON.stringify([...seen])+' on '+pack.pads.length);
 return pack
}
const result={project:pr.uuid,version:eda.sys_Environment.getEditorCurrentVersion()};
const st=await open(args.page);
const consistent=await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
ok(consistent?.ok===true&&!consistent.timeout,'schematic consistency');await guard(args.page,st);
result.sch=await netlist(eda.sch_ManufactureData);
result.erc=await drc(eda.sch_Drc);
await guard(args.page,st);
if(['preview','export','final'].includes(args.mode)){
 result.svg=await file64(await eda.sch_ManufactureData.getSvgFile('Jaw'));
 await guard(args.page,st);
}
const pt=await open(args.pcb);
const check=()=>guard(args.pcb,pt);
result.geom=await board();result.stack=await eda.pcb_Layer.getStackup();
ok(result.geom.components.every(c=>c[3]===1),'top only');
result.nets=await netlist(eda.pcb_ManufactureData);
result.layers=(await eda.pcb_Layer.getAllLayers()).filter(l=>l.type==='SIGNAL'&&l.layerStatus===1);
result.poured=(await eda.pcb_PrimitivePoured.getAll()).length;
result.drc=await drc(eda.pcb_Drc);
await check();
result.rats=await eda.pcb_Document.getRatlines();
await check();
if(['final'].includes(args.mode)){
 const before=result.geom;
 ok(Object.keys(result.sch).length===3&&before.components.length===3&&before.pads.length===25&&before.pours.length===0&&before.vias.length===0&&before.lines.length===20&&result.layers.length===2,'count precondition');
 ok(result.erc.gate&&result.erc.details.length===0,'schematic check');
 ok(Object.keys(result.sch).every(r=>{let s=result.sch[r],p=result.nets[r];return p&&s.name===p.name&&s.uid===p.uid&&s.fp===p.fp&&eq(s.pins,p.pins)}),'pre-sync pins and footprints');
 await check();
 if(result.drc.details.length){
  ok(result.drc.details.every(b=>b.name==='Netlist Error'),'unexpected layout issue');
  result.sync=await eda.pcb_Document.importChanges(args.sch,true);
  ok(result.sync,'sync rejected');await check();
 }
 else {result.sync='already matched'}
 let updated=await board();
 result.moved=Object.keys(before).filter(key=>!eq(before[key],updated[key]));
 result.after=await netlist(eda.pcb_ManufactureData);
 result.netdiff=Object.keys(result.sch).filter(r=>!eq(result.sch[r],result.after[r]));
 if(result.moved.length||result.netdiff.length){result.updated=updated;return result}
 await check();
 ok(!result.poured,'unexpected copper region');
 result.finalDrc=await drc(eda.pcb_Drc);
 result.finalRats=await eda.pcb_Document.getRatlines();
 await check();
 if(args.mode==='final'&&result.erc.gate&&!result.erc.details.length&&!result.finalRats.total&&!result.finalRats.hasMore&&result.finalDrc.gate&&!result.finalDrc.details.length){
  ok(eq(before,await board()),'layout changed');await check();
  result.saved=await eda.pcb_Document.save();await check();ok(result.saved,'save');
 }
}
if(args.mode==='export'&&result.drc.gate&&result.erc.gate){
 ok(result.rats.total===0&&!result.rats.hasMore,'ratlines remain');
 ok(Object.keys(result.sch).every(r=>eq(result.sch[r],result.nets[r])),'nets');
 const m=eda.pcb_ManufactureData;
 for(let [k,f] of [['ipc',()=>m.getIpcD356AFile('A350-YT1')],['pnp',()=>m.getPickAndPlaceFile('A350-YT1.tsv','csv','mm')],['cam',()=>m.getGerberFile('A350-YT1',false,'mm')]]){
  await check();
  try{result[k]=await file64(await f())}catch(e){result[k+'Fail']=String(e)}
  await check()
 }
}
return result;
