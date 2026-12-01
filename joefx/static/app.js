import {$,node,text,number,money,feedback} from './ui.js';
import {renderState,renderNews,renderRisk,renderBridge,renderAgentResponse,renderScanner,renderSize,instrumentOption} from './views.js';
import {priceChart,equityChart,forecastChart} from './charts.js';

let state=null,csrf='',hosted=false,range=60,follow=false,requestSerial=0,actionBusy=false,activeView='overview',lastScan=null;
const indicators={ema20:true,ema50:true,rsi:true};
const views={overview:'Market overview',lab:'Strategy lab',scanner:'Instrument scanner',news:'News & events',agent:'Agent',risk:'Risk & ledger',integrations:'MetaTrader integrations'};

async function bootstrap() {
  const response=await fetch('/api/bootstrap',{credentials:'same-origin',cache:'no-store'});
  if(!response.ok)throw new Error('Cannot establish the local browser session.');
  const session=await response.json();csrf=session.csrf_token;hosted=session.hosted===true;document.body.dataset.hosted=String(hosted);
}
async function api(path,body,renew=true,retry=false) {
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),45000),method=body===undefined?'GET':'POST';
  try {
    const response=await fetch(path,{method,credentials:'same-origin',cache:'no-store',signal:controller.signal,
      headers:body===undefined?{}:{'Content-Type':'application/json','X-CSRF-Token':csrf},...(body===undefined?{}:{body:JSON.stringify(body)})});
    let csrfRefused=false;
    if(response.status===403&&renew){try{csrfRefused=String((await response.clone().json()).detail||'').includes('CSRF');}catch{}}
    if((response.status===401||csrfRefused)&&renew) {
      await bootstrap();
      // Reads and idempotent safety actions (stop, disarm) retry once; other actions ask the operator.
      if(method==='GET'||retry)return api(path,body,false,false);
      throw new Error('Your local session was renewed. Review the current state and submit the action again.');
    }
    let data;try{data=await response.json();}catch{throw new Error(`Local server returned an unreadable response (${response.status}).`);}
    if(!response.ok) {
      const issues=data.issues?.map(issue=>`${issue.location.join('.')}: ${issue.message}`).join(' · ');
      throw new Error(issues||data.detail||`Local request failed (${response.status}).`);
    }
    return data;
  } catch(error) {
    if(error.name==='AbortError')throw new Error('Request interrupted. Refresh state before trying the action again; it may already have completed.');
    throw error;
  } finally {clearTimeout(timer);}
}
async function refresh() {
  const serial=++requestSerial,data=await api('/api/state');
  if(serial!==requestSerial)return;
  const previous=state?.market.symbol;state=data;lastRefreshAt=Date.now();
  renderState(state,range,follow,previous);renderScanner(state,lastScan);
  $('#loading').hidden=true;$('#panels').hidden=false;$('#main-content').setAttribute('aria-busy','false');$('#connection-error').hidden=true;
  redrawCharts();scheduleSize();
}
async function perform(button,task,message,{priority=false}={}) {
  if(actionBusy&&!priority){feedback('Another local action is still running. Wait for its result before starting a new experiment.','error');return;}
  if(!priority)actionBusy=true;
  const wasDisabled=button?.disabled;
  if(button){button.disabled=true;button.setAttribute('aria-busy','true');}
  try {
    const result=await task();await refresh();
    feedback(typeof message==='function'?message(result):message);return result;
  } catch(error) {feedback(error.message,'error');}
  finally {
    if(button){button.disabled=wasDisabled;button.removeAttribute('aria-busy');}
    if(!priority)actionBusy=false;
    if(state){renderRisk(state);renderBridge(state);}
  }
}
function redrawCharts() {
  requestAnimationFrame(()=>{if(!state)return;if(activeView==='overview'){priceChart(state,range,follow,indicators);forecastChart(state);}if(activeView==='lab'&&state.backtest)equityChart(state.backtest.equity_curve);});
}
function showView(key,focus=true) {
  if(!(key in views))key='overview';
  if(key!==activeView)$('#feedback').hidden=true; // a result belongs to the view that produced it
  activeView=key;
  for(const [name] of Object.entries(views))document.getElementById(`view-${name}`).hidden=name!==key;
  for(const button of document.querySelectorAll('[data-view]')) {if(button.dataset.view===key)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');}
  text('page-title',views[key]);
  document.title=`${views[key]} · JoeFX`;
  if(focus)$('#page-title').focus({preventScroll:true});
  redrawCharts();if(key==='overview')scheduleSize();
}
for(const button of document.querySelectorAll('[data-view],[data-open-view]'))button.addEventListener('click',()=>{const key=button.dataset.view||button.dataset.openView;location.hash=key;showView(key);});
window.addEventListener('hashchange',()=>showView(location.hash.slice(1)));
showView(location.hash.slice(1)||'overview',false);
for(const button of document.querySelectorAll('[data-range]'))button.addEventListener('click',()=>{
  range=Number(button.dataset.range);for(const item of document.querySelectorAll('[data-range]'))item.setAttribute('aria-pressed',String(item===button));redrawCharts();
});
$('#follow-replay').addEventListener('click',()=>{follow=!follow;$('#follow-replay').setAttribute('aria-pressed',String(follow));redrawCharts();});
for(const button of document.querySelectorAll('[data-indicator]'))button.addEventListener('click',()=>{
  const key=button.dataset.indicator;indicators[key]=!indicators[key];button.setAttribute('aria-pressed',String(indicators[key]));redrawCharts();
});
const observer=new ResizeObserver(redrawCharts);observer.observe($('#price-chart'));observer.observe($('#equity-chart'));

function form(id,handler) {const element=document.getElementById(id);element.addEventListener('submit',event=>{event.preventDefault();if(element.reportValidity())handler(element,event.submitter||element.querySelector('[type="submit"]'));});}
form('sample-form',(element,button)=>perform(button,()=>api('/api/market/sample',{symbol:$('#sample-symbol').value}),'Synthetic sample loaded. Paper experiment reset and demo execution disarmed.'));
form('backtest-form',(element,button)=>perform(button,()=>{
  const data={strategy:$('#strategy').value,symbol:state.market.symbol,starting_cash:Number($('#lab-cash').value),commission_per_lot:Number($('#lab-commission').value),risk_pct:Number($('#lab-risk').value)};
  if(instrumentOption(state,state.market.symbol)?.cost_basis==='price'){data.spread_price=Number($('#lab-spread').value);data.slippage_price=Number($('#lab-slippage').value);}
  else{data.spread_pips=Number($('#lab-spread').value);data.slippage_pips=Number($('#lab-slippage').value);}
  return api('/api/backtest',data);
},result=>`Backtest completed: ${result.trade_count} realized trades, ${result.rejected_trade_count} skipped entries.${result.paper_experiment_reset?' Candidate changed; paper experiment reset.':''} Results do not establish an edge.`));
form('csv-form',(element,button)=>perform(button,async()=>{
  const file=$('#csv-file').files[0];if(!file)throw new Error('Choose a CSV file first.');
  if(file.size>1800000)throw new Error('CSV file is too large. Use at most 1.8 MB of closed H1 data.');
  const data={csv:await file.text(),symbol:$('#csv-symbol').value},raw=$('#csv-spec').value.trim();
  if(raw){try{data.spec=JSON.parse(raw);}catch{throw new Error('Contract metadata must be valid JSON. No dataset was imported.');}}
  return api('/api/market/import',data);
},result=>`${result.bars} CSV candles imported. Verify their bid prices, UTC timestamps and contract provenance.`));
$('#use-terminal').addEventListener('click',()=>perform($('#use-terminal'),()=>api('/api/market/use-terminal',{}),'Observed terminal history and metadata imported into research. Paper reset; bridge disarmed.'));
for(const button of document.querySelectorAll('[data-paper]'))button.addEventListener('click',()=>{
  if(button.dataset.paper==='step')perform(button,()=>api('/api/paper/step',{}),result=>result.complete?'Replay is complete. Reset the paper experiment to run it again.':`Advanced one historical candle. Cursor ${result.cursor??state.paper.cursor}; scope: paper only.`);
  else {const enabled=!state.agent.automation;perform(button,()=>api('/api/automation',{enabled}),enabled?'Paper replay enabled: one historical H1 candle every two seconds.':'Paper replay paused.');}
});
form('paper-reset-form',(element,button)=>perform(button,()=>api('/api/paper/reset',{equity:Number($('#paper-cash').value)}),'Paper experiment reset. No broker balance or loss latch was changed.'));
$('#risk-form').addEventListener('input',()=>$('#risk-dirty').hidden=false);
form('risk-form',(element,button)=>perform(button,async()=>{
  const values=Object.fromEntries([...new FormData(element)].map(([key,value])=>[key,Number(value)]));
  const result=await api('/api/risk',values);$('#risk-dirty').hidden=true;return result;
},'Risk policy saved for future decisions. Demo execution disarmed; native backstops remain independent.'));
$('#emergency-stop').addEventListener('click',()=>perform($('#emergency-stop'),()=>api('/api/emergency-stop',{},true,true),'Emergency stop latched. New entries stopped; existing broker/manual positions were not liquidated.',{priority:true}));
form('stop-reset-form',(element,button)=>perform(button,async()=>{
  const result=await api('/api/emergency-reset',{confirmation:$('#stop-phrase').value});$('#stop-phrase').value='';return result;
},'Local stop cleared. Automation stays off; broker loss latches and unresolved intents remain intact.'));

$('#refresh-news').addEventListener('click',()=>perform($('#refresh-news'),()=>api('/api/news/refresh',{}),result=>`Publisher refresh finished. ${result.providers.filter(p=>p.status==='ok').length}/${result.providers.length} feeds available; publication dates and provider errors are shown.`));
for(const id of ['news-search','news-tone'])document.getElementById(id).addEventListener('input',()=>{if(state)renderNews(state);});
form('headline-form',(element,button)=>perform(button,async()=>{
  const article=await api('/api/news/analyze',{headline:$('#headline').value,source:$('#headline-source').value});
  const result=$('#headline-result');result.hidden=false;result.replaceChildren(node('strong',`${article.sentiment.label.toUpperCase()} · text score ${number(article.sentiment.score,2)}`),node('p',article.interpretation),node('p','Manual source and publication date are not independently verified.'));
  return article;
},'Headline analyzed as untrusted text. No order authority was granted.'));
form('calendar-form',(element,button)=>perform(button,()=>{
  let events;try{events=JSON.parse($('#calendar-json').value);}catch{throw new Error('Enter a valid JSON array of scheduled events.');}
  if(!Array.isArray(events))throw new Error('Scheduled events must be a JSON array.');
  return api('/api/calendar/import',{events});
},result=>`${result.count} scheduled events imported. Coverage remains unverified; actual and consensus values must use comparable units.`));

form('forecast-form',(element,button)=>perform(button,()=>api('/api/forecast',{horizon:Number($('#forecast-horizon').value),samples:Number($('#forecast-samples').value)}),
  result=>`Kronos ${result.model}: ${result.headline}. Research output only; check its skill before giving it weight.`));
$('#forecast-evaluate').addEventListener('click',()=>perform($('#forecast-evaluate'),()=>api('/api/forecast/evaluate',{}),result=>`${result.verdict} (skill ${result.skill_vs_naive}).`));
form('scan-form',(element,button)=>perform(button,async()=>{
  lastScan=await api('/api/scan',{equity:Number($('#scan-equity').value),include_backtests:$('#scan-backtests').checked});return lastScan;
},result=>`Scanned ${result.scanned} instruments: ${result.setup_count} setups, ${result.candidates.length} within the risk budget. A screen, not an order.`));
$('#scan-load-samples').addEventListener('click',()=>perform($('#scan-load-samples'),()=>api('/api/market/sample-all',{}),
  result=>`${result.added} synthetic samples stored in the scanner library${result.kept_real.length?`; kept your real data for ${result.kept_real.join(', ')}`:''}. The active lab dataset is unchanged.`));
$('#scan-board').addEventListener('click',event=>{
  const button=event.target.closest('[data-activate]');if(!button)return;
  openInstrument(button.dataset.activate,button,'lab');
});
for(const button of document.querySelectorAll('[data-prompt]'))button.addEventListener('click',()=>{$('#agent-message').value=button.dataset.prompt;$('#agent-message').focus();});
form('agent-form',(element,button)=>perform(button,async()=>{
  const message=$('#agent-message').value,result=await api('/api/agent/run',{message});renderAgentResponse(result,message);return result;
},'Bounded tools completed. Expand the trace to inspect their actual results.'));
$('#agent-message').addEventListener('keydown',event=>{if(event.ctrlKey&&event.key==='Enter'){event.preventDefault();$('#agent-form').requestSubmit();}});

let keyVisible=false;
$('#reveal-key').addEventListener('click',()=>{
  if(keyVisible){$('#bridge-key').value='';$('#bridge-key').type='password';$('#reveal-key').textContent='Reveal local key';$('#copy-key').disabled=true;keyVisible=false;return;}
  perform($('#reveal-key'),async()=>{
    const result=await api('/api/integration/key',{});$('#bridge-key').value=result.bridge_key;$('#bridge-key').type='text';$('#reveal-key').textContent='Hide local key';$('#copy-key').disabled=false;keyVisible=true;
  },'Local key revealed for terminal setup. Keep it private and out of source control.');
});
$('#copy-key').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('#bridge-key').value);feedback('Local bridge key copied. Keep it private.');}catch{feedback('Clipboard access is unavailable. Reveal and select the key to copy it manually.','error');}});
form('arm-form',(element,button)=>perform(button,()=>{
  const bridge=state.bridge;if(!bridge.connected||!bridge.account||!bridge.spec)throw new Error('No fresh observed terminal route.');
  return api('/api/integration/arm',{account_id:bridge.account.account_id,platform:bridge.account.platform,server:bridge.account.server,symbol:bridge.spec.symbol,confirmation:$('#arm-phrase').value});
},()=>{$('#arm-phrase').value='';return 'The matching observed demo route is armed. Independent server and native risk checks still control every entry.';}));
$('#disarm-demo').addEventListener('click',()=>perform($('#disarm-demo'),()=>api('/api/integration/disarm',{},true,true),'Demo entries disarmed. Existing protective stops remain with the broker.',{priority:true}));

