const args=__CLI__.args;
function must(test,key){if(!test)throw new Error(key)}
must(args.path.includes('/FinalBench/eda-verify/'),'copy');
must(await eda.dmt_Project.waitForReady(args.path,30000),'ready');
const p=await eda.dmt_Project.getCurrentProjectInfo();
const b=await eda.dmt_Board.getAllBoardsInfo();
must(p?.uuid&&b.length===1&&b[0].uuid===args.board&&b[0].schematic?.uuid===args.sch&&b[0].pcb?.uuid===args.pcb,'identity');
async function guard(id,t){const d=await eda.dmt_SelectControl.getCurrentDocumentInfo();must(d.uuid===id&&d.tabId===t&&d.parentProjectUuid===p.uuid&&d.documentType===(id===args.pcb?3:1),'document')}
async function tab(id){const t=await eda.dmt_EditorControl.openDocument(id);must(t&&await eda.dmt_EditorControl.waitForDocumentReady(t,30000),'load tab');await guard(id,t);return t}
async function scan(api,id,t){
 const x=await api.check(true,false,false);
 await guard(id,t);
 const y=await api.check(true,false,true);
 await guard(id,t);
 must(typeof x==='boolean'&&Array.isArray(y),'check result');
 return {gate:x,count:y.length,example:y.length?JSON.stringify(y.slice(0,2)).slice(0,350):null}
}
const a=await tab(args.page);
const sch=await scan(eda.sch_Drc,args.page,a);
const t=await tab(args.pcb);
const copper=await scan(eda.pcb_Drc,args.pcb,t);
const rats=await eda.pcb_Document.getRatlines();
const parts=await eda.pcb_PrimitiveComponent.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
const lines=await eda.pcb_PrimitiveLine.getAll();
await guard(args.pcb,t);
must(Number.isInteger(rats.total)&&rats.total===rats.items?.length&&!rats.hasMore&&parts.length>0&&lines.length>0,'geometry or rats');
return {sch,copper,ratlines:rats.total,components:parts.length,vias:vias.length,lines:lines.length,pcb:args.pcb};
