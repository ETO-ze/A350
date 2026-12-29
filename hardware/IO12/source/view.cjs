const {chromium} = require('playwright'),fs=require('fs'),path=require('path');
(async()=>{
 let [tag,mode='export',target]=process.argv.slice(2);
 if(!tag||!/^[A-Za-z0-9]+$/.test(tag)||!/^[A-Za-z0-9]+$/.test(mode))throw new Error('tag');
 const work=process.env.IO12_ROOT||path.join(__dirname,'../../../build/io12');
 const src=path.join(work,'tests',tag,mode,'native.json');
 let svg=Buffer.from(JSON.parse(fs.readFileSync(src,'utf8')).svg,'base64').toString('utf8');
 const browser=await chromium.launch({headless:true,executablePath:process.env.PLAYWRIGHT_EXECUTABLE_PATH||undefined});
 try{
 const pg=await browser.newPage({viewport:{width:1710,height:1210},deviceScaleFactor:1});
 await pg.route('**/*',r=>r.abort());
 const styles='<style>@page {size:420mm 297mm;margin:0}html,body{margin:0;padding:0}article{background:white;break-after:page;}article:last-child{break-after:auto;}svg{display:block;width:1710px;height:1210px;} @media print{article,svg{width:420mm;height:297mm} *{print-color-adjust:exact;-webkit-print-color-adjust:exact}}</style>';
 let pages=[];
 for(let i=0;i<4;i++){
 const x=60+1770*(i%2),y=60+1270*(1-Math.floor(i/2));
 let view=svg.replace(/viewBox="[^"]+"/,'viewBox="'+[x-8,-(y+1218),1726,1226].join(" ")+'"');
 pages.push('<article>'+view+'</article>');
 }
 await pg.setContent('<!doctype html><html><head><meta charset="utf-8">'+styles+'</head><body>'+pages.join('')+'</body></html>');
 await pg.evaluate(()=>document.fonts.ready);
 for(let i of [0,2,3])await pg.locator('article').nth(i).screenshot({path:path.join(work,'sch'+(i+1)+'.png')});
 await pg.pdf({path:target||path.join(work,'sch-test.pdf'),printBackground:true,preferCSSPageSize:true});
 console.log('schematic',svg.length);
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exit(1)});
