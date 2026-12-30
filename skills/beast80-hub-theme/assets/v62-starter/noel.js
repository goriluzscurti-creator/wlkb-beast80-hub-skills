// BEAST HUB · Christmas Knit. All artwork is drawn on a 120 × 120 integer grid.
const ChristmasKnit = (() => {
  const themes = [
    // wool, shadow, light, trim, trim highlight, digits, cap
    ['#ba1527','#820f21','#e32c32','#126044','#258755','#ffeb51','#ffb839'],
    ['#174aa1','#0a285f','#276ace','#72b6ed','#beebff','#68deff','#9bdcff'],
    ['#89152b','#500f25','#af2c35','#ce8427','#ffce6a','#ffb633','#ffb739'],
    ['#722676','#41184e','#9b3194','#e380c5','#ffc3ed','#ff87de','#ffa5d7']
  ];
  const ink='#090b12', cream='#fff7e1', ice='#fffef6';
  const digits = [
    ['011110','111111','110011','110011','110011','110011','111111','011110'],
    ['001100','011100','111100','001100','001100','001100','111111','111111'],
    ['111110','111111','000011','011111','111110','110000','111111','111111'],
    ['111110','111111','000011','011110','011111','000011','111111','111110'],
    ['110011','110011','110011','111111','011111','000011','000011','000011'],
    ['111111','111111','110000','111110','111111','000011','111111','111110'],
    ['011111','111111','110000','111110','111111','110011','111111','011110'],
    ['111111','111111','000011','000110','001100','001100','001100','001100'],
    ['011110','111111','110011','011110','111111','110011','111111','011110'],
    ['011110','111111','110011','111111','011111','000011','111111','111110']
  ];
  const font={
    0:'75557',1:'26227',2:'71747',3:'71717',4:'55711',5:'74717',6:'74757',7:'71122',8:'75757',9:'75717',
    A:'25755',M:'57755',P:'75744',H:'55755',O:'75557',U:'55557',S:'74717',B:'65656',T:'72222',G:'74557','-':'00700'
  };
  const deer=[
    '0000000100100','0000000101100','0000000111000','0000000010000',
    '0000001111100','0000000110110','1000000111112','1111111110000',
    '0111111110000','0111111100000','0100001100000','0100000100000','1100001100000'
  ];
  const fir=['0001000','0011100','0111110','0011100','0111110','1111111','0002000'];
  const flake=['1001001','0101010','0011100','1111111','0011100','0101010','1001001'];
  const star=['00100','00100','11111','00100','00100'];
  const heart=['0110110','1111111','1111111','0111110','0011100','0001000'];
  const watch=['00111100','01100110','11010011','10010001','10011101','11000011','01100110','00111100'];
  const pad = n => String(n).padStart(2,'0');
  const palettes=['holly','frost','gold','berry'];
  function pen(ctx) {
    const box=(x,y,w,h,c)=>{ctx.fillStyle=c;ctx.fillRect(x,y,w,h)};
    function icon(rows,x,y,c,c2=c,flip=false,k=1) {
      rows.forEach((row,j)=>{
        for (let i=0;i<row.length;i++) if(row[i]!=='0')
          box(x+(flip?row.length-i-1:i)*k,y+j*k,k,k,row[i]==='2'?c2:c);
      });
    }
    function type(s,x,y,c,k=2) {
      for(const ch of s){
        if(ch==='.') {box(x,y+4*k,k,k,c);x+=2*k;continue}
        for(let j=0;j<5;j++)for(let i=0;i<3;i++)if(font[ch][j] & (4>>i))box(x+k*i,y+k*j,k,k,c);
        x+=4*k;
      }
    }
    function windowBox(x,y,w,h,c){
      box(x+1,y,w-2,h,c);box(x,y+1,w,h-2,c);
    }
    return {box,icon,type,windowBox};
  }
  function background(theme){
    const layer=document.createElement('canvas');
    layer.width=layer.height=120;
    const ctx=layer.getContext('2d');
    const {box,icon,type,windowBox}=pen(ctx);
    const [wool,shade,light,trim,leaf,lemon,gold]=themes[theme];
    box(0,0,120,120,'#060a14');
    // Short boughs with berries, cropped at the two top corners.
    for(let side=0;side<2;side++){
      ctx.save();
      if(side){ctx.translate(120,0);ctx.scale(-1,1)}
      for(let i=0;i<10;i++){
        const x=2+i*4,y=10-Math.floor(i*1.3);
        box(x-3,y,6,1,'#62372a');
        for(let j=0;j<4;j++){
          box(x-j,y-1-j,2,1,'#25624d');box(x+1-j,y+1+j,2,1,'#124739');
        }
        if(i===3||i===7){box(x,y+2,3,3,'#c62b36');box(x,y+2,1,1,'#ffad76')}
      }
      ctx.restore();
    }
    // Mirror the pixel edges around x = 59.5 for an exact 104-pixel circle.
    const half=y=>Math.round(Math.sqrt(Math.max(0,52*52-(y-62.5)**2)));
    for(let y=11;y<115;y++){
      const r=half(y);
      box(60-r,y,2*r,1,shade);
      const inset=1+Math.max(0,Math.floor((y-85)/6));
      if(r>inset)box(61-r,y,2*r-1-inset,1,wool);
      if(y<59&&r>4)box(61-r,y,2,1,light);
      if(y<15||y>111)box(60-r,y,2*r,1,trim);
    }
    // Constrain all stitches to the ornament, leaving a one-pixel selvage.
    ctx.save();ctx.beginPath();
    for(let y=13;y<113;y++)ctx.rect(61-half(y),y,2*half(y)-2,1);
    ctx.clip();
    for(let y=14;y<115;y+=4)for(let x=(y%8?1:3);x<119;x+=4){
      box(x,y,1,1,'#ffffff0d');box(x+1,y+1,1,1,'#00000012');
    }
    for(const y of [16,86,106]){
      box(0,y,120,3,trim);
      for(let x=2;x<120;x+=6){
        box(x,y,2,1,leaf);box(x+2,y+1,2,2,wool);box(x,y-1,2,1,trim);
      }
    }
    for(let x=12;x<110;x+=5)box(x,37,2,2,cream);
    for(let y=42;y<=67;y+=5)for(let x of [10,108])box(x,y,2,2,cream);
    icon(deer,25,23,cream,lemon);icon(deer,82,23,cream,lemon,true);
    icon(fir,15,28,trim,cream);icon(fir,98,28,trim,cream);
    windowBox(40,22,40,14,ink);
    windowBox(14,40,92,30,shade);windowBox(14,40,92,29,ink);
    for(let x of [16,46,76])windowBox(x,71,28,14,ink);
    for(let x of [34,53,72])type('HO',x,92,cream);
    icon(fir,24,93,leaf,gold);icon(fir,89,93,leaf,gold);
    icon(heart,57,105,lemon);
    ctx.restore();
    // A twisted hanging cord and gold crimp, drawn over the red wool.
    box(58,0,4,10,shade);
    for(let y=-2;y<10;y+=4){box(58,y+1,2,2,light);box(60,y,2,2,light)}
    box(55,7,10,6,gold);box(57,9,6,3,ink);
    box(52,12,16,4,gold);box(54,11,12,2,gold);box(52,15,16,1,'#a05921');
    for(let x=54;x<68;x+=4)box(x,12,2,3,cream);
    return layer;
  }
  function paint(art,now,hh,mm,period,theme){
    const canvas=art.querySelector('canvas'),ctx=canvas.getContext('2d');
    if(canvas.knitTheme!==theme){
      canvas.knitLayer=background(theme);canvas.knitTheme=theme;
    }
    ctx.drawImage(canvas.knitLayer,0,0);
    const {box,icon,type}=pen(ctx);
    const sec=now.getSeconds(),lemon=themes[theme][5];
    const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const t=still?0:sec;
    // Snow never crosses the numerical readout.
    for(let i=0;i<60;i++){
      const x=(i*37+3)%120,y=(i*23+Math.floor(i/2)*11+t*(i%3?1:2))%120;
      if((x-60)**2+(y-63)**2>55**2 && !(x>=51&&x<=68&&y<16))
        box(x,y,1,1,i%3===0?'#89a4bd':cream);
    }
    for(const [x,y] of [[9,21],[104,21],[12,94],[101,94]])icon(flake,x,y,'#9cbada');
    for(const [x,y] of [[39,5],[76,5],[26,108],[89,108],[3,77],[112,77]])
      icon(star,x,y,(t+x)%3?cream:lemon);
    type(pad(now.getDate())+'.'+pad(now.getMonth()+1),43,24,ice);
    [...hh,...mm].forEach((n,i)=>icon(digits[n],[17,38,64,85][i],43,i<2?ice:lemon,ice,false,3));
    for(let y of [48,58])box(58,y,4,4,t%2?'#a4a5ac':cream);
    const link=state.connection;
    if(period)type(period,23,73,lemon);
    else if(link==='2.4g')type('2.4G',17,73,ice);
    else if(link==='bluetooth')type('BT',23,73,ice);
    else if(link==='wired')type('USB',19,73,ice);
    else type('--',23,73,'#99a5ad');
    icon(watch,48,74,lemon);type(pad(sec),58,73,ice);
    const power=state.battery,level=power?.level;
    const c=power?.charging?'#62edaf':level!=null&&level<=20?'#ff6054':'#77df96';
    const x=level===100?77:78;
    if(level===100){
      box(86,73,2,10,ice);
      box(85,74,1,2,ice);
      type('00',89,73,ice);
    }else type(level==null?'--':pad(level),87,73,ice);
    box(x,74,7,9,c);box(x+2,73,3,1,c);box(x+1,75,5,7,ink);
    const bars=Math.round((level||0)*.07);
    box(x+1,82-bars,5,bars,c);
  }
  return {palettes,paint,markup:()=>'<canvas width="120" height="120" aria-hidden="true"></canvas>'};
})();
