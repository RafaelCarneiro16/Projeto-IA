import { writeFile } from 'node:fs/promises';
import { setTimeout as pause } from 'node:timers/promises';

export async function verifyHybrid({ call, evaluate, wait }) {
  await evaluate("document.querySelector('.conversation-item').click()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Confirmar alterações')");
  if (await evaluate("[...document.querySelectorAll('button')].filter(b=>b.textContent==='Confirmar alterações').length") !== 1) throw new Error('Only current proposal may be confirmed.');
  if (!await evaluate("document.getElementById('chat-messages').textContent.includes('Substituída por uma proposta mais recente')")) throw new Error('Replaced card not marked.');
  if (await evaluate("document.querySelector('.agent-calendar-operation img') !== null || window.hybridUnsafe === true")) throw new Error('Unsafe title executed.');
  for (const theme of ['new-horizon', 'light', 'dark']) {
    for (const width of [1440, 390, 320]) {
      await call('Emulation.setDeviceMetricsOverride', { width, height: width < 800 ? 844 : 1100, deviceScaleFactor: 1, mobile: width < 800 });
      await evaluate(`window.StudyAgentTheme.set('${theme}')`);
      await pause(100);
      if (await evaluate('document.documentElement.scrollWidth > innerWidth+2')) throw new Error(`Hybrid card overflow ${theme}/${width}`);
      await writeFile(`.cache/hybrid-cards-${theme}-${width}.png`, Buffer.from((await call('Page.captureScreenshot', {format:'png'})).data, 'base64'));
    }
  }
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Confirmar alterações').click()");
  await wait("document.getElementById('chat-messages').textContent.includes('Alterações aplicadas')");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Continuar sem preencher').click()");
  await wait("document.getElementById('chat-messages').textContent.includes('Qual é o próximo passo')");
  if (await evaluate("document.getElementById('assistant-send').disabled")) throw new Error('Skip profile blocked composer.');
  console.log('Hybrid cards OK: themes, mobile, safe text, version, confirmation, skip profile. LLM simulated; real backend writes use temporary test DB.');
}
