// Static artwork. Paint only on mount or a palette change, never on every tick.
function drawHorizon(canvas) {
  const ctx=canvas.getContext('2d');
  const scale=canvas.width/480;
  ctx.scale(scale,scale);
  let seed=30493;
  const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  ctx.fillStyle=getComputedStyle(canvas).getPropertyValue('--accent').trim();
  ctx.fillRect(0,0,1,1);
  const [r,g,b]=ctx.getImageData(0,0,1,1).data;
  const blend=(a,z,t)=>a.map((x,i)=>Math.round(x+(z[i]-x)*t));
  const ink=[6,12,17],hue=[r,g,b],white=[255,255,248];
  const rgb=(c,a=1)=>'rgba('+[...c,a].join(',')+')';
  const fog=(amount,lift=0)=>rgb(blend(blend(ink,hue,amount),white,lift));
  function grad(g,stops){for(const [pos,col] of stops)g.addColorStop(pos,col);return g}
  function light(x,y,rx,ry,color,alpha){
    ctx.save();ctx.translate(x,y);ctx.scale(rx,ry);
    ctx.fillStyle=grad(ctx.createRadialGradient(0,0,0,0,0,1),[[0,rgb(color,alpha)],[.4,rgb(color,alpha*.52)],[1,rgb(color,0)]]);
    ctx.fillRect(-1,-1,2,2);ctx.restore();
  }
  ctx.fillStyle=grad(ctx.createLinearGradient(0,0,0,480),[
    [0,'#080f18'],[.25,'#1c2b3a'],[.41,fog(.23,.11)],[.53,fog(.66,.15)],[.65,fog(.94,.26)],[.85,fog(.3)],[1,rgb(ink)]]);
  ctx.fillRect(0,0,480,480);
  light(333,285,315,127,hue,.69);
  for(let i=0;i<92;i++){
    let x=rnd()*480,y=rnd()*180;
    ctx.fillStyle=rgb(white,rnd()*.55*(1-y/190));
    ctx.beginPath();ctx.arc(x,y,rnd()*.72+.17,0,7);ctx.fill();
  }
  // Noisy profiles with a fixed seed keep the horizon still when changing faces.
  function profile(anchors,jitter){
    const h=[];
    function span(x,y,X,Y,j){
      if(X-x<=1){h[x]=y;h[X]=Y;return}
      const mid=(x+X)>>1,v=(y+Y)/2+(rnd()-.5)*j;
      span(x,y,mid,v,j*.62);span(mid,v,X,Y,j*.62);
    }
    for(let k=2;k<anchors.length;k+=2)span(anchors[k-2],anchors[k-1],anchors[k],anchors[k+1],jitter);
    return h;
  }
  for(let i=0;i<45;i++){
    const x=rnd()*555-60,y=rnd()*86+188;
    light(x,y,40+90*rnd(),1+4*rnd(),i%2?white:ink,rnd()*.082);
  }
  const sun=blend(hue,white,.79);
  light(333,278,103,103,sun,.50);
  light(333,278,56,56,sun,.58);
  ctx.fillStyle=rgb(sun);ctx.beginPath();ctx.arc(333,278,32,0,7);ctx.fill();
  for(let i=0;i<16;i++)light(268+rnd()*130,284+rnd()*26,60,1.6,hue,rnd()*.36);
  const layers=[
    [[0,257,55,279,112,265,144,274,218,256,246,270,279,283,309,296,335,293,360,288,420,259,480,274],.71,.14,0],
    [[0,242,47,260,93,285,144,287,175,300,222,280,255,289,292,310,346,305,396,294,445,275,480,255],.53,.15,0],
    [[0,264,51,294,92,305,144,317,186,320,245,308,291,316,349,305,388,286,437,264,480,245],.36,.12,1],
    [[0,248,40,275,81,283,124,309,169,318,231,344,298,350,411,331,480,304],.2,.085,2],
    [[0,337,94,349,178,350,228,338,291,335,353,316,409,305,444,281,480,271],.11,.075,3],
    [[0,278,44,296,82,329,126,341,183,362,259,373,323,365,396,347,480,325],.05,.047,5],
    [[0,319,49,347,119,383,201,401,281,378,357,356,430,334,480,302],.017,.018,11],
    [[0,356,90,393,180,406,285,413,369,394,433,362,480,352],0,0,19]
  ];
  for(const [k,[anchors,shade,lift,tree]] of layers.entries()){
    const h=profile(anchors,14);
    ctx.fillStyle=grad(ctx.createLinearGradient(0,Math.min(...h),0,Math.max(...h)+12),[[0,fog(shade,lift)],[1,fog(shade+.07,lift+.05)]]);
    ctx.beginPath();ctx.moveTo(0,480);
    for(let x=0;x<=480;x++)ctx.lineTo(x,h[x]);
    ctx.lineTo(480,480);ctx.fill();
    if(tree){
      ctx.beginPath();
      for(let x=0;x<480;x+=.17+rnd()*tree*.14){
        const y=h[Math.floor(x)]+1,ht=tree*(.15+rnd()**3)*(1+Math.abs(x-240)/360);
        ctx.moveTo(x,y-ht);
        for(const side of [1,-1]){
          for(let j=1;j<=6;j++){
            const dx=ht*j*(.012+rnd()*.023)*side;
            ctx.lineTo(x+dx,y-ht*(1-j/6));ctx.lineTo(x+dx*.37,y-ht*(1-j/6)-.06*ht);
          }
          ctx.lineTo(x,y+1);ctx.lineTo(x,y-ht);
        }
      }
      ctx.fill();
    }
    if(k<5)light(309-k*16,303+k*14,209-k*20,47-k*2,blend(hue,white,.48),.46-k*.057);
  }
  for(const [x,y,q] of [[106,240,1],[131,231,.68],[147,238,.42],[119,250,.44],[162,224,.38]]){
    ctx.save();ctx.translate(x,y);ctx.scale(q,q);ctx.rotate(-.21);
    ctx.fillStyle='#1e2229';ctx.beginPath();ctx.moveTo(-9,-3);ctx.quadraticCurveTo(-4,-4,0,0);ctx.quadraticCurveTo(4,-5,10,-4);ctx.quadraticCurveTo(4,-4,0,2);ctx.quadraticCurveTo(-4,-2,-9,-3);ctx.fill();ctx.restore();
  }
  ctx.fillStyle=grad(ctx.createLinearGradient(0,335,0,480),[[0,rgb(ink,0)],[.61,rgb(ink,.98)],[1,'#070d11']]);ctx.fillRect(0,335,480,145);
}
