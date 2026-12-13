/* Multi-tab regression: one shared live stream per browser (run against a fresh JOEFX_DATA_DIR).
 * With one stream per tab, six tabs used every HTTP/1.1 connection slot and no request from any
 * tab, including Emergency stop, could reach the server. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');const base=process.env.JOEFX_BROWSER_URL||'http://127.0.0.1:8765';
(async()=>{
  const browser=await chromium.launch({channel:process.env.JOEFX_BROWSER_CHANNEL||'chromium'});const context=await browser.newContext({viewport:{width:1200,height:800}});const pages=[];let ok=true;
  const fail=m=>{ok=false;console.log('FAIL:',m);};
  for(let i=1;i<=8;i++){const p=await context.newPage();pages.push(p);const t=Date.now();
    try{await p.goto(base+'/#overview',{timeout:10000});await p.waitForSelector('#panels:not([hidden])',{timeout:10000});
        await p.waitForFunction(()=>document.querySelector('#stream-status').dataset.live==='true',null,{timeout:8000});
        console.log(`tab ${i}: loaded and live in ${Date.now()-t} ms`);}catch(e){fail(`tab ${i} did not load/go live: ${e.message.split('\n')[0].slice(0,70)}`);}}
  // Server-side count of open streams: a fresh hello reports subscribers.
  const subs=await pages[7].evaluate(async()=>{const r=await fetch('/api/stream?max_events=1');const t=await r.text();return JSON.parse(t.split('data: ')[1]).data.subscribers;});
  console.log('open streams on the server (including this probe):',subs); if(subs>2)fail('more than one shared stream');
  // Emergency stop from a background tab.
  const p3=pages[2];await p3.bringToFront();await p3.getByRole('button',{name:'Emergency stop',exact:true}).click();
  await p3.waitForSelector('#feedback:not([hidden])',{timeout:8000});const kind=await p3.getAttribute('#feedback','data-kind');
  console.log('emergency stop from tab 3:',kind,'|',(await p3.textContent('#feedback')).slice(0,60)); if(kind==='error')fail('stop failed');
  // Hand-over: close the first tab (stream owner); remaining tabs must still receive events.
  const replacementStream=pages[1].waitForResponse(r=>new URL(r.url()).pathname==='/api/stream'&&r.status()===200,{timeout:10000});
  await pages[0].close();
  await replacementStream;
  const before=await pages[5].textContent('#live-replay');
  const responses=await pages[3].evaluate(async()=>{const csrf=(await (await fetch('/api/bootstrap')).json()).csrf_token;const reset=await fetch('/api/emergency-reset',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({confirmation:'RESET LOCAL STOP'})});const step=await fetch('/api/paper/step',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:'{}'});return {reset:reset.status,step:step.status,result:await step.json()};});
  console.log('hand-over actions:',responses);if(responses.reset!==200||responses.step!==200)fail('hand-over actions were rejected');
  try{await pages[5].waitForFunction(b=>document.querySelector('#live-replay').textContent!==b&&document.querySelector('#live-replay').textContent.includes('replay'),before,{timeout:8000});
      console.log('after closing the owner tab, tab 6 received:',await pages[5].textContent('#live-replay'));}catch(e){fail('no events after hand-over');}
  // Throttled timers: a follower whose clock jumps past the 30 s silence threshold must ask the
  // owner and stay live, not flap to polling. Simulate the jump with Playwright's fake clock.
  const follower=await context.newPage();await follower.clock.install();
  await follower.goto(base+'/#overview');await follower.waitForSelector('#panels:not([hidden])',{timeout:10000});
  await follower.waitForFunction(()=>document.querySelector('#stream-status').dataset.live==='true',null,{timeout:8000}).catch(()=>{});
  await follower.clock.fastForward(40000);await follower.waitForTimeout(500);await follower.clock.fastForward(4000);await follower.waitForTimeout(300);
  const after=await follower.evaluate(()=>document.querySelector('#stream-status-text').textContent);
  console.log('follower after a 44 s clock jump:',after); if(after!=='Streaming')fail('follower flapped to '+after+' while the owner was alive');
  console.log(ok?'ALL CHECKS PASSED':'CHECKS FAILED');await browser.close();process.exit(ok?0:1);
})();
