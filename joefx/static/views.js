import {$,node,text,number,money,percent,human,date,tag,safeLink,empty,definitions,table,signed,shortDetail} from './ui.js';
import {priceChart,equityChart} from './charts.js';

function auditSummary(record) {
  const value=record.detail;
  if(value===null||typeof value!=='object')return shortDetail(value,140);
  switch(record.event) {
    case 'synthetic_sample_loaded':return `${value.symbol} sample loaded; paper experiment reset`;
    case 'market_import':return `${value.bars} ${value.symbol} CSV candles imported`;
    case 'terminal_history_import':return `${value.bars} candles copied from ${value.platform} / ${value.server}`;
    case 'backtest':return `${human(value.strategy)} · ${value.bars} bars · ${money(value.starting_cash)} starting cash`;
    case 'candidate_changed':return `Strategy changed from ${human(value.from)} to ${human(value.to)}; paper reset`;
    case 'paper_reset':return `Paper ledger reset to ${money(value.equity)}; no broker effect`;
    case 'paper_automation':return `Historical paper replay ${value.enabled?'started':'paused'}`;
    case 'paper_entry':return `${human(value.side)} · ${number(value.volume,2)} simulated lots`;
    case 'paper_exit':return `${money(value.pnl)} realized · ${human(value.reason)}`;
    case 'risk_policy_updated':return `Entry risk ${percent(value.risk_per_trade_pct)} · daily loss ${percent(value.daily_loss_pct)}; bridge disarmed`;
    case 'calendar_import':return `${value.count} scheduled events imported; coverage unverified`;
    case 'news_refresh':return `${value.filter(x=>x.status==='ok').length} of ${value.length} publisher feeds available`;
    case 'intent_ack':return `Intent ${value.intent_id.slice(0,10)}… · ${human(value.status)} · code ${value.retcode}`;
    default:return 'Evidence recorded; inspect the audit ledger for full details';
  }
}

// Registry lookup for canonical ids and broker symbols with suffixes (GBPUSD.pro).
export function instrumentOption(state,symbol) {
  const upper=String(symbol||'').toUpperCase();
  if(upper.startsWith('XAUUSD247'))return undefined;
  return state.instrument_options.find(x=>x.id===upper)||state.instrument_options.find(x=>upper.startsWith(x.id));
}
const groupLabels={major:'Majors (USD pairs)',cross:'Crosses',metal:'Metals'};
function fillInstrumentSelect(select,options) {
  if(select.dataset.registry==='true')return;
  const groups=new Map();
  for(const option of options) {
    if(!groups.has(option.group)){const group=document.createElement('optgroup');group.label=groupLabels[option.group]||option.group;groups.set(option.group,group);}
    const item=document.createElement('option');item.value=option.id;item.textContent=`${option.id} · ${option.name}${option.demo_execution?'':' · research only'}`;
    groups.get(option.group).append(item);
  }
  select.replaceChildren(...groups.values());select.dataset.registry='true';
}

export function configureForms(state, previousSymbol) {
  fillInstrumentSelect($('#sample-symbol'),state.instrument_options);fillInstrumentSelect($('#csv-symbol'),state.instrument_options);
  const changed=previousSymbol!==state.market.symbol;
  if(changed) {
    const option=instrumentOption(state,state.market.symbol),metal=option.cost_basis==='price',costs=option.default_costs;
    text('spread-label',metal?'Spread (USD/oz)':'Spread (pips)');
    text('slippage-label',metal?'Slippage per leg (USD/oz)':'Slippage per leg (pips)');
    $('#lab-spread').value=metal?costs.spread_price:costs.spread_pips;
    $('#lab-slippage').value=metal?costs.slippage_price:costs.slippage_pips;
    $('#lab-spread').max=metal?'100':'50';$('#lab-slippage').max=metal?'100':'50';
    $('#lab-spread').step=metal?'0.001':'0.01';$('#lab-slippage').step=metal?'0.001':'0.01';
    $('#sample-symbol').value=state.market.symbol;$('#csv-symbol').value=state.market.symbol;
    const conversion={fixed:'P/L is already in USD.',inverse:'USD-base pair: P/L is converted to USD at each realised price.',static:`Cross: ${option.quote} P/L uses a static USD conversion, so results are approximate.`}[option.pnl_conversion];
    text('cost-help',metal?`${option.name.split(' /')[0]} costs are USD per ounce price differences. The contract and margin are reference assumptions until you import terminal metadata.`:`${option.id} costs use a ${option.pip_size} pip convention. ${conversion} Contract, spread, slippage and fees are reference assumptions.`);
  }
  if(!$('#risk-form').dataset.initialized) {
    for(const [key,value] of Object.entries(state.policy)) { const field=$(`#risk-form [name="${key}"]`);if(field)field.value=value; }
    $('#risk-form').dataset.initialized='true';
  }
  if(!previousSymbol) { $('#strategy').value=state.strategy;$('#paper-cash').value=state.paper.starting_cash; }
}

