/* Structural and state checks for the linked terminal. Fixtures never leave the browser. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.JOEFX_BROWSER_URL || 'http://127.0.0.1:8765';
const output = process.env.JOEFX_BROWSER_ARTIFACTS || path.resolve(__dirname, '../.runtime/terminal-browser');
(async () => {
  fs.mkdirSync(output, {recursive: true});
  const browser = await chromium.launch({channel: process.env.JOEFX_BROWSER_CHANNEL || 'msedge', headless: true});
  const results = [], errors = [], posts = [];
  const check = async (name, task) => {await task();results.push({name, status: 'passed'});console.log('Passed: '+name);};
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 900}, reducedMotion: 'reduce'});
    const page = await context.newPage();page.on('pageerror', error => errors.push(error.message));
    await page.goto(base);await page.waitForSelector('#panels:not([hidden])');
    const original = await page.evaluate(async () => (await fetch('/api/state')).json());
    assert.equal(original.bridge.connected, false, 'Use isolated data, never a connected broker');
    const fixture = structuredClone(original);
    // Make one missing dataset deterministic regardless of previous test runs.
    fixture.library = fixture.library.filter(row => row.symbol !== 'GBPUSD');
    await context.route(`${base}/api/**`, async route => {
      if(route.request().method() !== 'GET'){posts.push(route.request().url());return route.abort();}
      if(new URL(route.request().url()).pathname === '/api/state')return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(fixture)});
      return route.continue();
    });
    await page.reload();await page.waitForSelector('#panels:not([hidden])');
    await check('Desktop chart is the main workspace; active instrument is pinned', async () => {
      const chart = await page.locator('#price-chart').boundingBox();
      const watch = await page.locator('.market-watch').boundingBox();
      const inspector = await page.locator('.decision-panel').boundingBox();
      assert.ok(chart.y < 250 && chart.width > 600 && chart.height >= 280, JSON.stringify(chart));
      assert.ok(watch.x < chart.x && inspector.x > chart.x + chart.width);
      const selected = page.locator('.watch-row[aria-current="true"]');
      assert.equal(await selected.count(), 1);
      assert.ok((await selected.textContent()).includes(fixture.market.symbol));
      const bounds = await selected.boundingBox();assert.ok(bounds.y < 400);
      await page.screenshot({path:path.join(output,'terminal-desktop.png')});
    });
    await check('Watch search, no-results recovery and loaded-only filter work', async () => {
      await page.getByLabel('Find an instrument',{exact:true}).fill('zzzz');
      await page.locator('.watch-empty').waitFor();
      await page.screenshot({path:path.join(output,'terminal-empty.png')});
      await page.getByLabel('Find an instrument',{exact:true}).fill('');
      await page.getByRole('button',{name:'With data',exact:true}).click();
      assert.equal(await page.locator('[data-watch-import]').count(),0);
      await page.getByRole('button',{name:'All instruments',exact:true}).click();
    });
    await check('Dock supports arrow keys, Home/End and one selected panel', async () => {
      const activity=page.getByRole('tab',{name:'Activity',exact:true});await activity.focus();
      await page.keyboard.press('ArrowRight');await page.locator('#dock-paper').waitFor();
      await page.keyboard.press('ArrowRight');await page.locator('#dock-events').waitFor();
      await page.keyboard.press('End');await page.locator('#dock-forecast').waitFor();
      assert.equal(await page.locator('[data-dock][aria-selected="true"]').count(),1);
      await page.keyboard.press('Home');await page.locator('#dock-activity').waitFor();
    });
    await check('Recorded risk vetoes stay literal and cannot become an eligibility claim', async () => {
      fixture.paper.last_decision={time:'2026-12-14T00:00:00Z',signal:{side:'buy',reason:'Fixture'},risk:{accepted:false,risk_budget:.25,risk_cash:3,volume:0,reasons:['Minimum lot <img class="terminal-injected" src=x> exceeds budget']}};
      await page.reload();await page.waitForSelector('#panels:not([hidden])');
      assert.ok((await page.locator('#evidence-chain').textContent()).includes('Vetoed'));
      await page.locator('.evidence-step[data-stage="Sizing"] summary').click();
      assert.ok((await page.locator('#evidence-chain').textContent()).includes('Minimum lot <img'));
      assert.equal(await page.locator('.terminal-injected').count(),0);
      assert.ok(!(await page.locator('#evidence-chain').textContent()).includes('Paper eligible'));
      await page.screenshot({path:path.join(output,'terminal-veto.png')});
    });
    await check('Unavailable datasets open import controls without mutating research', async () => {
      await page.getByLabel('Find an instrument',{exact:true}).fill('GBPUSD');
      await page.locator('[data-watch-import="GBPUSD"]').click();
      await page.getByRole('heading',{name:'Strategy lab',exact:true}).waitFor();
      assert.equal(await page.locator('#csv-symbol').inputValue(),'GBPUSD');
      assert.equal(posts.length,0);
    });
    await check('Disconnected broker permissions stay disabled', async () => {
      await page.getByRole('button',{name:'Integrations',exact:true}).click();
      assert.ok(await page.locator('#arm-demo').isDisabled());
      await page.screenshot({path:path.join(output,'terminal-permission.png')});
    });
    await check('Narrow layout keeps a readable chart, keyboard focus and no body overflow', async () => {
      fixture.paper.last_decision = original.paper.last_decision;
      await page.goto(base+'/#overview');await page.reload();await page.waitForSelector('#panels:not([hidden])');
      await page.setViewportSize({width:390,height:844});
      await page.evaluate(()=>window.scrollTo(0,0));
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      assert.ok((await page.locator('#price-chart').boundingBox()).width >= 300);
      await page.screenshot({path:path.join(output,'terminal-mobile.png'),fullPage:true});
      await page.getByRole('tab',{name:'Activity',exact:true}).focus();
      await page.keyboard.press('Home');
      assert.notEqual(await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle),'none');
      assert.equal(await page.evaluate(()=>getComputedStyle(document.querySelector('.stream-status i')).animationName),'none');
    });
    await check('Connection failure offers a real retry path', async () => {
      await context.route(`${base}/api/state`, route=>route.abort());
      await page.setViewportSize({width:1440,height:900});await page.reload();
      await page.locator('#connection-error:not([hidden])').waitFor();
      assert.ok(await page.getByRole('button',{name:'Retry connection',exact:true}).isEnabled());
      await page.screenshot({path:path.join(output,'terminal-error.png')});
      await context.unroute(`${base}/api/state`);
    });
    await check('Loading state remains stable until state arrives', async () => {
      let release;const gate=new Promise(resolve=>{release=resolve;});
      await context.route(`${base}/api/state`, async route=>{await gate;return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(fixture)});});
      await page.reload({waitUntil:'domcontentloaded'});await page.locator('#loading:not([hidden])').waitFor();
      await page.screenshot({path:path.join(output,'terminal-loading.png')});release();
      await page.waitForSelector('#panels:not([hidden])');
    });
    assert.equal(posts.length,0);assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(output,'terminal-results.json'),JSON.stringify({checks:results,posts:posts.length,browser:await browser.version()},null,2));
    console.log(`${results.length} terminal checks passed; no API mutations or browser exceptions`);
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
