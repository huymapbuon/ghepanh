// Hoa la cho khung anh (hinh.py): do la net, xanh la la phan to. node khung.js && python3 khung.py
const {chromium}=require("playwright"),fs=require("fs");
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:700,height:700}});await p.setContent("<body style='margin:0;background:#000'></body>");await p.addScriptTag({path:"motif.js"});fs.mkdirSync("tam",{recursive:true});
for(const[ten,o,net,ma]of[
 ["goc","-3 -3 22 22",.26,"sd=5;canhLa([0,17],[-1,8],[1,2],[9,1.5],3,5)+canhLa([17,0],[8,-1],[2,1],[1.5,9],3,5)+hoaNho(3.2,3.2,4.6)"],
 ["la","-.4 -2.6 7 5.2",.28,"sd=9;la(0,0,0,6.2,2)"],["hoa","-6 -6 12 12",.28,"sd=9;hoaNho(0,0,5.5)"]]){
 const[, ,w,h]=o.split(" ").map(Number),W=640,H=Math.round(640*h/w);
 await p.setViewportSize({width:W,height:H});await p.evaluate(([o,net,ma,W,H])=>{document.body.innerHTML=`<svg viewBox="${o}" width="${W}" height="${H}" style="display:block"><style>path,circle{stroke:#f00;stroke-width:${net};stroke-linecap:round;stroke-linejoin:round;fill:none}.h{fill:#0f0}</style>${eval(ma)}</svg>`},[o,net,ma,W,H]);
 await p.screenshot({path:`tam/k-${ten}.png`})}
await b.close()})();
