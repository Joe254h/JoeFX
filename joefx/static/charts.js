import {date, number, text, table} from './ui.js';
const NS = 'http://www.w3.org/2000/svg';
function svgNode(name, attrs = {}, content = '') {
  const element = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  if (content) element.textContent = content;
  return element;
}
// Roles: up/down = candle direction only; ema20/ema50/rsi = their series only; cursor = replay position (bullion accent).
const colors = {grid:'#e9edf1', rule:'#d3d9e0', muted:'#5b6573', text:'#1b2738', up:'#0b7a4b', down:'#c0362c', ema20:'#1b2738', ema50:'#8a94a3', rsi:'#3f4a5a', cursor:'#a8790f', fill:'#eef1f4', band:'#1b2738', label:'#1b2738', labelText:'#ffffff'};
const MONO = "Archivo,system-ui,sans-serif";  // chart labels use the UI face (tabular figures), not monospace
function frame(target, height, label) {
  const width = Math.max(220, target.clientWidth), svg = svgNode('svg', {viewBox:`0 0 ${width} ${height}`, 'aria-hidden':'true'});
  target.setAttribute('aria-label', label); target.replaceChildren(svg);
  return {width, svg};
}
// Price chart: candles, optional EMA 20/50, optional RSI(14) pane, replay cursor,
// last-price label, and a crosshair driven by pointer or arrow keys. The OHLC
// readout lives in #chart-legend (HTML) so it stays legible and selectable.
const fmtTime = value => new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(value));
function legend(bar, row, prior, digits, show) {
  const target=document.getElementById('chart-legend'); if(!target)return;
  const item=(label,value,cls='')=>{const span=document.createElement('span');if(cls)span.className=cls;span.append(`${label} `);const b=document.createElement('b');b.textContent=value;span.append(b);return span;};
  const change=prior?(bar.close/prior.close-1)*100:null;
  const parts=[item('',`${fmtTime(bar.time)} UTC`),item('O',number(bar.open,digits)),item('H',number(bar.high,digits)),item('L',number(bar.low,digits)),item('C',number(bar.close,digits))];
  if(change!=null){const span=item('',`${change>=0?'+':'−'}${number(Math.abs(change),2)}%`);span.querySelector('b').className=change<0?'negative':'positive';parts.push(span);}
  if(show.ema20&&Number.isFinite(row?.ema20))parts.push(item('EMA20',number(row.ema20,digits),'k-ema20'));
  if(show.ema50&&Number.isFinite(row?.ema50))parts.push(item('EMA50',number(row.ema50,digits),'k-ema50'));
  if(show.rsi&&Number.isFinite(row?.rsi14))parts.push(item('RSI',number(row.rsi14,1),'k-rsi'));
  target.replaceChildren(...parts);
}
// The crosshair survives redraws (stream events re-render the chart) while it points at a bar in view.
let pinned = null;
export function priceChart(state, range = 60, follow = false, show = {ema20:true, ema50:true, rsi:true}) {
  const target = document.getElementById('price-chart');
  if (!target.clientWidth || !state?.market?.candles?.length) return;
  const all = state.market.candles, cursor = state.paper.cursor, end = follow ? Math.min(cursor, all.length) : all.length;
  const bars = all.slice(Math.max(0, end-range), end), digits = state.market.spec.digits, height = target.clientHeight || 420;
  const {width, svg} = frame(target, height, `${state.market.symbol} research bid candles, ${bars.length} H1 bars to ${fmtTime(bars.at(-1).time)} UTC, last close ${number(bars.at(-1).close,digits)}. ${state.market.source.label}. Arrow keys move the crosshair.`);
  const series = new Map(state.market.analysis.series.map(row => [row.time,row]));
  const left=4, right=Math.min(72,Math.max(56,width*.12)), top=8, axis=20, rsiH=show.rsi?Math.round(height*.2):0, gap=show.rsi?12:0;
  const priceBottom=height-axis-rsiH-gap, ph=priceBottom-top, pw=width-left-right;
  const keys=['ema20','ema50'].filter(k=>show[k]);
  const lows=bars.flatMap(bar=>[bar.low,...keys.map(k=>series.get(bar.time)?.[k])]).filter(Number.isFinite);
  const highs=bars.flatMap(bar=>[bar.high,...keys.map(k=>series.get(bar.time)?.[k])]).filter(Number.isFinite);
  let low=Math.min(...lows), high=Math.max(...highs); const padding=(high-low||high*.001)*.08; low-=padding; high+=padding;
  const x=i=>left+pw*(i+.5)/bars.length, y=value=>top+(high-value)/(high-low)*ph;
  for(let i=0;i<5;i++){
    const value=low+(high-low)*i/4, py=y(value);
    svg.append(svgNode('line',{x1:left,y1:py,x2:width-right,y2:py,stroke:colors.grid,'stroke-width':1}));
    svg.append(svgNode('text',{x:width-right+6,y:py+3,fill:colors.muted,'font-size':10,'font-family':MONO},number(value,digits)));
  }
  const ticks=width<420?2:width<700?3:5;
  for(let i=0;i<ticks;i++){
    const index=Math.round((bars.length-1)*i/(ticks-1)), px=x(index);
    const stamp=new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',day:'2-digit',month:'short',hour:'2-digit',hourCycle:'h23'}).format(new Date(bars[index].time));
    svg.append(svgNode('line',{x1:px,y1:top,x2:px,y2:height-axis,stroke:colors.grid,'stroke-width':1}));
    svg.append(svgNode('text',{x:Math.max(left,Math.min(width-right-62,px-28)),y:height-6,fill:colors.muted,'font-size':10,'font-family':MONO},stamp));
  }
  const candleWidth=Math.max(1,Math.min(8,pw/bars.length*.62));
  bars.forEach((bar,i)=>{
    const color=bar.close>=bar.open?colors.up:colors.down;
    svg.append(svgNode('line',{x1:x(i),y1:y(bar.high),x2:x(i),y2:y(bar.low),stroke:color,'stroke-width':1}));
    svg.append(svgNode('rect',{x:x(i)-candleWidth/2,y:Math.min(y(bar.open),y(bar.close)),width:candleWidth,height:Math.max(1,Math.abs(y(bar.close)-y(bar.open))),fill:color}));
  });
  for(const [key,color] of [['ema20',colors.ema20],['ema50',colors.ema50]]){
    if(!show[key])continue;
    const points=bars.map((bar,i)=>{const value=series.get(bar.time)?.[key];return Number.isFinite(value)?`${x(i)},${y(value)}`:null;}).filter(Boolean);
    if(points.length)svg.append(svgNode('polyline',{points:points.join(' '),fill:'none',stroke:color,'stroke-width':1.25}));
  }
  if(show.rsi){
    const rTop=priceBottom+gap, rBottom=rTop+rsiH, ry=v=>rTop+(100-v)/100*rsiH;
    svg.append(svgNode('line',{x1:left,y1:rTop-gap/2,x2:width,y2:rTop-gap/2,stroke:colors.rule,'stroke-width':1}));
    for(const level of [30,70]){
      svg.append(svgNode('line',{x1:left,y1:ry(level),x2:width-right,y2:ry(level),stroke:colors.grid,'stroke-dasharray':'3 3'}));
      svg.append(svgNode('text',{x:width-right+6,y:ry(level)+3,fill:colors.muted,'font-size':10,'font-family':MONO},String(level)));
    }
    svg.append(svgNode('text',{x:left+2,y:rTop+10,fill:colors.muted,'font-size':10,'font-family':MONO},'RSI 14'));
    const points=bars.map((bar,i)=>{const value=series.get(bar.time)?.rsi14;return Number.isFinite(value)?`${x(i)},${ry(value)}`:null;}).filter(Boolean);
    if(points.length)svg.append(svgNode('polyline',{points:points.join(' '),fill:'none',stroke:colors.rsi,'stroke-width':1.2}));
    svg.append(svgNode('line',{x1:left,y1:rBottom,x2:width-right,y2:rBottom,stroke:colors.grid}));
  }
  const cursorTime=all[Math.max(0,Math.min(cursor-1,all.length-1))].time, ci=bars.findIndex(bar=>bar.time===cursorTime);
  if(ci>=0)svg.append(svgNode('line',{x1:x(ci),y1:top,x2:x(ci),y2:height-axis,stroke:colors.cursor,'stroke-width':1.5}));
  const last=bars.at(-1), lastY=y(last.close);
  svg.append(svgNode('line',{x1:left,y1:lastY,x2:width-right,y2:lastY,stroke:colors.label,'stroke-width':.75,'stroke-dasharray':'2 3'}));
  svg.append(svgNode('rect',{x:width-right+2,y:lastY-8,width:right-2,height:16,fill:colors.label}));
  svg.append(svgNode('text',{x:width-right+6,y:lastY+3,fill:colors.labelText,'font-size':10,'font-family':MONO,'font-weight':500},number(last.close,digits)));
  // Crosshair: vertical line through both panes, horizontal price line and axis label.
  const cross=svgNode('g',{visibility:'hidden'}), vline=svgNode('line',{y1:top,y2:height-axis,stroke:colors.text,'stroke-width':.75,'stroke-dasharray':'3 3'});
  const hline=svgNode('line',{x1:left,x2:width-right,stroke:colors.text,'stroke-width':.75,'stroke-dasharray':'3 3'});
  const tag=svgNode('rect',{x:width-right+2,width:right-2,height:16,fill:colors.text}), tagText=svgNode('text',{x:width-right+6,fill:colors.labelText,'font-size':10,'font-family':MONO});
  cross.append(vline,hline,tag,tagText);svg.append(cross);
  let index=bars.length-1;
  const place=(i,price=null)=>{
    index=Math.max(0,Math.min(bars.length-1,i));const bar=bars[index],value=price??bar.close,py=y(value);
    vline.setAttribute('x1',x(index));vline.setAttribute('x2',x(index));hline.setAttribute('y1',py);hline.setAttribute('y2',py);
    tag.setAttribute('y',py-8);tagText.setAttribute('y',py+3);tagText.textContent=number(value,digits);
    cross.setAttribute('visibility','visible');legend(bar,series.get(bar.time),bars[index-1],digits,show);
    pinned={symbol:state.market.symbol,time:bar.time};
  };
  const reset=()=>{pinned=null;cross.setAttribute('visibility','hidden');legend(last,series.get(last.time),bars.at(-2),digits,show);};
  const restore=pinned&&pinned.symbol===state.market.symbol?bars.findIndex(bar=>bar.time===pinned.time):-1;
  if(restore>=0)place(restore);else reset();
  const hit=svgNode('rect',{x:left,y:top,width:pw,height:height-axis-top,fill:'transparent'});svg.append(hit);
  hit.addEventListener('pointermove',event=>{
    const rect=svg.getBoundingClientRect(),px=(event.clientX-rect.left)*width/rect.width,py=(event.clientY-rect.top)*height/rect.height;
    const price=py<=priceBottom?high-(py-top)/ph*(high-low):null;
    place(Math.floor((px-left)/pw*bars.length),price);
  });
  hit.addEventListener('pointerleave',reset);
  target.onkeydown=event=>{
    const step={ArrowLeft:-1,ArrowRight:1}[event.key];
    if(step){event.preventDefault();place((cross.getAttribute('visibility')==='visible'?index:bars.length-1)+step);}
    else if(event.key==='Home'){event.preventDefault();place(0);}
    else if(event.key==='End'){event.preventDefault();place(bars.length-1);}
    else if(event.key==='Escape'){reset();}
  };
  target.onblur=reset;
  text('chart-context',`${follow?'Replay window':'History'}: ${bars.length} of ${all.length} bars, replay cursor at ${cursor}${ci<0?' (outside this window)':''}. ${state.market.source.kind==='synthetic'?'Synthetic sample, not a live quote.':'Verify bid data and UTC provenance.'}`);
  table('ohlc-table','Latest dataset candles (UTC)',[{label:'Time',value:b=>date(b.time,true)},{label:'Open',value:b=>number(b.open,digits)},{label:'High',value:b=>number(b.high,digits)},{label:'Low',value:b=>number(b.low,digits)},{label:'Close',value:b=>number(b.close,digits)}],bars.slice(-6));
}
export function forecastChart(state) {
  const target=document.getElementById('forecast-chart'),f=state.forecast;
  if(!target||!target.clientWidth)return;
  if(!f||f.symbol!==state.market.symbol){target.replaceChildren();return;}
  const history=state.market.candles.slice(-48),h=200,{width,svg}=frame(target,h,`Kronos ${f.model} forecast for ${f.symbol}: last ${history.length} closes, then the median and 10th–90th percentile band of ${f.samples} sampled paths.`);
  const left=4,right=70,top=12,bottom=24,pw=width-left-right,ph=h-top-bottom,total=history.length+f.path.length,digits=state.market.spec.digits;
  const values=[...history.map(b=>b.close),...f.path.flatMap(p=>[p.p10,p.p90])];
  let min=Math.min(...values),max=Math.max(...values);const pad=(max-min||max*.001)*.12;min-=pad;max+=pad;
  const x=i=>left+pw*i/Math.max(1,total-1),y=v=>top+(max-v)/(max-min)*ph;
  for(let i=0;i<4;i++){const v=min+(max-min)*i/3;svg.append(svgNode('line',{x1:left,y1:y(v),x2:width-right,y2:y(v),stroke:colors.grid}));svg.append(svgNode('text',{x:width-right+8,y:y(v)+4,fill:colors.muted,'font-size':10,'font-family':MONO},number(v,digits)));}
  const n=history.length,band=[...f.path.map((p,i)=>`${x(n+i)},${y(p.p90)}`),...[...f.path].reverse().map((p,i)=>`${x(n+f.path.length-1-i)},${y(p.p10)}`)];
  svg.append(svgNode('polygon',{points:`${x(n-1)},${y(history.at(-1).close)} ${band.join(' ')}`,fill:colors.band,opacity:.08}));
  svg.append(svgNode('polyline',{points:history.map((b,i)=>`${x(i)},${y(b.close)}`).join(' '),fill:'none',stroke:colors.text,'stroke-width':1.4}));
  svg.append(svgNode('polyline',{points:[`${x(n-1)},${y(history.at(-1).close)}`,...f.path.map((p,i)=>`${x(n+i)},${y(p.median)}`)].join(' '),fill:'none',stroke:colors.text,'stroke-width':1.6,'stroke-dasharray':'4 3'}));
  svg.append(svgNode('line',{x1:x(n-1),y1:top,x2:x(n-1),y2:h-bottom,stroke:colors.muted,'stroke-dasharray':'2 3'}));
  svg.append(svgNode('text',{x:x(n-1)+4,y:h-8,fill:colors.muted,'font-size':10,'font-family':MONO},'forecast'));
}
export function equityChart(curve) {
  const target=document.getElementById('equity-chart'); if(!target.clientWidth || !curve?.length)return;
  const h=190,{width,svg}=frame(target,h,'Backtest closing equity in USD. One closing point per bar; opening drawdown marks are reflected in the metric separately.');
  const right=70,left=4,top=16,bottom=26,pw=width-left-right,ph=h-top-bottom;
  let min=Math.min(...curve.map(x=>x.equity)),max=Math.max(...curve.map(x=>x.equity));const padding=(max-min||Math.max(1,max*.001))*.15;min-=padding;max+=padding;
  const x=i=>left+pw*i/Math.max(1,curve.length-1),y=value=>top+(max-value)/(max-min)*ph;
  for(let i=0;i<4;i++){const value=min+(max-min)*i/3;svg.append(svgNode('line',{x1:left,y1:y(value),x2:width-right,y2:y(value),stroke:colors.grid}));svg.append(svgNode('text',{x:width-right+8,y:y(value)+4,fill:colors.muted,'font-size':10,'font-family':MONO},number(value,2)));}
  const points=curve.map((p,i)=>`${x(i)},${y(p.equity)}`).join(' ');
  svg.append(svgNode('polygon',{points:`${left},${h-bottom} ${points} ${width-right},${h-bottom}`,fill:colors.fill}));
  svg.append(svgNode('polyline',{points,stroke:colors.text,'stroke-width':1.5,fill:'none'}));
  svg.append(svgNode('text',{x:left,y:h-5,fill:colors.muted,'font-size':10,'font-family':MONO},date(curve[0].time,true)));
  if(width>380)svg.append(svgNode('text',{x:width-right,y:h-5,'text-anchor':'end',fill:colors.muted,'font-size':10,'font-family':MONO},date(curve.at(-1).time,true)));
}
