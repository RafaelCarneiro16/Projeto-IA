// Headless test against Django's isolated live test server, never the user's browser.
import { spawn } from 'node:child_process';
import { mkdtemp, rm, writeFile, mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const base = process.env.AGENT_TEST_BASE;
if (!base || !process.env.AGENT_TEST_SESSION || !process.env.AGENT_TEST_CHROME) throw new Error('Use through tests.test_agent_browser.');
const profile = await mkdtemp(resolve('.cache/agent-chrome-'));
const zoom=Number(process.env.AGENDA_BROWSER_ZOOM||1);
if(process.env.AGENDA_BROWSER_ZOOM){
  await mkdir(join(profile,'Default'),{recursive:true});
  await writeFile(join(profile,'Default','Preferences'),JSON.stringify({partition:{default_zoom_level:{x:Math.log(zoom)/Math.log(1.2)}}}));
}
const chrome = spawn(process.env.AGENT_TEST_CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--window-size=1440,1000','--force-device-scale-factor=1','--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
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
  if(!process.env.AGENDA_BROWSER_ZOOM)await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:`${base}/assistente/`});
  async function evaluate(expression){const value=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(value.exceptionDetails)throw new Error((value.exceptionDetails.exception?.description || value.exceptionDetails.text) + ' in ' + expression.slice(0,240));return value.result.value;}
  async function wait(expression){for(let n=0;n<100;n++){if(await evaluate(`Boolean(${expression})`))return;await pause(100);}throw new Error(`UI condition timed out: ${expression}`);}
  await wait("document.getElementById('conversation-list') && !document.getElementById('conversation-list').textContent.includes('Carregando')");
  if (process.env.AGENDA_BROWSER_ZOOM) {
    const {verifyAgendaZoom}=await import('./agenda-redesign-browser-flow.mjs');
    await verifyAgendaZoom({base,call,evaluate,wait,zoom});
  } else if (process.env.AGENDA_REDESIGN_UI === '1') {
    const {verifyRedesign}=await import('./agenda-redesign-browser-flow.mjs');
    await verifyRedesign({base,call,evaluate,wait});
  } else if (process.env.CONTEXT_UI === '1') {
    const {verifyContext}=await import('./contextual-browser-flow.mjs');
    await verifyContext({base,call,evaluate,wait});
  } else if (process.env.REAL_AGENT_UI === '1') {
    const { verifyRealAgent } = await import('./real-agent-browser-flow.mjs');
    await verifyRealAgent({base,call,evaluate,wait});
  } else if (process.env.LEARNING_UI === '1') {
    const { verifyLearning } = await import('./learning-browser-flow.mjs');
    await verifyLearning({base, call, evaluate, wait});
  } else if (process.env.HYBRID_UI === '1') {
    const { verifyHybrid } = await import('./hybrid-browser-flow.mjs');
    await verifyHybrid({base, call, evaluate, wait});
  } else if (process.env.AGENDA_UI_READONLY === '1') {
    const {previewAgenda}=await import('./agenda-browser-flow.mjs');
    await previewAgenda({base,call,evaluate,wait});
  } else if (process.env.AGENDA_UI === '1') {
    const {verifyAgenda}=await import('./agenda-browser-flow.mjs');
    await verifyAgenda({base,call,evaluate,wait});
  } else if (process.env.PROFILE_UI_READONLY === '1') {
    const { previewProfile } = await import('./profile-browser-flow.mjs');
    await previewProfile({base, call, evaluate, wait});
  } else if (process.env.PROFILE_UI === '1') {
    const { verifyProfile } = await import('./profile-browser-flow.mjs');
    await verifyProfile({base, call, evaluate, wait});
  } else if (process.env.AGENT_UI_READONLY === '1') {
    await evaluate("window.StudyAgentTheme.set('new-horizon')");
    for (const [path, name, selector] of [['/', 'home', '#home-title'], ['/administracao/', 'administration', '.admin-layout'], ['/administracao/science/', 'science', '.admin-layout']]) {
      await call('Page.navigate', {url: base + path}); await wait(`document.querySelector('${selector}')`); await pause(150);
      if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error('Read-only production preview overflow.');
      await writeFile(`.cache/eleva-live-${name}.png`, Buffer.from((await call('Page.captureScreenshot', {format:'png'})).data, 'base64'));
    }
  } else {
  await evaluate("window.StudyAgentTheme.set('new-horizon')");
  await pause(200);
  await writeFile('.cache/assistant-redesign-welcome.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("document.getElementById('close-history').click()");
  if (!await evaluate("document.getElementById('assistant-app').classList.contains('history-collapsed')")) throw new Error('History did not close.');
  await evaluate("document.getElementById('toggle-history').click(); document.getElementById('conversation-search').value='conversa inexistente'; document.getElementById('conversation-search').dispatchEvent(new Event('input'))");
  if (!await evaluate("document.getElementById('conversation-list').textContent.includes('Nenhuma conversa')")) throw new Error('History search failed.');
  await evaluate("document.getElementById('conversation-search').value=''; document.getElementById('conversation-search').dispatchEvent(new Event('input')); document.querySelector('[data-prompt]').click()");
  if (!await evaluate("document.getElementById('chat-message').value.includes('organizar')")) throw new Error('Welcome suggestion failed.');
  await evaluate("document.getElementById('chat-message').value='Olá!'; document.getElementById('chat-message').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}))");
  await wait("document.querySelector('.agent-assistant') && !document.getElementById('assistant-send').disabled");
  if (!await evaluate("document.querySelector('.composer-actions [data-attach] use').getAttribute('href')==='#i-attachment' && !document.querySelector('#assistant-tools [data-attach]')")) throw new Error('Attachment must use its own paperclip button outside Tools.');
  await evaluate("document.querySelector('.conversation-delete').click()");
  if (!await evaluate("document.getElementById('delete-chat-dialog').open")) throw new Error('Trash button did not open confirmation.');
  await evaluate("document.getElementById('cancel-delete-chat').click()");
  if (!await evaluate("document.querySelector('.conversation-item') && !document.getElementById('delete-chat-dialog').open")) throw new Error('Cancel must keep the conversation.');
  await evaluate("document.querySelector('.conversation-delete').click(); document.getElementById('confirm-delete-chat').click()");
  await wait("!document.querySelector('.conversation-item') && !document.getElementById('delete-chat-dialog').open && document.getElementById('chat-welcome')");
  if(process.env.AGENT_TEST_PDF){
    const document=await call('DOM.getDocument');
    const file=await call('DOM.querySelector',{nodeId:document.root.nodeId,selector:'#chat-files'});
    await call('DOM.setFileInputFiles',{nodeId:file.nodeId,files:[process.env.AGENT_TEST_PDF]});
    await wait("document.querySelector('.file-chip') !== null");
    await evaluate("document.querySelector('.file-chip button').click()");
    if (!await evaluate("document.getElementById('chat-files').files.length===0")) throw new Error('Attachment removal failed.');
    await call('DOM.setFileInputFiles',{nodeId:file.nodeId,files:[process.env.AGENT_TEST_PDF]});
    await evaluate("document.getElementById('chat-message').value='Analisar documento de calculo'; document.getElementById('assistant-form').requestSubmit()");
    await wait("document.getElementById('chat-messages').textContent.includes('páginas') && !document.getElementById('assistant-send').disabled");
  }
  const facts=JSON.parse(process.env.AGENT_TEST_FACTS);
  await evaluate("document.querySelector('#assistant-tools summary').click(); document.querySelector('[data-open-planning]').click()");
  if (!await evaluate("document.getElementById('planning-panel').open")) throw new Error('Planning dialog did not open.');
  await evaluate(`document.getElementById('plan-objective').value=${JSON.stringify(facts.objective)}; document.getElementById('plan-deadline').value=${JSON.stringify(facts.deadline)}; document.getElementById('plan-topics').value='Limites\\nDerivadas'; document.getElementById('plan-topics').dispatchEvent(new Event('change')); const difficulty=document.querySelector('[data-field=difficulty]'); difficulty.value='4'; difficulty.dispatchEvent(new Event('change')); document.getElementById('generate-plan').click();`);
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Revisar confirmação')");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Revisar confirmação').click()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Confirmar e adicionar ao calendário')");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Confirmar e adicionar ao calendário').click()");
  await wait("document.querySelector('[data-proposal-status=confirmed]') !== null");
  const desktop=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-desktop.png',Buffer.from(desktop.data,'base64'));
  // Synthetic transport fixture checks UI polling, scrolling, disclosure state and text safety.
  // The real backend and documents above remain the end-to-end functional check.
  await evaluate(`window.redesignFetch=window.fetch; window.redesignPolls=0;
    window.fetch=async (...args)=>{const response=await window.redesignFetch(...args);
      if(String(args[0]).match(/historico\\/[^/]+\\/$/)) {
        const data=await response.json(); window.redesignPolls++;
        data.messages.push({id:'ui-fixture',role:'assistant',text:'**Conceito importante**\\n'+('Parágrafo de teste de rolagem.\\n'.repeat(70))+'<img src=x onerror="window.redesignUnsafe=true">',payload:{sources:[{source:'Interface de teste',page:1,text:'Texto de teste',kind:'private'}]}});
        data.pending=[{id:'ui-pending',status:String(window.redesignPolls)}];
        return new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});
      } return response;}; document.querySelector('.conversation-item[aria-current="true"]').click();`);
  await wait("window.redesignPolls>=1 && document.querySelector('[data-message-id=\"ui-fixture\"]')");
  await evaluate("document.getElementById('chat-messages').scrollTop=0; document.querySelector('.agent-message details').open=true");
  await wait("window.redesignPolls>=2");
  if (!await evaluate("document.getElementById('chat-messages').scrollTop<10 && document.querySelector('.agent-message details').open && !window.redesignUnsafe && !document.querySelector('.message-content img') && document.querySelector('[data-message-id=\"ui-fixture\"] .message-content strong')")) throw new Error('Polling moved the reader, lost disclosure state, or rendered unsafe HTML.');
  await evaluate("window.fetch=window.redesignFetch; document.querySelector('.conversation-item[aria-current=\"true\"]').click()");
  await wait("!document.querySelector('[data-message-id=\"ui-fixture\"]') && !document.getElementById('assistant-send').disabled");
  for (const theme of ['light','dark','new-horizon','system']) {
    await evaluate(`window.StudyAgentTheme.set('${theme}')`); await pause(100);
    if (await evaluate('document.documentElement.scrollWidth > window.innerWidth + 2')) throw new Error(`Desktop overflow in ${theme}.`);
    if (theme === 'dark') await writeFile('.cache/assistant-redesign-dark.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  }
  await evaluate("window.StudyAgentTheme.set('new-horizon')");
  await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(300);
  const mobile=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-mobile.png',Buffer.from(mobile.data,'base64'));
  const overflow=await evaluate('document.documentElement.scrollWidth > window.innerWidth + 2');
  if(overflow)throw new Error('Horizontal overflow on mobile.');
  await evaluate("document.getElementById('toggle-history').click()");
  if (!await evaluate("document.querySelector('.chat-stage').inert && !document.getElementById('history-backdrop').hidden")) throw new Error('Mobile history must isolate focus.');
  await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  if (!await evaluate("document.getElementById('assistant-app').classList.contains('history-collapsed') && !document.querySelector('.chat-stage').inert")) throw new Error('Escape did not close mobile history.');
  await call('Emulation.setDeviceMetricsOverride',{width:320,height:640,deviceScaleFactor:1,mobile:true}); await pause(100);
  if(await evaluate('document.documentElement.scrollWidth > window.innerWidth + 2'))throw new Error('Horizontal overflow at 320px.');
  await evaluate("document.getElementById('new-conversation').click()");
  await pause(100);
  if (!await evaluate("document.getElementById('chat-messages').scrollTop===0 && document.getElementById('jump-to-latest').hidden")) throw new Error('New conversation did not restore the welcome state.');
  await writeFile('.cache/assistant-redesign-mobile-welcome.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:`${base}/assistente/gestao/`});
  await wait("document.body.textContent.includes('Inteligência em números.')");
  const dashboard=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-dashboard.png',Buffer.from(dashboard.data,'base64'));
  for (const module of ['', 'users/', 'tokens/', 'interactions/', 'finance/', 'science/', 'settings/', 'documents/', 'audit/']) {
    await call('Page.navigate',{url:`${base}/administracao/${module}`});
    await wait("document.querySelector('.admin-layout')");
    if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error(`Administration overflow: ${module}`);
    if (!module || module==='science/') await writeFile(`.cache/eleva-administration-${module ? 'science' : 'overview'}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
  await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await call('Page.navigate',{url:`${base}/administracao/`}); await wait("document.querySelector('.admin-layout')"); await pause(100);
  if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error('Mobile administration overflow.');
  await writeFile('.cache/eleva-administration-mobile.png',Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:`${base}/`});
  await wait("document.getElementById('home-title')");
  for (const [theme,width,height] of [['new-horizon',1440,1100],['light',1440,1100],['dark',1440,1100],['new-horizon',390,844],['dark',320,640]]) {
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<800});
    await evaluate(`window.StudyAgentTheme.set('${theme}')`); await pause(150);
    if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error(`Home overflow: ${theme}/${width}`);
    if (!await evaluate("document.querySelectorAll('.home-card').length===4 && document.querySelector('#sidebar .nav-item').getAttribute('aria-label')==='Início' && document.getElementById('home-title').textContent.includes('Uma inteligência que conecta você com o futuro que você deseja.')")) throw new Error('Home content or navigation mismatch.');
    await writeFile(`.cache/eleva-home-${theme}-${width}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
  }
  if(exceptions.length)throw new Error(`Browser runtime errors: ${exceptions.join(', ')}`);
  console.log(process.env.AGENT_UI_READONLY === '1' ? 'Read-only browser preview OK: home, real administration and scientific queue.' : 'Browser flow OK: authenticated chat → preview → explicit confirmation → calendar. Desktop/mobile screenshots saved.');
  await send('Browser.close');
} finally {
  socket?.close();
  if(chrome.exitCode===null)chrome.kill();
  await pause(500);
  if (!resolve(profile).startsWith(resolve('.cache') + '\\') && !resolve(profile).startsWith(resolve('.cache') + '/')) throw new Error('Refusing cleanup outside project cache.');
  await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200});
}