export function renderOverview(state,range,follow) {
  const market=state.market,paper=state.paper,spec=market.spec,bars=market.candles,last=bars.at(-1),prior=bars.at(-2),analysis=market.analysis;
  text('paper-equity',money(state.account.equity));
  text('paper-pnl',`${state.account.equity-paper.starting_cash>=0?'+':''}${money(state.account.equity-paper.starting_cash)} from ${money(paper.starting_cash)} simulated cash`);
  text('risk-budget',money(state.account.equity*state.policy.risk_per_trade_pct/100));
  text('risk-budget-note',`${number(state.policy.risk_per_trade_pct,2)}% nominal · minimum lots can block entries`);
  text('replay-progress',`${paper.cursor} / ${bars.length}`);
  text('replay-time',`${date(bars[Math.min(paper.cursor-1,bars.length-1)].time)}`);
  text('paper-exposure',`${paper.positions.length} ${paper.positions.length===1?'position':'positions'}`);
  text('exposure-note',paper.positions.length?`${number(paper.positions.reduce((sum,p)=>sum+p.volume,0),2)} simulated lots`:'No open simulated positions');
  text('chart-symbol',market.symbol);text('latest-price',number(last.close,spec.digits));
  const change=(last.close/prior.close-1)*100; text('price-change',`${change>=0?'+':''}${percent(change)} last bar`);$('#price-change').className=`mono small ${change<0?'negative':'positive'}`;
  text('chart-unit',instrumentOption(state,market.symbol)?.price_unit||'quote price');
  const decision=paper.last_decision,area=$('#decision-content');
  area.replaceChildren();
  if(!decision) {
    text('decision-badge','WAITING');$('#decision-badge').className='tag';
    area.append(node('h3','No replay decision yet','decision-title'),node('p','Advance the paper replay to inspect a closed-bar setup and its independent risk checks.'));
  } else {
    const risk=decision.risk,side=decision.signal?.side||'hold';
    text('decision-badge',risk?.accepted?'PAPER ELIGIBLE':risk?'SKIPPED':side.toUpperCase());
    $('#decision-badge').className=`tag ${risk&&!risk.accepted?'amber':risk?.accepted?'teal':''}`;
    area.append(node('h3',risk&&!risk.accepted?'Risk budget veto':side==='hold'?'Waiting for a setup':`${human(side)} setup observed`,'decision-title'));
    area.append(node('p',decision.reason||risk?.reasons?.join(' · ')||decision.signal?.reason||'No qualifying setup'));
    if(risk)area.append(node('p',`Budget ${money(risk.risk_budget)} · size ${number(risk.volume,2)} lots · stop-price estimate ${money(risk.risk_cash)}`,'small separated'));
    area.append(node('p',date(decision.time),'decision-time'));
  }
  const indicators=$('#indicator-grid');indicators.replaceChildren();
  for(const [name,value] of [['RSI 14',number(analysis.rsi14,1)],['ADX 14',number(analysis.adx14,1)],['ATR 14',number(analysis.atr14,spec.digits)],['Regime',human(analysis.regime)]]) { const dl=node('dl');dl.append(node('dt',name),node('dd',value));indicators.append(dl); }
  const recent=[...state.audit].reverse().slice(0,5);
  const cols=[{label:'Time (UTC)',value:r=>date(r.time),className:'mono'},{label:'Event',value:r=>human(r.event)},{label:'Detail',value:auditSummary}];
  table('recent-activity','Latest local events',cols,recent,'No activity yet. Load a sample or run a paper experiment.');
  priceChart(state,range,follow);
}