// Fetch within the authenticated session before offering a browser download.
// This also gives expired sessions and server errors a useful, retryable surface.
for(const link of document.querySelectorAll('a[download]'))link.addEventListener('click',async event=>{
  event.preventDefault();
  if(link.getAttribute('aria-busy')==='true')return;
  link.setAttribute('aria-busy','true');
  try {
    let response=await fetch(link.href,{credentials:'same-origin',cache:'no-store'});
    if(response.status===401){await bootstrap();response=await fetch(link.href,{credentials:'same-origin',cache:'no-store'});}
    if(response.status!==200)throw new Error(`Download unavailable (${response.status}). Your browser or local security software may have blocked the file. Use the supplied source package, or retry in your normal browser.`);
    const platform=new URL(link.href).searchParams.get('platform');
    const filename=platform?`JoeFX-${platform}-integration.zip`:'joefx-research-export.json';
    const blob=await response.blob();
    if(!blob.size)throw new Error('The browser returned an empty download. No file was prepared. Retry in your normal browser or use the supplied source package.');
    const url=URL.createObjectURL(blob),anchor=document.createElement('a');
    anchor.href=url;anchor.download=filename;anchor.hidden=true;document.body.append(anchor);anchor.click();anchor.remove();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
    feedback(`${filename} prepared. Your browser controls where the file is saved.`);
  } catch(error){feedback(error.message,'error');}
  finally{link.removeAttribute('aria-busy');}
});

