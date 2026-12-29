let sd=7;const Rn=()=>(sd=(sd*16807)%2147483647)/2147483647,r2=(a,b)=>a+(b-a)*Rn(),P=Math.PI,f=v=>v.toFixed(1);
// toa do cuc quanh (x,y)
const q=(x,y,a,l,b=0)=>{const c=Math.cos(a),s=Math.sin(a);return[x+l*c-b*s,y+l*s+b*c]},s2=p=>p.map(f).join(' ');
function canh(x,y,a,l,w,net){ // canh hoa: day hep, dau gon song
 const n=5,tip=[];for(let i=0;i<=n;i++){const t=i/n*2-1;tip.push(q(x,y,a,l*(.98-.2*t*t+r2(-.035,.05)),t*w*.62))}
 let d=`M${s2([x,y])}C${s2(q(x,y,a,l*.25,-w*.55))} ${s2(q(x,y,a,l*.6,-w*.8))} ${s2(tip[0])}`;
 for(let i=1;i<tip.length;i++){const m=q(...[ (tip[i][0]+tip[i-1][0])/2,(tip[i][1]+tip[i-1][1])/2],a,l*.075);d+=`Q${s2(m)} ${s2(tip[i])}`}
 d+=`C${s2(q(x,y,a,l*.6,w*.8))} ${s2(q(x,y,a,l*.25,w*.55))} ${s2([x,y])}Z`;
 let g=`<path class=h d="${d}"/>`;for(let i=-net;i<=net;i++)g+=`<path class=v d="M${s2(q(x,y,a,l*.35,i*w*.12))}Q${s2(q(x,y,a,l*.6,i*w*.26))} ${s2(q(x,y,a,l*r2(.74,.86),i*w*.3))}"/>`;return g}
function mauDon(x,y,r){let g='';for(const[n,k,w]of[[8,1,.62],[7,.8,.55],[6,.6,.46],[5,.42,.36],[4,.26,.26]]){const o=Rn()*6;for(let i=0;i<n;i++)g+=canh(x,y,o+i/n*2*P+r2(-.1,.1),r*k*r2(.93,1.05),r*w,k>.5?1:0)}
 return g+`<circle class=h cx="${f(x)}" cy="${f(y)}" r="${f(r*.07)}"/>`}
function hoaNho(x,y,r){let g='';const o=Rn()*6;for(let i=0;i<5;i++)g+=canh(x,y,o+i/5*2*P,r,r*.62,1);for(let i=0;i<9;i++){const p=q(x,y,i/9*2*P,r*.26);g+=`<path class=v d="M${s2([x,y])}L${s2(p)}"/><circle class=h cx="${f(p[0])}" cy="${f(p[1])}" r="${f(r*.04)}"/>`}return g}
function la(x,y,a,l,w=l*.34){const e=q(x,y,a,l,l*.06);let g=`<path class=h d="M${s2([x,y])}C${s2(q(x,y,a,l*.25,-w))} ${s2(q(x,y,a,l*.7,-w*.8))} ${s2(e)}C${s2(q(x,y,a,l*.75,w*.75))} ${s2(q(x,y,a,l*.3,w))} ${s2([x,y])}Z"/><path class=v d="M${s2([x,y])}Q${s2(q(x,y,a,l*.5,-l*.03))} ${s2(q(x,y,a,l*.93,l*.05))}"/>`;
 for(const t of[.25,.42,.58,.73])for(const k of[-1,1])g+=`<path class=v d="M${s2(q(x,y,a,l*t))}Q${s2(q(x,y,a,l*(t+.08),k*w*.28))} ${s2(q(x,y,a,l*(t+.17),k*w*.5*(1-t*.55)))}"/>`;return g}
function canhLa(p0,p1,p2,p3,n,l,nu){let g=`<path class=s d="M${s2(p0)}C${s2(p1)} ${s2(p2)} ${s2(p3)}"/>`;const B=t=>[0,1].map(i=>(1-t)**3*p0[i]+3*(1-t)**2*t*p1[i]+3*(1-t)*t*t*p2[i]+t**3*p3[i]);
 for(let i=1;i<=n;i++){const t=i/(n+.6),b=B(t),c=B(t+.02),a=Math.atan2(c[1]-b[1],c[0]-b[0]);g+=la(...b,a+(i%2?1:-1)*r2(.6,.95),l*r2(.8,1.1)*(1-t*.3))}
 if(nu){const c=B(.98),a=Math.atan2(p3[1]-c[1],p3[0]-c[0]);g+=canh(...p3,a-.35,nu,nu*.6,0)+canh(...p3,a+.35,nu,nu*.6,0)+canh(...p3,a,nu*1.1,nu*.6,1)}return g}