export function renderLab(state) {
  const spec=state.market.spec;
  definitions('lab-spec',[['Instrument',state.market.symbol],['Tick size',number(spec.tick_size,spec.digits)],['Tick value / lot',money(spec.tick_value)],['Minimum / step',`${spec.volume_min} / ${spec.volume_step} lots`],['Margin / lot',money(spec.margin_per_lot)],['Metadata',state.market.spec_basis]]);
  text('dataset-count',`${state.market.candles.length} H1 BARS`);
  $('#use-terminal').disabled=!state.bridge.connected;
  text('terminal-import-help',state.bridge.connected?`${state.bridge.account.platform} · ${state.bridge.spec?.symbol||'unknown symbol'} · verify the observed USD contract before import.`:'No terminal observed. Connect a desktop terminal to import its actual metadata.');
  const result=state.backtest;
  $('#backtest-empty').hidden=!!result;$('#backtest-result').hidden=!result;$('#backtest-result').dataset.ready=String(!!result);
  text('backtest-symbol',result?`${result.symbol} / ${result.strategy.toUpperCase()}`:'NOT RUN');
  if(!result)return;
  const metrics=$('#backtest-metrics');metrics.replaceChildren();
  for(const [label,value,className] of [['Net P/L',`${result.net_pnl>0?'+':''}${money(result.net_pnl)}`,result.net_pnl<0?'negative':'positive'],['Ending equity',money(result.ending_cash),''],['Observed drawdown',percent(result.max_drawdown_pct),''],['Realized trades',result.trade_count,''],['Rejected entries',result.rejected_trade_count,''],['Profit factor',result.profit_factor===null?'Not defined':number(result.profit_factor,2),'']]) {
    const cell=node('div');cell.append(node('span',label,'metric-name'),node('strong',value,className));metrics.append(cell);
  }
  const oos=result.validation.out_of_sample,validation=$('#validation-summary');validation.replaceChildren();
  const hold=node('div');hold.append(node('h3','Chronological holdout'),signed(oos.net_pnl),node('p',`${oos.bars} bars · ${oos.trade_count} trades · ${percent(oos.max_drawdown_pct)} observed drawdown`));
  const mc=node('div');mc.append(node('h3','Resampling diagnostic'),node('strong',result.monte_carlo.available?money(result.monte_carlo.ending_cash_p05):'Insufficient trades'),node('p',result.monte_carlo.available?'5th-percentile ending cash under IID resampling. Not a forecast.':result.monte_carlo.reason));validation.append(hold,mc);
  const warning=node('p',result.validation.warning,'small muted full-span');validation.append(warning);
  table('forward-table','Fixed-parameter forward reporting windows',[{label:'Window start (UTC)',value:r=>date(r.start,true)},{label:'Bars',value:r=>r.bars},{label:'Trades',value:r=>r.trade_count},{label:'Net P/L',value:r=>signed(r.net_pnl)},{label:'Observed DD',value:r=>percent(r.max_drawdown_pct)}],result.validation.walk_forward);
  text('backtest-assumptions',JSON.stringify({source:result.data_source,spec:result.spec,assumptions:result.assumptions,diagnostics:result.diagnostics,monte_carlo:result.monte_carlo},null,2));
  tradeTable('backtest-trades',result.trades,'Realized backtest trades',state.market.spec.digits);
  equityChart(result.equity_curve);
}