// ---- Live data stream (Server-Sent Events) --------------------------------
// The server pushes small notifications; the UI refetches /api/state only when
// a 'state' event says something changed. Polling is the fallback when the
// stream is down. Stream events are notifications only and carry no authority.
let stream=null,streamLive=false,refreshTimer=null,lastRefreshAt=0;
// One stream per browser, not per tab. Browsers allow about six HTTP/1.1
// connections per site; with one stream per tab, six tabs used every slot and
// no request from any tab (including Emergency stop) could reach the server.
// The tab holding a Web Lock owns the single EventSource and relays events to
// the other tabs over a BroadcastChannel; when it closes, another tab takes over.
const STREAM_LOCK='joefx-live-stream',channel=('BroadcastChannel' in window)?new BroadcastChannel(STREAM_LOCK):null;
let streamOwner=false,streamStarted=false,lastShared=0;
function setLive(live,label) {
  const next=label||(live?'Live':'Polling'),element=$('#stream-status');streamLive=live;
  if(streamOwner)channel?.postMessage({type:'_status',live,label:next});
  if(!element)return;
  element.dataset.live=String(live);
  // role=status announces each change once; skip identical updates so screen readers are not spammed.
  if($('#stream-status-text').textContent!==next)text('stream-status-text',next);
}
function scheduleRefresh() {
  if(refreshTimer)return;
  refreshTimer=setTimeout(()=>{refreshTimer=null;if(!actionBusy&&!document.hidden)refresh().catch(()=>{});},350);
}
function tick(id,value){const element=document.getElementById(id);if(!element)return;element.textContent=value;element.classList.remove('flash');void element.offsetWidth;element.classList.add('flash');}
function onQuote(raw) {
  const q=JSON.parse(raw).data,digits=q.digits??5;
  tick('live-quote-symbol',q.symbol);tick('live-quote-bid',number(q.bid,digits));tick('live-quote-ask',number(q.ask,digits));
  text('live-quote-meta',`${q.platform} · spread ${number(q.spread,digits)} · ${new Date(q.quote_time).toISOString().slice(11,19)} UTC`);
  $('#live-quote')?.removeAttribute('data-empty');
}
function onReplay(raw) {
  const r=JSON.parse(raw).data;
  text('live-replay',`${r.symbol} replay ${r.cursor}/${r.bars} · equity ${money(r.equity)}${r.side!=='hold'?` · ${r.side.toUpperCase()} setup${r.accepted?' taken':' skipped'}`:''}`);
}
const STREAM_EVENTS=['hello','state','library','quote','replay','forecast','scan'];
function dispatchStream(type,raw) {
  if(type==='hello'){setLive(true);scheduleRefresh();}
  else if(type==='state'||type==='library')scheduleRefresh();
  else if(type==='quote')onQuote(raw);
  else if(type==='replay')onReplay(raw);
  else if(type==='forecast'){const f=JSON.parse(raw).data;text('live-replay',`Kronos · ${f.symbol} · ${f.headline}`);scheduleRefresh();}
  else if(type==='scan'){const s=JSON.parse(raw).data;text('live-replay',`Scan · ${s.scanned} instruments · ${s.setup_count} setups · ${s.candidates} within budget`);}
}
function openStream() {
  if(!('EventSource' in window))return;
  stream?.close();stream=new EventSource('/api/stream');
  for(const type of STREAM_EVENTS)stream.addEventListener(type,event=>{dispatchStream(type,event.data);channel?.postMessage({type,raw:event.data});});
  stream.onerror=()=>{
    setLive(false,'Reconnecting');
    // CLOSED usually means the session expired (401): renew it, then reopen.
    if(stream.readyState===EventSource.CLOSED)setTimeout(()=>bootstrap().then(openStream).catch(()=>setLive(false,'Polling')),3000);
  };
}
function startStream() {
  if(streamStarted)return;streamStarted=true;
  if(channel&&navigator.locks) {
    channel.onmessage=({data})=>{
      if(streamOwner){if(data?.type==='_status?')channel.postMessage({type:'_status',live:streamLive,label:$('#stream-status-text')?.textContent});return;}
      lastShared=Date.now();
      if(data?.type==='_status')setLive(data.live,data.label);
      else if(STREAM_EVENTS.includes(data?.type))dispatchStream(data.type,data.raw);
    };
    // Granted to one tab at a time and held until that tab closes; the others wait in line.
    navigator.locks.request(STREAM_LOCK,()=>new Promise(()=>{streamOwner=true;openStream();}));
    channel.postMessage({type:'_status?'});
    // Timers in long-hidden tabs are throttled (to about once a minute), so silence alone does not
    // mean the owner is gone: ask it directly and only fall back to polling if nobody answers.
    let pinging=false;
    const checkOwner=()=>{
      if(streamOwner||pinging||Date.now()-lastShared<=30000)return;
      pinging=true;const askedAt=Date.now();channel.postMessage({type:'_status?'});
      setTimeout(()=>{pinging=false;if(lastShared<askedAt)setLive(false,'Polling');},3000);
    };
    setInterval(()=>{
      if(streamOwner)channel.postMessage({type:'_status',live:streamLive,label:$('#stream-status-text')?.textContent});
      else checkOwner();
    },10000);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)checkOwner();});
  } else {
    // No Web Locks/BroadcastChannel: one stream per tab, released while the tab is hidden.
    openStream();
    document.addEventListener('visibilitychange',()=>{
      if(document.hidden){stream?.close();stream=null;setLive(false,'Paused');}
      else if(!stream)openStream();
    });
  }
}

