const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{
 const [tag,mode='export',pdf]=process.argv.slice(2);
 if(!/^[A-Za-z0-9]+$/.test(tag)||!/^[A-Za-z0-9]+$/.test(mode))throw new Error('tag');
 const work=process.env.MT4_ROOT||path.join(__dirname,'../../../build/mt4');
 let svg=Buffer.from(JSON.parse(fs.readFileSync(path.join(work,'tests',tag,mode,'native.json'),'utf8')).svg,'base64').toString('utf8');
 const browser=await chromium.launch({headless:true,executablePath:process.env.PLAYWRIGHT_EXECUTABLE_PATH||undefined});
 try{
 const p=await browser.newPage({viewport:{width:1500,height:1090}});
 await p.route('**/*',r=>r.abort());
 const css='@page{size:297mm 210mm;margin:0}body,html{margin:0;padding:0}svg{display:block;width:1500px;height:1090px} @media print{svg{width:297mm;height:210mm}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}';
 svg=svg.replace(/viewBox="[^"]+"/,'viewBox="35 -1145 1530 1110"');
 await p.setContent('<!doctype html><meta charset="utf-8"><style>'+css+'</style>'+svg);
 await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:path.join(work,tag+'.png')});
 await p.pdf({path:pdf||path.join(work,tag+'.pdf'),printBackground:true,preferCSSPageSize:true});
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exit(1)});