export function renderNews(state) {
  text('news-refresh-time',state.news.last_refresh?`Last request ${date(state.news.last_refresh)} · headline publication dates are separate.`:'No feed refresh yet. Refresh the fixed public publishers or analyze your own headline.');
  const providers=$('#provider-status');providers.replaceChildren();
  for(const source of state.news.registry) {
    const status=state.news.providers.find(p=>p.source===source.name),item=node('div','','provider-item');
    item.append(node('strong',source.name),tag(status?.status==='ok'?`${status.count} HEADLINES`:status?.status==='error'?'UNAVAILABLE':'NOT REFRESHED',status?.status==='ok'?'teal':status?.status==='error'?'amber':''));
    item.append(node('span',status?.error|| (status?date(status.checked_at,true):'Public RSS · no paid API'), 'small muted'));providers.append(item);
  }
  const term=$('#news-search').value.toLowerCase(),tone=$('#news-tone').value;
  const filtered=state.news.items.filter(item=>(!tone||item.sentiment.label===tone)&&`${item.headline} ${item.source} ${item.currencies.join(' ')}`.toLowerCase().includes(term));
  text('headline-count',`${filtered.length} ITEMS`);
  const list=$('#headline-list');list.replaceChildren();
  if(!filtered.length)empty(list,state.news.items.length?'No headlines match these filters.':'No headlines cached. Refresh publishers or analyze a manually supplied headline.');
  for(const item of filtered.slice(0,40)) {
    const article=node('article','','headline-item'),meta=node('div','','headline-meta'),published=item.published_at;
    const stale=published&&(Date.now()-Date.parse(published)>86400000||Date.parse(published)>Date.now());
    meta.append(node('strong',item.source),node('span',published?date(published,true):'Publication unverified'),tag(item.sentiment.label.toUpperCase(),item.sentiment.label==='positive'?'teal':item.sentiment.label==='negative'?'red':''));
    if(stale)meta.append(tag('STALE / CHECK DATE','amber'));
    const title=node('h3');title.append(safeLink(item.link,item.headline));
    article.append(meta,title,node('p',`${item.currencies.length?item.currencies.join(' · '):'No currency match'} · ${item.method} · text score ${number(item.sentiment.score,2)}${item.injection_warning?' · instruction-like text flagged; no order authority':''}`));list.append(article);
  }
  if(filtered.length>40)list.append(node('p',`Showing the first 40 of ${filtered.length}. Use search to narrow the list.`,'small muted separated'));
  const f=state.fundamentals;
  definitions('fundamental-context',[['Relevant instrument',f.instrument],['Scheduled blackout',f.blackout?'Active — '+f.blackout_events.join(', '):'No imported event active'],['Fresh relevant headlines',f.fresh_relevant_headlines],['Headline tone',f.headline_tone===null?'No fresh data':number(f.headline_tone,2)],['Tone disagreement',f.disagreement?'Present':'Not detected'],['Calendar coverage',f.calendar_coverage]]);
  const licensed=$('#licensed-sources');licensed.replaceChildren(node('p','Licensed / manual-only sources:'));
  for(const item of state.news.licensed_sources)licensed.append(node('p',`${item.name}: not connected`));
  text('calendar-status',f.blackout?'BLACKOUT ACTIVE':'COVERAGE UNVERIFIED');text('calendar-warning',f.calendar_warning);
  const official=$('#official-calendar-links');official.replaceChildren(...f.official_sources.map(source=>safeLink(source.url,source.name+' ↗')));
  table('calendar-table','Operator-imported economic events · UTC',[{label:'Event',value:r=>r.name},{label:'Release (UTC)',value:r=>date(r.time,true)},{label:'Currency / impact',value:r=>`${r.currency} / ${r.impact}`},{label:'Actual / consensus',value:r=>`${r.actual??'—'} / ${r.forecast??'—'}`},{label:'Surprise',value:r=>r.surprise??'—'},{label:'Source',value:r=>safeLink(r.source_url,'Official link ↗')}],state.calendar.events,'No events imported. Check the official schedules; coverage is incomplete.');
}

function tradeTable(id,rows,caption,digits=5) {
  table(id,caption,[{label:'Entry (UTC)',value:r=>date(r.entry_time,true)},{label:'Side / lots',value:r=>`${r.side} / ${r.volume}`},{label:'Entry → exit',value:r=>`${number(r.entry_price,digits)} → ${number(r.exit_price,digits)}`},{label:'Net P/L',value:r=>signed(r.pnl)},{label:'Exit reason',value:r=>human(r.exit_reason)}],[...rows].reverse().slice(0,80),'No realized simulated trades. Entries can be correctly skipped when minimum lots exceed the risk budget.');
}
export function renderRisk(state) {
  const costs=state.paper.costs,metal=instrumentOption(state,state.paper.symbol)?.cost_basis==='price';
  // At least two decimals, a third only when the value needs it (silver 0.035; gold 0.40).
  const cost=value=>number(value,Math.abs(value*100-Math.round(value*100))>1e-9?3:2);
  text('paper-cost-summary',`Paper replay costs (${state.paper.symbol}): spread ${cost(metal?costs.spread_price:costs.spread_pips)} ${metal?'USD/oz':'pips'}; slippage ${cost(metal?costs.slippage_price:costs.slippage_pips)} ${metal?'USD/oz':'pips'} per leg; commission ${money(costs.commission_per_lot)} per lot round trip. These stored paper assumptions are independent of editable Strategy lab inputs.`);
  text('automation-status',state.agent.automation?'REPLAY RUNNING':'PAUSED');
  for(const button of document.querySelectorAll('[data-paper="toggle"]')) {button.textContent=state.agent.automation?'Pause paper replay':'Start paper replay';button.disabled=state.kill_switch;}
  for(const button of document.querySelectorAll('[data-paper="step"]'))button.disabled=state.kill_switch;
  text('stop-status',state.kill_switch?'Emergency stop is latched. New entries and replay progression are stopped.':'No local emergency stop. Independent risk vetoes still apply.');
  const list=$('#readiness-checks');list.replaceChildren();
  for(const item of state.readiness.checks) {const row=node('div','','readiness-item');row.append(node('span',item.name),node('span',human(item.status)));list.append(row);}
  text('readiness-message',state.readiness.message);
  tradeTable('paper-trades',state.paper.trades,'Realized paper trades',state.paper.spec.digits);
  table('intent-ledger','Persisted broker intents',[{label:'Issued (UTC)',value:r=>date(r.leased_at,true)},{label:'ID / instrument',value:r=>`${r.intent_id.slice(0,12)}… / ${r.symbol}`},{label:'Side / lots',value:r=>`${r.side} / ${r.volume}`},{label:'State',value:r=>tag(r.status.toUpperCase(),r.status==='unknown'?'amber':r.status==='filled'?'teal':'')},{label:'Broker result',value:r=>`${r.retcode??'—'} · ${r.message||'Awaiting acknowledgement'}`}],[...state.bridge.commands].reverse().slice(0,60),'No broker intents issued. An observed terminal and explicit demo arm are required.');
  table('audit-trail','Local operator and tool audit',[{label:'Time (UTC)',value:r=>date(r.time,true)},{label:'Event',value:r=>human(r.event)},{label:'Evidence',value:r=>{const details=node('details');details.style.marginTop='0';details.style.paddingTop='0';details.style.border='0';details.append(node('summary',shortDetail(r.detail,80)),node('pre',typeof r.detail==='string'?r.detail:JSON.stringify(r.detail,null,2)));return details;}}],[...state.audit].reverse().slice(0,60));
}