// Hosted research demo (Vercel): the server refuses the stream, terminal, arming and
// automation there, so say so up front and poll gently instead of streaming.
const HOSTED_POLL_MS=15000;
function showHosted() {
  $('#hosted-notice').hidden=false;text('brand-scope','Hosted research demo');
  $('#integration-controls').hidden=true;$('#hosted-integrations').hidden=false;
  text('footer-scope','Hosted demo · paper only · no terminal, no arming, no live orders');
  setLive(false,'Polling');
}
async function connect() {
  try{await bootstrap();await refresh();if(hosted)showHosted();else startStream();}
  catch(error){$('#connection-error').hidden=false;text('connection-error-text',error.message);text('local-status','Local server offline');$('#local-status').classList.add('offline');$('#loading').hidden=true;$('#main-content').setAttribute('aria-busy','false');}
}
$('#retry').addEventListener('click',()=>connect());
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!actionBusy)refresh().catch(()=>{});});
setInterval(()=>{
  if(document.hidden||actionBusy||!state)return;
  if(hosted&&Date.now()-lastRefreshAt<HOSTED_POLL_MS)return;
  // While streaming, only a slow safety refresh; otherwise poll every 4 s.
  if(streamLive&&Date.now()-lastRefreshAt<60000)return;
  refresh().catch(error=>{text('local-status','Connection interrupted');$('#local-status').classList.add('offline');$('#connection-error').hidden=false;text('connection-error-text',error.message);});
},4000);
connect();


