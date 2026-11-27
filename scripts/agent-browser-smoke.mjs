// Headless test against Django's isolated live test server, never the user's browser.
import { spawn } from 'node:child_process';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const base = process.env.AGENT_TEST_BASE;
if (!base || !process.env.AGENT_TEST_SESSION || !process.env.AGENT_TEST_CHROME) throw new Error('Use through tests.test_agent_browser.');
const profile = await mkdtemp(resolve('.cache/agent-chrome-'));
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
  await call('Page.navigate',{url:`${base}/assistente/`});
  async function evaluate(expression){const value=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(value.exceptionDetails)throw new Error(value.exceptionDetails.text);return value.result.value;}
  async function wait(expression){for(let n=0;n<100;n++){if(await evaluate(expression))return;await pause(100);}throw new Error(`UI condition timed out: ${expression}`);}
  await wait("document.getElementById('conversation-list') && !document.getElementById('conversation-list').textContent.includes('Carregando')");
  if(process.env.AGENT_TEST_PDF){
    const document=await call('DOM.getDocument');
    const file=await call('DOM.querySelector',{nodeId:document.root.nodeId,selector:'#chat-files'});
    await call('DOM.setFileInputFiles',{nodeId:file.nodeId,files:[process.env.AGENT_TEST_PDF]});
    await evaluate("document.getElementById('chat-message').value='Analisar documento de calculo'; document.getElementById('assistant-form').requestSubmit()");
    await wait("document.getElementById('chat-messages').textContent.includes('páginas') && !document.getElementById('assistant-send').disabled");
  }
  const facts=JSON.parse(process.env.AGENT_TEST_FACTS);
  await evaluate(`document.getElementById('planning-details').open=true; document.getElementById('plan-objective').value=${JSON.stringify(facts.objective)}; document.getElementById('plan-deadline').value=${JSON.stringify(facts.deadline)}; document.getElementById('plan-topics').value='Limites\\nDerivadas'; document.getElementById('plan-topics').dispatchEvent(new Event('change')); const difficulty=document.querySelector('[data-field=difficulty]'); difficulty.value='4'; difficulty.dispatchEvent(new Event('change')); document.getElementById('generate-plan').click();`);
  await wait("document.querySelector('.agent-message h3') !== null");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Revisar confirmação').click()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Confirmar e adicionar ao calendário')");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Confirmar e adicionar ao calendário').click()");
  await wait("document.querySelector('[data-proposal-status=confirmed]') !== null");
  const desktop=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-desktop.png',Buffer.from(desktop.data,'base64'));
  await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(300);
  const mobile=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-mobile.png',Buffer.from(mobile.data,'base64'));
  const overflow=await evaluate('document.documentElement.scrollWidth > window.innerWidth + 2');
  if(overflow)throw new Error('Horizontal overflow on mobile.');
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:`${base}/assistente/gestao/`});
  await wait("document.body.textContent.includes('Inteligência em números.')");
  const dashboard=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
  await writeFile('.cache/agent-dashboard.png',Buffer.from(dashboard.data,'base64'));
  if(exceptions.length)throw new Error(`Browser runtime errors: ${exceptions.join(', ')}`);
  console.log('Browser flow OK: authenticated chat → preview → explicit confirmation → calendar. Desktop/mobile screenshots saved.');
  await send('Browser.close');
} finally {
  socket?.close();
  if(chrome.exitCode===null)chrome.kill();
  await pause(500);
  if (!resolve(profile).startsWith(resolve('.cache') + '\\') && !resolve(profile).startsWith(resolve('.cache') + '/')) throw new Error('Refusing cleanup outside project cache.');
  await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200});
}