export function renderBridge(state) {
  const bridge=state.bridge,account=bridge.account;
  text('bridge-mode',bridge.connected?(account.is_demo?'DEMO OBSERVED':'OBSERVATION ONLY'):'DISCONNECTED');
  $('#bridge-mode').className=`tag ${bridge.connected?'teal':''}`;
  definitions('observed-route',account?[['Platform',account.platform],['Account',`…${account.account_id.slice(-4)}`],['Broker server',account.server],['Broker symbol',bridge.spec?.symbol||'—'],['Account mode',account.is_demo?'Demo':'Real / observation only'],['Snapshot',date(bridge.last_seen,true)],['EA execution',bridge.execution_enabled?'Enabled for demo':'Off / independent guard'],['Arming',bridge.armed?'Explicitly armed':'Disarmed']]:[['Connection','Not observed'],['Demo execution charts','EURUSD / XAUUSD · H1 (other pairs: research import only)'],['Execution scope','USD demo only']]);
  const blockers=$('#bridge-blockers');blockers.replaceChildren();
  if(bridge.blockers.length) {const list=node('ul');for(const reason of bridge.blockers)list.append(node('li',reason));blockers.append(list);}
  if(account&&bridge.spec?.symbol&&state.market.spec.symbol!==bridge.spec.symbol)blockers.append(node('p',`Research dataset: ${state.market.symbol}. The observed terminal chart is ${bridge.spec.symbol}. Arming applies to the terminal chart.`));
  $('#arm-demo').disabled=!bridge.connected||!account?.is_demo||!bridge.execution_enabled||!!bridge.blockers.length||!!bridge.armed;
  $('#disarm-demo').disabled=!bridge.armed;
  renderObservedBroker(state);
}