// ---- Opening an instrument ------------------------------------------------------
// Activating a dataset restarts the paper experiment, clears the backtest, stops
// automation and disarms the demo route. Say so before discarding progress.
function progressSummary() {
  if(!state)return [];
  const p=state.paper,lost=[];
  if(p.equity_curve.length||p.trades.length||p.positions.length)lost.push(`the paper replay (${p.cursor}/${state.market.candles.length}, ${p.trades.length} closed, ${p.positions.length} open)`);
  if(state.backtest)lost.push('the current backtest');
  if(state.agent.automation)lost.push('running automation');
  if(state.bridge.armed)lost.push('the armed demo route');
  return lost;
}
function confirmDialog(title,body,ok) {
  const dialog=$('#confirm-dialog');text('confirm-title',title);text('confirm-body',body);text('confirm-ok',ok);
  return new Promise(resolve=>{dialog.returnValue='';dialog.addEventListener('close',()=>resolve(dialog.returnValue==='ok'),{once:true});dialog.showModal();$('#confirm-ok').focus();});
}
async function openInstrument(symbol,button,view=null) {
  if(!state)return;
  const row=(state.watchlist||[]).find(r=>r.symbol===symbol);
  if(row&&!row.kind){feedback(`No ${symbol} data yet. Load samples for missing instruments or import a CSV in Strategy lab.`,'error');return;}
  if(symbol===state.market.symbol){if(view){location.hash=view;showView(view);}return;}
  const lost=progressSummary();
  if(lost.length&&!await confirmDialog(`Open ${symbol}?`,`Opening ${symbol} resets ${lost.join(', ')}. The demo route is disarmed either way.`,`Open ${symbol}`)){refocus(button,symbol);return;}
  await perform(button,async()=>{const result=await api('/api/market/activate',{symbol});if(view){location.hash=view;showView(view);}return result;},
    result=>`${result.symbol} (${result.source}) opened. Paper experiment reset; demo execution disarmed.`);
  if(!view)refocus(button,symbol);
}
// A stream event can redraw the watchlist (or scanner board) while the dialog is
// open; the browser would then return focus to a detached row, i.e. to the page.
function refocus(opener,symbol) {
  const target=opener?.isConnected?opener:document.querySelector(`.wl-row[data-symbol="${symbol}"],[data-activate="${symbol}"]`);
  if(!target)return;
  if(target.classList.contains('wl-row'))for(const row of watchlist.querySelectorAll('.wl-row'))row.tabIndex=row===target?0:-1;
  target.focus();
}

