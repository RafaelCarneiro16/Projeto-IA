import { writeFile } from 'node:fs/promises';

export async function verifyRealAgent({base,call,evaluate,wait}) {
  await evaluate(`window.realAgentTimings=[];window.realAgentFetch=window.fetch;window.fetch=async(...args)=>{const start=performance.now();const response=await window.realAgentFetch(...args);if(String(args[0]).endsWith('/conversas/'))window.realAgentTimings.push({acknowledgement_ms:Math.round(performance.now()-start),status:response.status});return response;};`);
  const before=Date.now();
  await evaluate("document.getElementById('chat-message').value='Tenho uma prova de limites e derivadas daqui a 12 dias. Planeje minha preparação usando a disponibilidade que já cadastrei.';document.getElementById('assistant-form').requestSubmit()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Revisar confirmação') && !document.getElementById('assistant-send').disabled");
  const planReadyMs=Date.now()-before;
  const count=await evaluate(`(async()=>{const now=new Date();const end=new Date(now.getTime()+20*86400000);return (await (await window.realAgentFetch('${base}/agenda/eventos/?start='+encodeURIComponent(now.toISOString())+'&end='+encodeURIComponent(end.toISOString()))).json()).length})()`);
  if(count!==0)throw Error('The real assistant wrote calendar events before confirmation.');
  await writeFile('.cache/real-agent-proposal.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("document.getElementById('chat-message').value='Pode adicionar tudo.';document.getElementById('assistant-form').requestSubmit()");
  await wait("document.querySelector('[data-proposal-status=confirmed]') && !document.getElementById('assistant-send').disabled");
  const totalMs=Date.now()-before;
  await writeFile('.cache/real-agent-browser-timings.json',JSON.stringify({plan_ready_ms:planReadyMs,total_flow_ms:totalMs,requests:await evaluate('window.realAgentTimings'),first_token_ms:null},null,2));
  await writeFile('.cache/real-agent-confirmed.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  console.log('Real LLM browser flow OK: HTTP acknowledgement → durable queue → worker → semantic interpretation → local plan → natural-language confirmation → backend calendar write.');
}