function renderObservedBroker(state) {
  const {bridge,policy}=state,{account,spec,quote,baseline}=bridge;
  const cash=value=>`${number(value,2)} ${account?.currency||'account currency'}`;
  const age=quote?(Date.now()-Date.parse(quote.time))/1000:NaN;
  const fresh=Number.isFinite(age)&&age>=-2&&age<=policy.max_quote_age_seconds;
  text('broker-quote-status',quote?(fresh?'QUOTE FRESH':'STALE / INVALID TIME'):'NOT OBSERVED');
  $('#broker-quote-status').className=`tag ${quote?(fresh?'teal':'amber'):''}`;
  const units=(spec&&instrumentOption(state,spec.symbol)?.price_unit)||'quote price';
  definitions('broker-quote',quote&&spec?[
    ['Broker symbol',spec.symbol],['Price units',units],['Bid',number(quote.bid,spec.digits)],['Ask',number(quote.ask,spec.digits)],
    ['Observed spread',`${number(quote.ask-quote.bid,spec.digits)} ${units}`],['Actual tick time (UTC)',Number.isFinite(Date.parse(quote.time))?new Date(quote.time).toISOString():'Invalid timestamp'],
    ['Quote age',Number.isFinite(age)?`${number(age,1)} seconds · limit ${policy.max_quote_age_seconds}s`:'Invalid timestamp'],
    ['Snapshot received (UTC)',date(bridge.last_seen)],['Snapshot state',bridge.connected?'Fresh snapshot (server check)':'Disconnected or stale snapshot']
  ]:[['Connection','No quote or broker contract observed'],['Source','Terminal tick data only; separate from research candles']]);
  const tickCurrency=spec?.tick_value_currency==='ACCOUNT'?account?.currency||'account currency':spec?.tick_value_currency;
  definitions('broker-contract',spec?[
    ['Broker symbol',spec.symbol],['Quote digits / point',`${spec.digits} / ${spec.point}`],['Tick size (price)',String(spec.tick_size)],
    ['Tick value / lot',`${number(spec.tick_value,4)} ${tickCurrency}`],['Minimum / step / maximum',`${spec.volume_min} / ${spec.volume_step} / ${spec.volume_max} lots`],
    ['Minimum stop distance',`${spec.stops_level_points} points / ${number(spec.stops_level_points*spec.point,spec.digits)} price`],
    ['Estimated margin / lot',`${number(spec.margin_per_lot,2)} ${account?.currency||'account currency'}`]
  ]:[['Contract','No terminal metadata observed'],['Research references','Do not substitute the synthetic/CSV contract for this broker contract']]);
  const initialized=baseline?.initialized??(baseline?.peak_equity>0);
  text('broker-loss-status',!baseline?'NOT OBSERVED':baseline.locked?'LOSS LOCK LATCHED':!initialized?'UNINITIALIZED':'BASELINE INITIALIZED');
  $('#broker-loss-status').className=`tag ${baseline?.locked||baseline&&!initialized?'amber':''}`;
  definitions('broker-capital',account?[
    ['Broker account currency',account.currency],['Broker balance',cash(account.balance)],['Broker equity (floating included)',cash(account.equity)],['Broker free margin',cash(account.free_margin)],
    ['Loss baseline state',!baseline?'No baseline recorded':initialized?'Positive equity initialized':'Uninitialized · observation only'],
    ['Baseline day (UTC)',baseline?.day||'Not available'],['Day-start observed equity',baseline?cash(baseline.day_start_equity):'Not available'],['Peak observed equity',baseline?cash(baseline.peak_equity):'Not available'],
    ['Loss protection latch',baseline?.locked?baseline.lock_reason||'Latched':baseline?'Not latched; all entry checks still apply':'Not available'],
    ['Configured daily loss / drawdown',`${percent(policy.daily_loss_pct)} / ${percent(policy.max_drawdown_pct)}`],['Local emergency stop',state.kill_switch?'Latched':'Clear; does not clear broker loss locks']
  ]:[['Broker capital','No account observed; paper cash is separate'],['Loss protection','Requires an observed positive equity baseline']]);
  table('broker-positions','Positions reported by the terminal snapshot',[
    {label:'Ticket / symbol',value:r=>`${r.ticket} / ${r.symbol}`},{label:'Side / lots',value:r=>`${r.side} / ${r.volume}`},
    {label:'Protective stop',value:r=>r.stop_loss>0?String(r.stop_loss):'Unprotected (0)'},{label:'Magic',value:r=>r.magic},{label:'Broker comment',value:r=>r.comment||'—'}
  ],bridge.positions,account?'No positions reported by this snapshot. Absence alone does not resolve unknown intents.':'No terminal positions observed. Connect in observation mode first.');
}