// ---- Watchlist ------------------------------------------------------------------
const watchlist=$('#watchlist');
watchlist.addEventListener('click',event=>{const row=event.target.closest('.wl-row');if(row)openInstrument(row.dataset.symbol,row);});
watchlist.addEventListener('keydown',event=>{
  const rows=[...watchlist.querySelectorAll('.wl-row')],current=rows.indexOf(document.activeElement);if(current<0)return;
  const next={ArrowDown:current+1,ArrowUp:current-1,Home:0,End:rows.length-1}[event.key];
  if(next===undefined)return;
  event.preventDefault();const target=rows[Math.max(0,Math.min(rows.length-1,next))];
  for(const row of rows)row.tabIndex=row===target?0:-1;target.focus();
});
$('#watchlist-load').addEventListener('click',()=>perform($('#watchlist-load'),()=>api('/api/market/sample-all',{}),
  result=>`${result.added} labelled synthetic samples added${result.kept_real.length?`; your data kept for ${result.kept_real.join(', ')}`:''}. The open instrument is unchanged.`));
$('#watchlist-toggle').addEventListener('click',()=>{
  const panel=$('#watchlist-panel'),open=panel.dataset.open!=='true';panel.dataset.open=String(open);$('#watchlist-toggle').setAttribute('aria-expanded',String(open));
  if(open)panel.querySelector('.wl-row[tabindex="0"]')?.focus();
});

