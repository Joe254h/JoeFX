/* Run against an isolated JoeFX data directory; see docs/BROWSER_QA.md. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const axePath = process.env.AXE_CORE_PATH || require.resolve('axe-core/axe.min.js');
const base = process.env.JOEFX_BROWSER_URL || 'http://127.0.0.1:8765';
const appRoot = path.resolve(__dirname, '..');
const output = process.env.JOEFX_BROWSER_ARTIFACTS || path.resolve(appRoot, '../../work/test-results/browser');
const results = [];
const downloadEvidence = [];
let browser;

(async () => {
  fs.mkdirSync(output, {recursive: true});
  fs.mkdirSync(path.join(output,'downloads'),{recursive:true});
  browser = await chromium.launch({channel: process.env.JOEFX_BROWSER_CHANNEL || 'msedge', headless: true,downloadsPath:path.join(output,'downloads')});
  const context = await browser.newContext({viewport: {width: 1440, height: 1000}, reducedMotion: 'reduce',acceptDownloads:true});
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const pageErrors = [];
  page.on('pageerror', e => {pageErrors.push(e.message);console.error('Browser exception: '+e.message);});
  const check = async (name, task) => {
    console.log(`Checking: ${name}`);
    try {await task();results.push({name,status:'passed'});}
    catch(error) {
      console.error(await page.evaluate(()=>({feedback:document.querySelector('#feedback').textContent,invalid:[...document.querySelectorAll('input:invalid,textarea:invalid')].filter(x=>x.offsetParent).map(x=>({id:x.id,message:x.validationMessage}))})));
      await page.screenshot({path:path.join(output,'failure.png'),fullPage:true});throw error;
    }
  };
  const state = () => page.evaluate(async () => {
    const r = await fetch('/api/state'); if (!r.ok) throw new Error('Cannot read application state'); return r.json();
  });
  const nav = async name => { await page.getByRole('button', {name, exact: true}).click(); };
  await page.goto(base, {waitUntil: 'networkidle'});
  await check('Dashboard boots with honest provenance and no broker connection', async () => {
    await page.getByRole('heading', {name: 'Market overview', exact: true}).waitFor();
    await page.getByText('Synthetic', {exact: true}).first().waitFor();
    const data = await state();
    assert.equal(data.bridge.connected, false, 'Use isolated test data, never an attached broker');
    assert.equal(data.bridge.armed, null);
    assert.equal(data.readiness.live_execution_available, false);
    assert.equal(await page.locator('#price-chart svg').count(), 1);
  });
  if (process.argv.includes('--boot-only')) { console.log(JSON.stringify({checks: results}, null, 2)); return; }
  if(process.argv.includes('--observations-only')) {
    // Read-only browser fixtures: never submit a fake bridge snapshot to a server.
    const real=await state(),fixture=structuredClone(real),posts=[];
    fixture.paper.symbol='XAUUSD';fixture.paper.costs={spread_price:.4,slippage_price:.05,commission_per_lot:7};
    fixture.bridge={...fixture.bridge,connected:true,execution_enabled:false,armed:null,commands:[],last_seen:new Date().toISOString(),
      account:{account_id:'123456789',platform:'MT5',server:'QA <img class="qa-broker-injected" src=x onerror="window.qaBrokerInjected=1">',currency:'EUR',balance:90,equity:88,free_margin:77,is_demo:true},
      spec:{symbol:'XAUUSD.pro',digits:3,point:.001,tick_size:.01,tick_value:1.23,tick_value_currency:'ACCOUNT',volume_min:.02,volume_step:.01,volume_max:30,stops_level_points:50,margin_per_lot:1748.37},
      quote:{bid:3021.125,ask:3021.685,time:new Date(Date.now()-1000).toISOString()},
      baseline:{initialized:true,day:'2026-11-19',day_start_equity:90,peak_equity:95,locked:false,lock_reason:null},
      positions:[{ticket:'QA-ticket-7',symbol:'XAUUSD.pro',side:'buy',volume:.02,stop_loss:3010.125,magic:760091,comment:'Literal <img class="qa-position-injected" src=x onerror="window.qaPositionInjected=1">'},
        {ticket:'QA-ticket-8',symbol:'EURUSD',side:'sell',volume:.01,stop_loss:0,magic:0,comment:'Manual QA position'}],blockers:['EA demo execution switch is off','Only USD demo accounts support the calibrated cost reserve']};
    await context.route(`${base}/api/**`,async route=>{
      if(route.request().method()!=='GET'){posts.push(route.request().url());return route.abort();}
      if(new URL(route.request().url()).pathname==='/api/state')return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(fixture)});
      return route.continue();
    });
    const reload=async()=>{await page.reload({waitUntil:'networkidle'});await nav('Integrations');};
    await reload();
    await check('Read-only observed quote, real contract units, capital and positions render',async()=>{
      const quote=await page.locator('#broker-quote').textContent(),contract=await page.locator('#broker-contract').textContent(),capital=await page.locator('#broker-capital').textContent(),positions=await page.locator('#broker-positions').textContent();
      for(const value of ['XAUUSD.pro','3,021.125','3,021.685','0.560 USD per troy ounce','2026'])assert.ok(quote.includes(value),value);
      assert.ok(quote.includes(new Date(fixture.bridge.quote.time).toISOString()),'Actual quote UTC timestamp retains seconds');
      for(const value of ['0.01','1.2300 EUR','0.02 / 0.01 / 30 lots','50 points / 0.050 price','1,748.37 EUR'])assert.ok(contract.includes(value),value);
      for(const value of ['88.00 EUR','90.00 EUR','77.00 EUR','95.00 EUR','Positive equity initialized'])assert.ok(capital.includes(value),value);
      assert.ok(positions.includes('QA-ticket-7'));assert.ok(positions.includes('3010.125'));assert.ok(positions.includes('Unprotected (0)'));
      assert.equal(await page.getByRole('button',{name:'Arm observed demo',exact:true}).isDisabled(),true);
      assert.ok((await page.locator('#observed-route').textContent()).includes('…6789'));
      assert.ok(!(await page.locator('body').textContent()).includes('123456789'));
    });
    await check('Broker server and position comments remain literal text',async()=>{
      assert.ok((await page.locator('#observed-route').textContent()).includes('QA <img'));
      assert.ok((await page.locator('#broker-positions').textContent()).includes('Literal <img'));
      assert.equal(await page.locator('.qa-broker-injected,.qa-position-injected').count(),0);
      assert.equal(await page.evaluate(()=>window.qaBrokerInjected||window.qaPositionInjected),undefined);
      assert.equal(await page.locator('#bridge-key').inputValue(),'');
    });
    await check('Stale actual tick and latched broker loss remain visible',async()=>{
      fixture.bridge.quote.time=new Date(Date.now()-120000).toISOString();fixture.bridge.connected=false;
      fixture.bridge.baseline.locked=true;fixture.bridge.baseline.lock_reason='Daily equity loss limit reached (includes floating P/L)';
      fixture.bridge.blockers.push('Broker quote is stale or from the future');await reload();
      assert.equal(await page.locator('#broker-quote-status').textContent(),'Stale / invalid time');
      assert.equal(await page.locator('#broker-loss-status').textContent(),'Loss lock latched');
      assert.ok((await page.locator('#broker-capital').textContent()).includes('Daily equity loss limit reached'));
      assert.ok((await page.locator('#broker-quote').textContent()).includes('Disconnected or stale snapshot'));
    });
    await check('Uninitialized zero-capital baseline is observation only',async()=>{
      fixture.bridge.baseline={initialized:false,day:'2026-11-19',day_start_equity:0,peak_equity:0,locked:false,lock_reason:null};
      fixture.bridge.account.equity=0;await reload();
      assert.equal(await page.locator('#broker-loss-status').textContent(),'Uninitialized');
      assert.ok((await page.locator('#broker-capital').textContent()).includes('Uninitialized · observation only'));
    });
    await check('Stored paper cost assumptions distinguish gold and forex from Lab',async()=>{
      await nav('Risk & ledger');let summary=await page.locator('#paper-cost-summary').textContent();
      assert.ok(summary.includes('0.40 USD/oz'));assert.ok(summary.includes('0.05 USD/oz per leg'));assert.ok(summary.includes('$7.00 per lot round trip'));assert.ok(summary.includes('independent of editable Strategy lab'));
      fixture.paper.symbol='EURUSD';fixture.paper.costs={spread_price:.00012,slippage_price:.00003,spread_pips:1.2,slippage_pips:.3,commission_per_lot:7};
      await page.reload({waitUntil:'networkidle'});await nav('Risk & ledger');summary=await page.locator('#paper-cost-summary').textContent();
      assert.ok(summary.includes('1.20 pips'));assert.ok(summary.includes('0.30 pips per leg'));
    });
    const views=['Overview','Strategy lab','Scanner','News & events','Agent','Risk & ledger','Integrations'];
    for(const mode of ['observed','disconnected']) {
      if(mode==='disconnected')fixture.bridge={...real.bridge,connected:false,account:null,spec:null,quote:null,baseline:null,positions:[],armed:null};
      await page.reload({waitUntil:'networkidle'});
      await check(`All views fit four widths with ${mode} broker panels`,async()=>{
        for(const width of [320,768,1024,1440]){await page.setViewportSize({width,height:1000});for(const view of views){await nav(view);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${mode}/${view}/${width}`);}}
      });
      await check(`All seven views pass axe with ${mode} broker panels`,async()=>{
        for(const view of views){await nav(view);await page.evaluate(fs.readFileSync(axePath,'utf8'));const scan=await page.evaluate(async()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}));assert.equal(scan.violations.length,0,JSON.stringify(scan.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))));}
      });
    }
    await check('Disconnected panels are useful and browser performs no mutations',async()=>{
      await nav('Integrations');assert.ok((await page.locator('#broker-contract').textContent()).includes('No terminal metadata observed'));
      assert.ok((await page.locator('#broker-positions').textContent()).includes('No terminal positions observed'));
      assert.deepEqual(posts,[]);assert.deepEqual(pageErrors,[]);
    });
    fs.writeFileSync(path.join(output,'observation-results.json'),JSON.stringify({date:new Date().toISOString(),mode:'browser fixtures only; no server mutation',checks:results,browser:await browser.version()},null,2));
    console.log(JSON.stringify({passed:results.length,checks:results,mode:'read-only browser fixtures'},null,2));return;
  }
  await check('Gold sample selects price costs and preserves units', async () => {
    await nav('Strategy lab');
    await page.getByLabel('Sample instrument').selectOption('XAUUSD');
    await page.getByRole('button', {name: 'Load synthetic sample', exact: true}).click();
    await page.getByLabel('Spread (USD/oz)',{exact:true}).waitFor();
    assert.equal((await state()).market.symbol, 'XAUUSD');
    assert.equal(await page.getByLabel('Spread (USD/oz)',{exact:true}).inputValue(), '0.4');
  });
  await check('Cost-aware gold backtest renders real report', async () => {
    await page.getByLabel('Starting cash (USD)',{exact:true}).fill('5000');
    await page.getByRole('button', {name: 'Run backtest', exact: true}).click();
    await page.locator('#backtest-result[data-ready="true"]').waitFor();
    const data = await state();
    assert.equal(data.backtest.symbol, 'XAUUSD');
    assert.equal(data.backtest.assumptions.spread_price, 0.4);
    assert.ok(Number.isFinite(data.backtest.ending_cash));
    assert.ok(data.backtest.validation.out_of_sample.bars > 0);
    assert.equal(await page.locator('#equity-chart svg').count(), 1);
  });
  await check('Paper reset, step and persisted reload are functional', async () => {
    await nav('Risk & ledger');
    await page.getByLabel('Paper starting cash (USD)',{exact:true}).fill('5000');
    await page.getByRole('button', {name: 'Reset paper replay', exact: true}).click();
    await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).paper.cursor === 100);
    await page.getByRole('button', {name: 'Reset paper replay', exact: true}).waitFor({state:'visible'});
    await page.waitForFunction(() => !document.querySelector('#paper-reset-form button[type="submit"]').disabled);
    await page.getByRole('button', {name: 'Step one bar', exact: true}).click();
    await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).paper.cursor === 101);
    await page.reload({waitUntil: 'networkidle'});
    assert.equal((await state()).paper.cursor, 101);
    assert.equal((await state()).paper.symbol, 'XAUUSD');
  });
  await check('Paper automation runs on the server and pauses', async () => {
    await nav('Risk & ledger');
    await page.getByRole('button', {name: 'Start paper replay', exact: true}).click();
    await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).paper.cursor > 101);
    await page.getByRole('button', {name: 'Pause paper replay', exact: true}).click();
    const cursor = (await state()).paper.cursor;
    await page.waitForTimeout(2400);
    assert.equal((await state()).paper.cursor, cursor);
  });
  await check('Agent reports bounded tools with no order authority', async () => {
    await nav('Agent');
    await page.getByLabel('Message Joe',{exact:true}).fill('Inspect risk and compare strategies');
    await page.getByRole('button', {name: 'Run tools', exact: true}).click();
    await page.locator('#agent-result[data-ready="true"]').waitFor();
    await page.getByText('risk_budget', {exact: true}).last().waitFor();
    assert.match(await page.locator('#agent-result').textContent(),/no order authority/i);
  });
  await check('Untrusted headline is literal text, never markup', async () => {
    await nav('News & events');
    const attack = 'Gold gains <img class="qa-injected" src=x onerror="window.qaInjected=1">';
    await page.getByLabel('Headline',{exact:true}).fill(attack);
    await page.getByLabel('Publisher or source',{exact:true}).fill('Operator QA');
    await page.getByRole('button', {name: 'Analyze headline', exact: true}).click();
    await page.getByText(attack, {exact: true}).first().waitFor();
    assert.equal(await page.locator('.qa-injected').count(), 0);
    assert.equal(await page.evaluate(() => window.qaInjected), undefined);
  });
  await check('Calendar import retains source and actual-consensus surprise', async () => {
    await page.getByText('Import scheduled events', {exact:true}).click();
    await page.getByLabel('Scheduled events JSON',{exact:true}).fill(JSON.stringify([{name:'QA inflation release',time:'2026-11-01T13:30:00Z',currency:'USD',impact:'high',actual:3,forecast:4,previous:4.2,source_url:'https://www.bls.gov/schedule/'}]));
    await page.getByRole('button', {name: 'Import events', exact: true}).click();
    await page.getByText('QA inflation release', {exact:true}).waitFor();
    assert.equal((await state()).calendar.events[0].surprise, -1);
  });
  await check('Bad CSV produces useful error and does not replace dataset', async () => {
    await nav('Strategy lab');
    await page.getByLabel('CSV file',{exact:true}).setInputFiles({name:'invalid.csv',mimeType:'text/csv',buffer:Buffer.from('wrong,header\n1,2')});
    await page.getByRole('button', {name:'Import CSV', exact:true}).click();
    await page.locator('#feedback[data-kind="error"]').waitFor();
    assert.equal((await state()).market.symbol, 'XAUUSD');
  });
  await check('EURUSD uses pips after switching, not gold price costs', async () => {
    await page.getByLabel('Sample instrument').selectOption('EURUSD');
    await page.getByRole('button', {name: 'Load synthetic sample', exact: true}).click();
    await page.getByLabel('Spread (pips)',{exact:true}).waitFor();
    assert.equal(await page.getByLabel('Spread (pips)',{exact:true}).inputValue(), '1.2');
    assert.equal((await state()).paper.symbol, 'EURUSD');
  });
  await check('Emergency stop and explicit reset never rearm execution', async () => {
    await page.getByRole('button', {name:'Emergency stop',exact:true}).click();
    await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).kill_switch);
    await nav('Risk & ledger');
    await page.getByLabel('Local stop reset phrase',{exact:true}).fill('RESET LOCAL STOP');
    await page.getByRole('button', {name:'Reset local stop',exact:true}).click();
    await page.waitForFunction(async () => !(await (await fetch('/api/state')).json()).kill_switch);
    const data=await state(); assert.equal(data.bridge.armed,null); assert.equal(data.agent.automation,false);
  });
  await check('Integration ZIP HTTP contents and browser delivery outcomes', async () => {
    await nav('Integrations');
    assert.equal(await page.getByRole('button',{name:'Arm observed demo',exact:true}).isDisabled(),true);
    for(const platform of ['MT5','MT4']) {
      const url=`${base}/api/integration/download?platform=${platform}`;
      const apiResponse=await context.request.get(url),bytes=await apiResponse.body();
      assert.equal(apiResponse.status(),200);assert.equal(apiResponse.headers()['content-type'],'application/zip');
      assert.ok(bytes.length>1000);assert.equal(bytes.subarray(0,4).toString('hex'),'504b0304');
      fs.writeFileSync(path.join(output,`JoeFX-${platform}-integration.zip`),bytes);
      const responsePending=page.waitForResponse(r=>r.url()===url);
      const pending=page.waitForEvent('download',{timeout:5000}).catch(()=>null);
      await page.getByRole('link',{name:`Download ${platform} package`,exact:true}).click();
      const response=await responsePending;
      if(response.status()===204) {
        await page.locator('#feedback[data-kind="error"]').waitFor();
        assert.ok((await page.locator('#feedback').textContent()).includes('Download unavailable (204)'));
        assert.equal(await pending,null);
        downloadEvidence.push({platform,httpStatus:200,httpBytes:bytes.length,browserStatus:204,browserSaved:false,limitation:'Browser environment replaced the ZIP response with an empty 204; UI surfaces an error.'});
      } else {
        assert.equal(response.status(),200);const download=await pending;assert.ok(download);
        const target=path.join(output,`browser-${download.suggestedFilename()}`);await download.saveAs(target);
        assert.equal(fs.statSync(target).size,bytes.length);assert.equal(download.suggestedFilename(),`JoeFX-${platform}-integration.zip`);
        downloadEvidence.push({platform,httpStatus:200,httpBytes:bytes.length,browserStatus:200,browserSaved:true});
      }
    }
  });
  await check('Scanner covers all 30 instruments, states provenance and opens a dataset in the lab', async () => {
    await nav('Scanner');
    await page.getByRole('button',{name:'Load samples for all instruments',exact:true}).click();
    await page.locator('#feedback:not([hidden])').waitFor();
    await page.locator('#scan-equity').fill('5000');
    await page.getByRole('button',{name:'Scan library',exact:true}).click();
    await page.locator('#scan-board table tbody tr').nth(29).waitFor({timeout:60000});
    assert.equal(await page.locator('#scan-board table tbody tr').count(),30);
    assert.match(await page.locator('#scan-summary').textContent(),/30 instruments scanned · 30 synthetic/);
    assert.match(await page.locator('#scan-warning').textContent(),/not a forecast/);
    await page.getByRole('button',{name:'Open USDJPY in the strategy lab',exact:true}).click();
    // No paper progress or backtest exists here, so it opens without asking (the watchlist check covers the confirmation).
    await page.waitForFunction(()=>location.hash==='#lab'&&document.querySelector('#instrument-badge').textContent.includes('USDJPY'));
    await page.getByLabel('Spread (pips)',{exact:true}).waitFor();
  });
  await check('Watchlist lists every instrument with provenance and opens one only on purpose', async () => {
    await nav('Overview');
    assert.equal(await page.locator('#watchlist .wl-row').count(),30);
    assert.equal(await page.locator('#watchlist .wl-row .prov-synthetic').count(),30);
    assert.ok((await page.locator('#watchlist .wl-row .wl-spark').first().boundingBox()).width>=24,'sparkline has room');
    assert.equal(await page.evaluate(()=>[...document.querySelectorAll('#watchlist .wl-row > *')].filter(e=>e.scrollWidth>e.clientWidth+1).length),0,'no clipped watchlist cell');
    await page.getByRole('button',{name:'Step one bar',exact:true}).click();
    await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).paper.equity_curve.length > 0);
    await page.locator('#watchlist .wl-row[aria-current="true"]').focus();
    await page.keyboard.press('ArrowDown');
    const next=await page.evaluate(()=>document.activeElement.dataset.symbol);
    assert.equal(next,'EURGBP');
    assert.equal((await state()).market.symbol,'USDJPY','arrow keys move focus only');
    await page.keyboard.press('Enter');
    await page.locator('#confirm-dialog[open]').waitFor();
    assert.match(await page.locator('#confirm-body').textContent(),/resets the paper replay/);
    // A state change while the dialog is open redraws the watchlist behind it.
    const cursor=(await state()).paper.cursor;
    await page.evaluate(async()=>{const csrf=(await (await fetch('/api/bootstrap')).json()).csrf_token;
      await fetch('/api/paper/step',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:'{}'});});
    await page.waitForFunction(c=>document.querySelector('#replay-progress').textContent.startsWith(String(c+1)),cursor);
    await page.getByRole('button',{name:'Cancel',exact:true}).click();
    assert.equal((await state()).market.symbol,'USDJPY','cancel keeps the open instrument');
    assert.equal(await page.evaluate(()=>document.activeElement?.dataset?.symbol),'EURGBP','focus returns to the row after a redraw');
    await page.keyboard.press('Enter');
    await page.getByRole('button',{name:'Open EURGBP',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#instrument-badge').textContent==='EURGBP');
    assert.equal((await state()).market.symbol,'EURGBP');
  });
  await check('Position size says no trade at $50 and floors a size at $25,000, writing nothing', async () => {
    await nav('Overview');
    const audit=(await state()).audit.length;
    await page.getByLabel('Equity (USD)',{exact:true}).fill('50');
    await page.locator('#size-result .size-verdict').filter({hasText:'No trade'}).waitFor();
    assert.match(await page.locator('#size-result').textContent(),/below the broker minimum/);
    await page.getByLabel('Equity (USD)',{exact:true}).fill('25000');
    await page.locator('#size-result .size-verdict').filter({hasText:/^\d+\.\d{2} lots$/}).waitFor();
    assert.equal((await state()).audit.length,audit,'sizing is read-only');
  });
  await check('Chart crosshair, OHLC readout and indicator toggles work from the keyboard', async () => {
    await nav('Overview');
    const before=await page.locator('#chart-legend').textContent();
    await page.locator('#price-chart').focus();
    await page.keyboard.press('ArrowLeft');await page.keyboard.press('ArrowLeft');
    assert.notEqual(await page.locator('#chart-legend').textContent(),before);
    assert.match(await page.locator('#chart-legend').textContent(),/O .*H .*L .*C /);
    await page.getByRole('button',{name:'RSI',exact:true}).click();
    assert.equal(await page.getByRole('button',{name:'RSI',exact:true}).getAttribute('aria-pressed'),'false');
    await page.waitForFunction(()=>!document.querySelector('#chart-legend').textContent.includes('RSI'));  // redraw runs on the next frame
    assert.equal(await page.locator('#price-chart svg').count(),1);
    await page.getByRole('button',{name:'RSI',exact:true}).click();
  });
  await check('Command palette moves between views; single keys do nothing', async () => {
    await page.locator('body').click({position:{x:5,y:300}});
    await page.keyboard.press('Control+k');
    await page.locator('#palette[open]').waitFor();
    await page.keyboard.type('scanner');
    await page.keyboard.press('Enter');
    await page.waitForFunction(()=>location.hash==='#scanner'&&!document.querySelector('#palette').open);
    await page.locator('body').click({position:{x:5,y:300}});
    await page.keyboard.press('1');await page.keyboard.press('/');
    assert.equal(await page.evaluate(()=>location.hash),'#scanner','no single-character shortcuts (WCAG 2.1.4)');
    assert.equal(await page.evaluate(()=>document.querySelector('#palette').open),false);
    await page.keyboard.press('Control+k');await page.locator('#palette[open]').waitFor();
    await page.keyboard.type('market overview');await page.keyboard.press('Enter');
    await page.waitForFunction(()=>location.hash==='#overview');
  });
  await check('Kronos panel shows install guidance or a ready model, never a dead control', async () => {
    await nav('Overview');
    const status=(await state()).forecast_status;
    await page.locator('#forecast-status').waitFor();
    if(!status.available){
      assert.equal(await page.locator('#forecast-status').textContent(),'Not installed');
      assert.ok(await page.locator('#forecast-run').isDisabled() && await page.locator('#forecast-evaluate').isDisabled());
      assert.match(await page.locator('#forecast-headline').textContent(),/Missing: .*requirements-forecast/);
    } else {
      assert.ok(!(await page.locator('#forecast-run').isDisabled()));
    }
  });
  await check('Visible keyboard focus and chart range controls', async () => {
    await nav('Overview');
    await page.getByRole('button',{name:'Show last 120 bars',exact:true}).click();
    await page.getByRole('button',{name:'Show last 60 bars',exact:true}).focus();
    await page.keyboard.press('Enter');
    assert.equal(await page.getByRole('button',{name:'Show last 60 bars',exact:true}).getAttribute('aria-pressed'),'true');
    const outline=await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle);
    assert.notEqual(outline,'none');
  });
  const views=['Overview','Strategy lab','Scanner','News & events','Agent','Risk & ledger','Integrations'];
  await check('All views fit 320, 768, 1024 and 1440 pixel widths', async () => {
    for(const width of [320,768,1024,1440]) {
      await page.setViewportSize({width,height:1000});
      for(const view of views) {
        await nav(view);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),`${view} overflows at ${width}`);
      }
    }
  });
  await check('All seven views pass axe WCAG 2 A/AA checks', async () => {
    for(const view of views) {
      await nav(view);
      await page.evaluate(fs.readFileSync(axePath,'utf8'));
      const result=await page.evaluate(async()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}));
      fs.writeFileSync(path.join(output,`axe-${view.replaceAll(/[^a-z]/gi,'-')}.json`),JSON.stringify(result.violations,null,2));
      assert.equal(result.violations.length,0,`${view}: ${result.violations.map(v=>v.id+': '+v.nodes.map(n=>n.target.join(',')).join(';')).join('\n')}`);
    }
  });
  await check('No unhandled browser exceptions', async()=>assert.deepEqual(pageErrors,[]));
  await nav('Strategy lab');
  await page.getByLabel('Sample instrument').selectOption('XAUUSD');
  await page.getByRole('button',{name:'Load synthetic sample',exact:true}).click();
  await page.waitForFunction(async () => (await (await fetch('/api/state')).json()).market.symbol === 'XAUUSD');
  await page.getByLabel('Spread (USD/oz)',{exact:true}).waitFor();
  await nav('Overview');
  // Opt-in: refreshing docs/screenshots is a deliberate act, not a side effect of testing.
  const shots=process.env.JOEFX_SCREENSHOTS_DIR;
  if(shots){
    fs.mkdirSync(shots,{recursive:true});
    // A viewport as tall as the page keeps the sticky status bar at the end of the image.
    for(const [width,file] of [[1440,'overview-desktop.png'],[320,'overview-mobile.png']]){
      await page.setViewportSize({width,height:1000});
      const height=await page.evaluate(()=>document.documentElement.scrollHeight);
      await page.setViewportSize({width,height});await page.evaluate(()=>window.scrollTo(0,0));await page.waitForTimeout(400);
      await page.screenshot({path:path.join(shots,file)});
    }
  }
  fs.writeFileSync(path.join(output,'browser-results.json'),JSON.stringify({date:new Date().toISOString(),checks:results,downloadEvidence,browser:await browser.version()},null,2));
  console.log(JSON.stringify({passed:results.length,checks:results,downloadEvidence,browser:await browser.version(),artifacts:output},null,2));
})().catch(error=>{console.error(error.stack);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();});



