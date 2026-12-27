const { chromium }=require('playwright'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const build=path.resolve(__dirname,'../build/tests');fs.mkdirSync(build,{recursive:true});
const browserOptions={args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']};
if(process.env.PLAYWRIGHT_EXECUTABLE_PATH) browserOptions.executablePath=process.env.PLAYWRIGHT_EXECUTABLE_PATH;
module.exports={browserOptions};
async function run(){
 const b=await chromium.launch(browserOptions),start=Date.now(),errs=[];
 try{
  const p=await b.newPage({viewport:{width:1500,height:970}});
  p.on('console',e=>{if(e.type()==='error'){console.log(e.text().slice(0,260));errs.push(e.text())}});
  p.on('pageerror',e=>{console.log(String(e).slice(0,250));errs.push(String(e))});
  p.on('request',r=>{if(r.url().startsWith('http'))errs.push('External link requested')});
  await p.goto(pathToFileURL(path.join(__dirname,'A350.html')).href);
  await p.waitForFunction(()=>window.A350,undefined,{timeout:20000});
  const state=()=>p.evaluate(()=>A350.state());
  const photo=(name)=>p.screenshot({path:path.join(build,name+'.jpg'),type:'jpeg',quality:92});
  console.log(await state());assert.equal((await state()).parts,458);assert.equal((await state()).leads,29);await photo('home');
  if(process.argv.includes('--brief'))return;
  await p.locator('#playTab').click();assert.equal((await state()).tick,0);
  await p.locator('#go').click();await p.waitForFunction(()=>A350.state().tick>12);
  await p.locator('#go').click();assert(!(await state()).playing);
  await p.locator('#next').click();await p.locator('#prev').click();
  await p.locator('#trail').click();await p.locator('[data-view="top"]').click();
  await photo('top');await p.locator('#trail').click();
  await p.locator('#partsTab').click();
  const all=await p.locator('.chapter').count();
  for(let i=0;i<all;i++){await p.locator('.chapter').nth(i).click();let q=await state();assert(q.visible>0);if([0,3,6].includes(i))await photo('parts'+i)}
  await p.locator('#playTab').click();await p.evaluate(()=>A350.seek(3329));
  await p.locator('[data-view="wrist"]').click();await photo('tool');
  await p.locator('[data-view="home"]').click();
  for(let [width,height]of [[1140,750],[990,700],[380,870],[320,700]]){
    await p.setViewportSize({width,height});let sw=await p.evaluate(()=>document.documentElement.scrollWidth);
    assert(sw<=width,'overflow '+width+' -> '+sw);if(width===380)await photo('phone');
  }
  await p.evaluate(()=>A350.seek(10896));
  assert.equal((await state()).name,'返回观察位');assert.equal(errs.length,0);
  console.log('PASS',all,'views, offline, 4 widths, playback, assembly',Date.now()-start,'ms');
 }finally{await b.close()}
}
if(require.main===module)run().catch(e=>{console.error(String(e).slice(0,400));process.exitCode=1})