export function renderForecast(state) {
  const status=state.forecast_status,f=state.forecast,e=state.forecast_eval,available=status?.available;
  for(const id of ['forecast-run','forecast-evaluate'])$('#'+id).disabled=!available;
  if(!available){
    text('forecast-status','NOT INSTALLED');$('#forecast-status').className='tag';
    text('forecast-headline',`Optional. Missing: ${status?.missing?.join(', ')||'unknown'}. ${status?.install||''}`);
    table('forecast-steps','Forecast',[],[],'Kronos is free and open-weights (MIT). It runs on CPU once PyTorch is installed.');
    text('forecast-warning','Forecasts are research output with no order authority.');definitions('forecast-eval',[]);return;
  }
  const stale=f&&f.symbol!==state.market.symbol;
  text('forecast-status',!f?'READY':stale?`OTHER SYMBOL · ${f.symbol}`:`${f.model.toUpperCase()} · ${f.samples} PATHS`);
  $('#forecast-status').className=`tag ${f&&!stale?'teal':''}`;
  text('forecast-headline',f?`${f.symbol}: ${f.headline}${f.data_source?.kind==='synthetic'?' · synthetic data (demonstration only)':''}`:'Ready. Run a forecast for the active dataset.');
  table('forecast-steps','Percentiles across sampled paths',[
    {label:'Ahead',value:r=>`${r.bars_ahead}h`},{label:'Bar (UTC)',value:r=>date(r.time,true)},
    {label:'P10',value:r=>number(r.p10,state.market.spec.digits),className:'mono num'},{label:'Median',value:r=>number(r.median,state.market.spec.digits),className:'mono num'},
    {label:'P90',value:r=>number(r.p90,state.market.spec.digits),className:'mono num'},{label:'Paths above last',value:r=>`${Math.round(r.prob_above_last_close*100)}%`,className:'mono num'},
    {label:'Median move',value:r=>r.median_move_atr==null?'—':`${r.median_move_atr>0?'+':''}${number(r.median_move_atr,2)} ATR`,className:'mono num'}],f&&!stale?f.steps:[],'No forecast for the active dataset yet.');
  definitions('forecast-eval',e?[['Skill check',e.verdict],['Skill vs no-change',e.skill_vs_naive==null?'—':number(e.skill_vs_naive,2)],['Direction hit rate',e.direction_hit_rate==null?'—':`${Math.round(e.direction_hit_rate*100)}%`],['80% band coverage',`${Math.round(e.band_coverage_80*100)}% (ideal ≈ 80%)`],['Cut points',`${e.cuts} × ${e.horizon}h on ${e.symbol}`]]:[['Skill check','Not run. A forecast that does not beat “no change” is noise.']]);
  text('forecast-warning',f?.warning||'Kronos output is a sampled model forecast, not a signal.');
}

export function renderAgentResponse(response,message) {
  const target=$('#agent-result');target.hidden=false;target.dataset.ready='true';target.replaceChildren(node('p',message,'user-message'),tag('no order authority','teal'),node('p',response.answer));
  for(const tool of response.tools) {const item=node('details');item.append(node('summary',tool.name),node('pre',JSON.stringify(tool.result,null,2)));target.append(item);}
  target.append(node('p',`${date(response.time)} · ${response.mode}`,'small muted separated'));
}

export function renderState(state,range,follow,previousSymbol) {
  configureForms(state,previousSymbol);renderForecast(state);
  text('local-status',document.body.dataset.hosted==='true'?'Hosted server online':'Local server online');$('#local-status').prepend(node('i','','status-dot'));$('#local-status').classList.remove('offline');
  text('terminal-status',state.bridge.connected?`${state.bridge.account.platform} · ${state.bridge.spec?.symbol} observed`:'Terminal disconnected');
  text('instrument-badge',`Research: ${state.market.symbol}`);$('#instrument-badge').className=`instrument-badge ${instrumentOption(state,state.market.symbol)?.kind==='metal'?'gold':''}`;
  text('source-badge',state.market.source.kind==='synthetic'?'Synthetic':state.market.source.kind==='csv'?'Operator CSV':'Terminal history');
  text('dataset-date',`Dataset ends ${date(state.market.candles.at(-1).time)}`);
  text('last-sync',`State refreshed ${new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(new Date())} UTC`);
  $('#emergency-stop').disabled=false;
  $('#emergency-stop').classList.toggle('latched',state.kill_switch);
  const llm=state.agent.ollama;
  text('ollama-status',llm.configured?`${llm.backend==='openai-compatible'?`Local endpoint ${llm.endpoint} (model ${llm.model})`:`Ollama model ${llm.model}`} is configured. Ask for an “AI summary” or a “bull and bear committee” to get bounded, read-only prose.`:(llm.problem||'Not configured. Deterministic tools work without a model or paid API. Free options: FreeLLMAPI or Ollama on this computer.'));
  renderOverview(state,range,follow);renderLab(state);renderNews(state);renderRisk(state);renderBridge(state);
}

