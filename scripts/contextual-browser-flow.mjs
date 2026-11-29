import {writeFile} from 'node:fs/promises';
export async function verifyContext({base,call,evaluate,wait}){
  const fixtures=JSON.parse(process.env.CONTEXT_FIXTURES);
  for(const [kind,id] of Object.entries(fixtures)){
    await call('Page.navigate',{url:base+'/assistente/'});
    await wait("document.querySelector('.conversation-item')");
    await evaluate(`[...document.querySelectorAll('.conversation-item')].find(item=>item.textContent===${JSON.stringify(kind)}).click()`);
    await wait("document.querySelector('.agent-question')");
    if(await evaluate("document.body.textContent.includes('Responder pelo chat') || document.body.textContent.includes('Editar dados do planejamento')"))throw Error('Competing actions remain.');
    for(const width of [1440,390,320]){
      await call('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:width<800});
      await evaluate("if(document.querySelector('.chat-stage').inert)document.getElementById('toggle-history').click()");
      for(const theme of ['new-horizon','light','dark']){
        await evaluate(`window.StudyAgentTheme.set('${theme}')`);
        if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error(`Card overflows: ${kind}/${width}/${theme}`);
      }
    }
    await writeFile('.cache/context-active-'+kind+'.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
    if(kind==='availability')await evaluate("document.querySelector('.agent-question input[type=time]').value='09:00';document.querySelectorAll('.agent-question input[type=time]')[1].value='11:00'");
    else if(kind==='mastery')await evaluate("document.querySelector('.agent-question input').value='3'");
    else if(['single','multiple'].includes(kind))await evaluate("document.querySelector('.agent-question input').checked=true");
    else await evaluate(`document.querySelector('.agent-question input').value=${JSON.stringify(kind==='date'?process.env.CONTEXT_DATE:'Meu objetivo')}`);
    await evaluate("document.querySelector('.agent-question button[type=submit]').focus()");
    await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,text:'\r',unmodifiedText:'\r'});
    await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    try{await wait("document.getElementById('chat-messages').textContent.includes('Resposta validada') && !document.getElementById('assistant-send').disabled");}
    catch(error){await writeFile('.cache/context-browser-failure.json',JSON.stringify({kind,state:await evaluate("({status:document.getElementById('assistant-status').textContent,text:document.getElementById('chat-messages').textContent,focused:document.activeElement?.tagName,inert:document.querySelector('.chat-stage').inert})")},null,2));throw error;}
    await call('Page.reload');await wait("document.getElementById('chat-messages').textContent.includes('Resposta validada')");
    await writeFile('.cache/context-'+kind+'.png',Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  }
  await call('Page.navigate',{url:base+'/assistente/'});await wait("document.querySelector('.conversation-item')");
  await evaluate("[...document.querySelectorAll('.conversation-item')].find(item=>item.textContent==='Meta diária').click()");
  await wait("[...document.querySelectorAll('button')].some(button=>button.textContent==='Confirmar alterações')");
  await evaluate("[...document.querySelectorAll('button')].find(button=>button.textContent==='Confirmar alterações').click()");
  await wait("document.getElementById('chat-messages').textContent.includes('Alterações aplicadas')");
  await call('Page.navigate',{url:base+'/agenda/?date='+process.env.CONTEXT_DATE});
  await wait("document.body.textContent.includes('Metas deste dia') && document.body.textContent.includes('Resolver cinco questões')");
  await call('Page.reload');await wait("document.body.textContent.includes('Metas deste dia')");
  await call('Page.navigate',{url:base+'/planos/'});await wait("document.body.textContent.includes('Resolver cinco questões')");
  console.log('Context cards: six types submitted through real HTTP, persisted and reloaded. Interpretation simulated.');
}