// ---- Position size (read-only; computed on the server) ----------------------------
let sizeKey='',sizeTimer=null,sizeEquityEdited=false;
function scheduleSize(force=false) {
  if(!state||activeView!=='overview')return;
  const equity=$('#size-equity');
  if(!sizeEquityEdited)equity.value=String(Math.round(state.account.equity*100)/100);
  const key=[state.market.symbol,state.market.candles.length,state.policy.risk_per_trade_pct,state.policy.max_total_risk_pct,equity.value,$('#size-atr').value,$('#size-side').value].join('|');
  if(!force&&key===sizeKey)return;
  clearTimeout(sizeTimer);
  sizeTimer=setTimeout(async()=>{
    if(!$('#size-form').checkValidity()){renderSize(null,'Enter a positive equity and a stop between 0.25 and 10 × ATR.');return;}
    sizeKey=key;
    const query=new URLSearchParams({equity:equity.value,stop_atr:$('#size-atr').value,side:$('#size-side').value});
    try{renderSize(await api(`/api/size?${query}`));}
    catch(error){sizeKey='';renderSize(null,error.message);}
  },250);
}
$('#size-equity').addEventListener('input',()=>{sizeEquityEdited=true;scheduleSize();});
for(const id of ['size-atr','size-side'])document.getElementById(id).addEventListener('input',()=>scheduleSize());
$('#size-form').addEventListener('submit',event=>{event.preventDefault();scheduleSize(true);});