// ---- Instrument scanner ------------------------------------------------------
const kindLabel={synthetic:'SYNTHETIC',csv:'CSV',terminal:'TERMINAL'};
function setupText(row) {
  if(!row.setups.length)return node('span','—','muted');
  const wrap=node('span','','setup-list');
  for(const setup of row.setups) wrap.append(tag(`${setup.strategy} ${setup.side}`.toUpperCase(),setup.risk.accepted?'teal':''));
  return wrap;
}
function riskCell(row) {
  if(row.min_lot_stop_risk_usd==null)return '—';
  return node('span',`${money(row.min_lot_stop_risk_usd)} / ${money(row.risk_budget_usd)}`,`mono ${row.min_lot_affordable?'positive':'negative'}`);
}
function backtestCell(row) {
  const entries=Object.entries(row.backtests||{});
  if(!entries.length)return node('span','not run','muted');
  return node('span',entries.map(([name,b])=>`${name[0].toUpperCase()} ${b.out_of_sample.return_pct>0?'+':''}${number(b.out_of_sample.return_pct,1)}%`).join('  '),'mono small');
}
export function renderScanner(state,scan) {
  const library=state.library||[],real=library.filter(x=>x.kind!=='synthetic').length;
  text('scan-library',`${library.length} of ${state.instrument_options.length} instruments have data in the local library (${real} CSV/terminal, ${library.length-real} synthetic). Demo execution stays limited to EURUSD and XAUUSD.`);
  const equity=$('#scan-equity');if(equity&&!equity.value)equity.value=Math.round(state.account.equity);
  if(!scan){table('scan-board','Market board',[],[],'Run a scan to see every instrument in the library on one board.');table('scan-candidates','Candidates',[],[],'No scan yet.');return;}
  text('scan-generated',`Scanned ${date(scan.generated_at,true)} · ${money(scan.equity)} equity · ${number(scan.risk_per_trade_pct,2)}% risk`);
  text('scan-candidate-count',`${scan.candidates.length} OF ${scan.setup_count} SETUPS`);
  $('#scan-candidate-count').className=`tag ${scan.candidates.length?'teal':''}`;
  const cheapest=scan.cheapest_min_lot;
  text('scan-summary',`${scan.scanned} instruments scanned${scan.synthetic_count?` · ${scan.synthetic_count} synthetic (mechanics only, not market signals)`:''} · ${scan.setup_count} closed-bar setups · ${scan.min_lot_affordable.length} instruments where a minimum-lot 2×ATR stop fits the budget${cheapest?` · cheapest: ${cheapest.symbol} at ${money(cheapest.risk_usd)}`:''}.`);
  text('scan-warning',`${scan.ordering} ${scan.warning}`);
  table('scan-candidates','Setups that fit the risk budget',[
    {label:'Instrument',value:c=>node('strong',c.symbol)},{label:'Strategy',value:c=>human(c.strategy)},
    {label:'Side',value:c=>tag(c.side.toUpperCase(),c.side==='buy'?'teal':'red')},{label:'Lots',value:c=>number(c.volume,2),className:'mono'},
    {label:'Stop risk',value:c=>money(c.risk_cash),className:'mono'},{label:'Data',value:c=>tag(kindLabel[c.source_kind]||c.source_kind,c.source_kind==='synthetic'?'amber':'')},
    {label:'Holdout return',value:c=>c.out_of_sample_return_pct==null?'—':`${number(c.out_of_sample_return_pct,2)}%`,className:'mono'},
    {label:'Demo route',value:c=>c.demo_execution?'EURUSD/XAUUSD bridge':'Research only'}],
    scan.candidates,`No setup fits ${money(scan.equity*scan.risk_per_trade_pct/100)} of stop risk at this equity. Minimum lots are never rounded up.`);
  table('scan-board','Every scanned instrument',[
    {label:'Instrument',value:r=>{const cell=node('span','','board-symbol');cell.append(node('strong',r.symbol),node('small',r.name));return cell;}},
    {label:'Data',value:r=>{const cell=node('span','','board-data');cell.append(tag(kindLabel[r.source_kind]||r.source_kind,r.source_kind==='synthetic'?'amber':''),node('small',`${r.bars} bars · ends ${date(r.last_time,true)}`));return cell;}},
    {label:'Last',value:r=>number(r.close,instrumentOption(state,r.symbol)?.reference_spec.digits??5),className:'mono num'},
    {label:'ATR %',value:r=>r.atr_pct==null?'—':number(r.atr_pct,3),className:'mono num'},
    {label:'Regime',value:r=>human(r.regime)},{label:'Setups',value:setupText},
    {label:'Min-lot risk / budget',value:riskCell},{label:'Holdout T · B · R',value:backtestCell},
    {label:'',value:r=>{const button=node('button','Open in lab','text-button');button.type='button';button.dataset.activate=r.symbol;button.setAttribute('aria-label',`Open ${r.symbol} in the strategy lab`);return button;}}],
    scan.results,'The library is empty.');
}
