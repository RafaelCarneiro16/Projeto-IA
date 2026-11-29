// Headless test against Django's isolated live test server, never the user's browser.
import { spawn } from 'node:child_process';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const base = process.env.AGENT_TEST_BASE;
if (!base || !process.env.AGENT_TEST_SESSION || !process.env.AGENT_TEST_CHROME) throw new Error('Use through tests.test_themes.');
const profile = await mkdtemp(resolve('.cache/theme-chrome-'));
const chrome = spawn(process.env.AGENT_TEST_CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
let socket;
try {
  const { readFile } = await import('node:fs/promises');
  let port;
  for (let n=0;n<100;n++) {
    try { port=Number((await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]); break; } catch { await pause(100); }
  }
  if (!port) throw new Error('Headless Chrome did not start.');
  let version;
  for (let n=0;n<30;n++) {
    try { version=await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); break; } catch { await pause(100); }
  }
  if (!version) throw new Error('Headless Chrome debugging endpoint unavailable.');
  socket=new WebSocket(version.webSocketDebuggerUrl);
  await new Promise((ok,fail)=>{socket.addEventListener('open',ok,{once:true});socket.addEventListener('error',fail,{once:true});});
  let seq=0; const pending=new Map();
  socket.addEventListener('message',event=>{const msg=JSON.parse(event.data);const item=pending.get(msg.id);if(item){pending.delete(msg.id);msg.error?item.reject(new Error(msg.error.message)):item.resolve(msg.result);}});
  function send(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});}
  const target=await send('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await send('Target.attachToTarget',{targetId:target.targetId,flatten:true});
  const call=(method,params)=>send(method,params,sessionId);
  const exceptions=[];
  socket.addEventListener('message',event=>{const msg=JSON.parse(event.data);if(msg.sessionId===sessionId && msg.method==='Runtime.exceptionThrown')exceptions.push(msg.params.exceptionDetails.text);});
  await call('Page.enable'); await call('Network.enable'); await call('Runtime.enable');
  await call('Network.setCookie',{name:'sessionid',value:process.env.AGENT_TEST_SESSION,url:base,httpOnly:true,sameSite:'Lax'});
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  async function evaluate(expression){const value=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(value.exceptionDetails)throw new Error(value.exceptionDetails.exception?.description || value.exceptionDetails.text);return value.result.value;}
  async function wait(expression){for(let n=0;n<100;n++){if(await evaluate(expression))return;await pause(100);}throw new Error(`UI condition timed out: ${expression}`);}
  async function navigate(path){await evaluate('window.__previousDocument=true');await call('Page.navigate',{url:base+path});await wait("!window.__previousDocument && document.readyState === 'complete' && window.StudyAgentTheme && window.Alpine");await pause(100);}
  function check(value,message){if(!value)throw new Error(message);}
  const routes=JSON.parse(process.env.THEME_TEST_ROUTES);
  await navigate(routes.settings);
  for (const theme of ['light','dark','new-horizon','system']) {
    await navigate(routes.settings);
    await evaluate(`document.querySelector('[data-theme-choice][value="${theme}"]').click()`);
    check(await evaluate(`StudyAgentTheme.get() === '${theme}' && document.querySelector('[data-theme-choice]:checked').value === '${theme}'`),'Theme immediately reset after click');
    await evaluate('window.__previousDocument=true');
    await call('Page.reload'); await wait(`!window.__previousDocument && document.readyState === 'complete' && window.StudyAgentTheme?.get() === '${theme}'`);
    check(await evaluate(`localStorage.getItem('studyagent:theme:v1') === '${theme}'`),'Theme preference not persisted');
    for (const path of routes.pages) {
      await navigate(path);
      check(await evaluate(`document.documentElement.dataset.themePreference === '${theme}'`),'Theme changed across routes');
      check(!await evaluate('document.documentElement.scrollWidth > innerWidth + 2'),'Desktop overflow: '+path);
      const colors=await evaluate(`(() => {const style=s=>getComputedStyle(document.querySelector(s));return [style('body').backgroundColor,style('.app-sidebar').backgroundColor,style('.nav-item').color,style('.app-sidebar .brand-logo').backgroundImage,style('.app-footer .brand-logo').backgroundImage]})()`);
      // The existing assistant workspace uses surface; other pages use canvas.
      const assistantSurface=await evaluate("document.body.classList.contains('assistant-page')");
      if(theme === 'new-horizon') {
        check(colors[0]===(assistantSurface?'rgb(255, 255, 255)':'rgb(244, 245, 247)') && colors[1]==='rgb(16, 17, 20)','Incorrect New Horizon surfaces');
        check(colors[3].includes('new-horizon/logo_horizontal_transparente_branco.svg'),'Dark sidebar logo missing');
        check(colors[4].includes('new-horizon/logo_horizontal_transparente.svg'),'Light surface logo missing');
        check(await evaluate("document.querySelector('link[rel=icon]').href.includes('new-horizon/favicon.svg')"),'Themed favicon missing');
        if(await evaluate("!!document.querySelector('.fc-button-primary')")) {
          check(await evaluate("getComputedStyle(document.querySelector('.fc-button-primary:not(:disabled):not(.fc-button-active)')).backgroundColor === 'rgb(249, 115, 22)'"),'Calendar did not inherit theme accent');
        }
        const screenshot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
        await writeFile(`.cache/theme-page-${path.replace(/[^a-z0-9]/gi,'_')}.png`,Buffer.from(screenshot.data,'base64'));
      }
      if(theme === 'light') check(colors[0]===(assistantSurface?'rgb(255, 255, 255)':'rgb(245, 247, 251)') && colors[1]==='rgb(255, 255, 255)','Original light palette changed: '+path+' '+JSON.stringify(colors));
      if(theme === 'dark') check(colors[0]===(assistantSurface?'rgb(16, 43, 77)':'rgb(8, 31, 64)') && colors[1]==='rgb(8, 31, 64)','Original dark palette changed: '+path+' '+JSON.stringify(colors));
    }
  }
  await navigate(routes.settings);
  await evaluate("StudyAgentTheme.set('new-horizon')");
  await navigate(routes.pages[0]);
  // Decode every visible brand asset to catch broken URLs and malformed kit SVGs.
  check(await evaluate(`Promise.all([...document.querySelectorAll('.brand-logo,.brand-symbol')].filter(e=>e.getBoundingClientRect().width).map(e=>{const src=getComputedStyle(e).backgroundImage.slice(5,-2);return new Promise(resolve=>{const img=new Image();img.onload=()=>resolve(true);img.onerror=()=>resolve(false);img.src=src})})).then(values=>values.every(Boolean))`),'Broken official brand asset');
  for(const [width,height,label] of [[1440,1100,'desktop'],[768,1024,'tablet'],[390,844,'mobile']]){
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768}); await pause(200);
    for(const path of routes.pages){await navigate(path);check(!await evaluate('document.documentElement.scrollWidth > innerWidth + 2'),'Responsive overflow: '+width+' '+path);}
    await navigate(routes.pages[0]);
    const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});await writeFile(`.cache/theme-new-horizon-${label}.png`,Buffer.from(shot.data,'base64'));
    if(width===390){
      await evaluate("document.querySelector('[data-sidebar-toggle]').click()");await pause(200);
      check(await evaluate("document.body.classList.contains('mobile-open')"),'Mobile navigation did not open');
      const menu=await call('Page.captureScreenshot',{format:'png'});await writeFile('.cache/theme-new-horizon-menu.png',Buffer.from(menu.data,'base64'));
    }
  }
  if(exceptions.length)throw new Error(`Browser runtime errors: ${exceptions.join(', ')}`);
  console.log('Themes OK: all registered choices, reload persistence, route navigation, official logos, desktop/tablet/mobile, mobile menu.');
  await send('Browser.close');
} finally {
  socket?.close();
  if(chrome.exitCode===null)chrome.kill();
  await pause(500);
  if (!resolve(profile).startsWith(resolve('.cache') + '\\') && !resolve(profile).startsWith(resolve('.cache') + '/')) throw new Error('Refusing cleanup outside project cache.');
  await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200});
}
