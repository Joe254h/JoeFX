import {date, number, text, table} from './ui.js';
const NS = 'http://www.w3.org/2000/svg';
function svgNode(name, attrs = {}, content = '') {
  const element = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  if (content) element.textContent = content;
  return element;
}
// Roles: up/down = candle direction only; ema20/ema50 = series only; cursor = live replay position.
const colors = {grid:'#e8e7eb', muted:'#686570', text:'#302a32', up:'#0a7a4a', down:'#c42b3b', ema20:'#4b3e49', ema50:'#a27429', cursor:'#763b4e', fill:'#f0edf0', label:'#4c2937', labelText:'#ffffff'};
const MONO = "'IBM Plex Mono',ui-monospace,Consolas,monospace";
function frame(target, height, label) {
  const width = Math.max(220, target.clientWidth), svg = svgNode('svg', {viewBox:`0 0 ${width} ${height}`, 'aria-hidden':'true'});
  target.setAttribute('aria-label', label); target.replaceChildren(svg);
  return {width, svg};
}
export function priceChart(state, range = 60, follow = false) {
  const target = document.getElementById('price-chart');
  if (!target.clientWidth || !state?.market?.candles?.length) return;
  const all = state.market.candles, cursor = state.paper.cursor, end = follow ? Math.min(cursor, all.length) : all.length;
  const bars = all.slice(Math.max(0, end-range), end), digits = state.market.spec.digits, height = target.clientHeight || 300;
  const {width, svg} = frame(target, height, `${state.market.symbol} research bid candles, ${bars.length} H1 bars, UTC. ${state.market.source.label}`);
  const left=5, right=Math.min(75,width*.25), top=17, bottom=35, pw=width-left-right, ph=height-top-bottom;
  const series = new Map(state.market.analysis.series.map(row => [row.time,row]));
  const lows = bars.flatMap(bar => [bar.low, series.get(bar.time)?.ema20, series.get(bar.time)?.ema50]).filter(Number.isFinite);
  const highs = bars.flatMap(bar => [bar.high, series.get(bar.time)?.ema20, series.get(bar.time)?.ema50]).filter(Number.isFinite);
  let low=Math.min(...lows), high=Math.max(...highs), padding=(high-low || high*.001)*.12; low-=padding; high+=padding;
  const x=i=>left+pw*(i+.5)/bars.length, y=value=>top+(high-value)/(high-low)*ph;
  for(let i=0;i<5;i++) {
    const value=low+(high-low)*i/4, py=y(value);
    svg.append(svgNode('line',{x1:left,y1:py,x2:width-right,y2:py,stroke:colors.grid,'stroke-width':1}));
    svg.append(svgNode('text',{x:width-right+8,y:py+4,fill:colors.muted,'font-size':10,'font-family':MONO},number(value,digits)));
  }
  const ticks=width<400?2:width<650?3:4;
  for(let i=0;i<ticks;i++) {
    const index=Math.round((bars.length-1)*i/(ticks-1)), px=x(index);
    const stamp=new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',day:'2-digit',month:'short',hour:'2-digit',hourCycle:'h23'}).format(new Date(bars[index].time));
    svg.append(svgNode('text',{x:Math.max(5,Math.min(width-right-66,px-25)),y:height-10,fill:colors.muted,'font-size':10,'font-family':MONO},stamp));
  }
  const candleWidth=Math.max(1,Math.min(8,pw/bars.length*.58));
  bars.forEach((bar,i)=>{
    const color=bar.close>=bar.open?colors.up:colors.down;
    svg.append(svgNode('line',{x1:x(i),y1:y(bar.high),x2:x(i),y2:y(bar.low),stroke:color,'stroke-width':1}));
    svg.append(svgNode('rect',{x:x(i)-candleWidth/2,y:Math.min(y(bar.open),y(bar.close)),width:candleWidth,height:Math.max(1,Math.abs(y(bar.close)-y(bar.open))),fill:color}));
  });
  for(const [key,color] of [['ema20',colors.ema20],['ema50',colors.ema50]]) {
    const points=bars.map((bar,i)=>{const value=series.get(bar.time)?.[key];return Number.isFinite(value)?`${x(i)},${y(value)}`:null;}).filter(Boolean);
    if(points.length) svg.append(svgNode('polyline',{points:points.join(' '),fill:'none',stroke:color,'stroke-width':1.25}));
  }
  const cursorTime=all[Math.max(0,Math.min(cursor-1,all.length-1))].time, ci=bars.findIndex(bar=>bar.time===cursorTime);
  if(ci>=0) svg.append(svgNode('line',{x1:x(ci),y1:top,x2:x(ci),y2:height-bottom,stroke:colors.cursor,'stroke-width':1.5}));
  const last=bars.at(-1), lastY=y(last.close);
  svg.append(svgNode('line',{x1:left,y1:lastY,x2:width-right,y2:lastY,stroke:colors.label,'stroke-width':.75,'stroke-dasharray':'2 3'}));
  svg.append(svgNode('rect',{x:width-right+3,y:lastY-9,width:right-5,height:18,fill:colors.label}));
  svg.append(svgNode('text',{x:width-right+8,y:lastY+3,fill:colors.labelText,'font-size':10,'font-family':MONO,'font-weight':500},number(last.close,digits)));
  const cross=svgNode('g',{'visibility':'hidden'}), line=svgNode('line',{y1:top,y2:height-bottom,stroke:colors.muted,'stroke-dasharray':'2 3'});
  const tip=svgNode('text',{x:left+4,y:11,fill:colors.text,'font-size':10,'font-family':MONO}); cross.append(line,tip);svg.append(cross);
  const hit=svgNode('rect',{x:left,y:top,width:pw,height:ph,fill:'transparent'}); svg.append(hit);
  hit.addEventListener('pointermove',event=>{const rect=svg.getBoundingClientRect(),px=(event.clientX-rect.left)*width/rect.width,index=Math.max(0,Math.min(bars.length-1,Math.floor((px-left)/pw*bars.length))),bar=bars[index];line.setAttribute('x1',x(index));line.setAttribute('x2',x(index));tip.textContent=`${date(bar.time,true)} · O ${number(bar.open,digits)} H ${number(bar.high,digits)} L ${number(bar.low,digits)} C ${number(bar.close,digits)}`;cross.setAttribute('visibility','visible');});
  hit.addEventListener('pointerleave',()=>cross.setAttribute('visibility','hidden'));
  text('chart-context',`${follow?'Replay window':'Research history'} · ${bars.length} of ${all.length} bars · replay cursor ${cursor}/${all.length} at ${date(cursorTime,true)}${ci<0?' (outside this chart window)':''}. ${state.market.source.kind==='synthetic'?'Synthetic example, not a live quote.':'Independently verify bid data and UTC provenance.'}`);
  table('ohlc-table','Latest dataset candles · UTC',[{label:'Time',value:b=>date(b.time,true)},{label:'Open',value:b=>number(b.open,digits)},{label:'High',value:b=>number(b.high,digits)},{label:'Low',value:b=>number(b.low,digits)},{label:'Close',value:b=>number(b.close,digits)}],bars.slice(-6));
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
  svg.append(svgNode('polygon',{points:`${x(n-1)},${y(history.at(-1).close)} ${band.join(' ')}`,fill:'#3567b8',opacity:.14}));
  svg.append(svgNode('polyline',{points:history.map((b,i)=>`${x(i)},${y(b.close)}`).join(' '),fill:'none',stroke:colors.text,'stroke-width':1.4}));
  svg.append(svgNode('polyline',{points:[`${x(n-1)},${y(history.at(-1).close)}`,...f.path.map((p,i)=>`${x(n+i)},${y(p.median)}`)].join(' '),fill:'none',stroke:colors.ema50,'stroke-width':1.6,'stroke-dasharray':'4 3'}));
  svg.append(svgNode('line',{x1:x(n-1),y1:top,x2:x(n-1),y2:h-bottom,stroke:colors.muted,'stroke-dasharray':'2 3'}));
  svg.append(svgNode('text',{x:x(n-1)+4,y:h-8,fill:colors.muted,'font-size':10,'font-family':MONO},'forecast →'));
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