// ---- Command palette and shortcuts ---------------------------------------------------
const palette=$('#palette'),paletteInput=$('#palette-input'),paletteList=$('#palette-list');
let paletteItems=[],paletteIndex=0;
function commands() {
  const items=Object.entries(views).map(([key,name])=>({label:name,kind:'view',run:()=>{location.hash=key;showView(key);}}));
  for(const row of state?.watchlist||[])items.push({label:`Open ${row.symbol}`,kind:row.kind?`${row.name}${row.symbol===state.market.symbol?' · open':''}`:'no data',run:()=>openInstrument(row.symbol,null)});
  items.push({label:'Step one bar',kind:'paper replay',run:()=>document.querySelector('[data-paper="step"]').click()},
    {label:'Scan library',kind:'scanner',run:()=>{location.hash='scanner';showView('scanner');$('#scan-form').requestSubmit();}},
    {label:'Refresh news',kind:'news',run:()=>{location.hash='news';showView('news');$('#refresh-news').click();}},
    {label:'Emergency stop',kind:'safety',run:()=>$('#emergency-stop').click()});
  return items;
}
function renderPalette() {
  const query=paletteInput.value.trim().toLowerCase();
  paletteItems=commands().filter(item=>!query||`${item.label} ${item.kind}`.toLowerCase().includes(query)).slice(0,40);
  paletteIndex=Math.min(paletteIndex,Math.max(0,paletteItems.length-1));
  paletteList.replaceChildren(...paletteItems.map((item,i)=>{
    const li=node('li');li.id=`palette-option-${i}`;li.setAttribute('role','option');li.setAttribute('aria-selected',String(i===paletteIndex));
    li.append(node('span',item.label),node('span',item.kind,'kind'));li.addEventListener('click',()=>runPalette(i));return li;
  }));
  if(!paletteItems.length)paletteList.append(node('li','No matches','muted'));
  paletteInput.setAttribute('aria-activedescendant',paletteItems.length?`palette-option-${paletteIndex}`:'');
  paletteList.querySelector('[aria-selected="true"]')?.scrollIntoView({block:'nearest'});
}
function openPalette() {if(palette.open||!state)return;paletteInput.value='';paletteIndex=0;renderPalette();palette.showModal();paletteInput.focus();}
function runPalette(i) {const item=paletteItems[i];if(!item)return;palette.close();item.run();}
paletteInput.addEventListener('input',()=>{paletteIndex=0;renderPalette();});
paletteInput.addEventListener('keydown',event=>{
  if(event.key==='ArrowDown'||event.key==='ArrowUp'){event.preventDefault();paletteIndex=(paletteIndex+(event.key==='ArrowDown'?1:-1)+paletteItems.length)%Math.max(1,paletteItems.length);renderPalette();}
  else if(event.key==='Enter'){event.preventDefault();runPalette(paletteIndex);}
});
palette.addEventListener('click',event=>{if(event.target===palette)palette.close();});
$('#palette-open').addEventListener('click',openPalette);
// Ctrl/Cmd+K only: single-character shortcuts would need an off switch (WCAG 2.1.4).
document.addEventListener('keydown',event=>{
  if((event.ctrlKey||event.metaKey)&&!event.altKey&&event.key.toLowerCase()==='k'){event.preventDefault();openPalette();}
});
