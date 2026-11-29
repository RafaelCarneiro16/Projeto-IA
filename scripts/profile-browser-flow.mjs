import {writeFile} from 'node:fs/promises';
import {setTimeout as pause} from 'node:timers/promises';

export async function previewProfile({base, call, evaluate, wait}) {
  for (const [path,selector,name] of [['/','#home-title','home'],['/contas/perfil/','.profile-content','personal'],
      ['/contas/perfil/behavior/?q=3','.quiz-form','behavior'],['/agenda/?view=routine','#routine-configuration','routine'],
      ['/assistente/','#assistant-app','assistant']]) {
    await call('Page.navigate',{url:base+path});
    await wait(`location.pathname===${JSON.stringify(path.split('?')[0])} && document.querySelector(${JSON.stringify(selector)})`);
    await evaluate("window.StudyAgentTheme.set('new-horizon')");
    await pause(100);
    if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error('Live profile preview overflow');
    await writeFile(`.cache/profile-live-${name}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
  console.log('Live profile preview OK: GET only; home, profile, behavior, routine, setup conversation.');
}

export async function verifyProfile({base, call, evaluate, wait}) {
  async function visit(path, selector) {
    await call('Page.navigate', {url: base + path});
    await wait(`location.pathname===${JSON.stringify(path.split('?')[0])} && document.readyState==='complete' && document.querySelector(${JSON.stringify(selector)})`);
  }
  await visit('/', '#setup-title');
  if (!await evaluate("document.querySelectorAll('.setup-step').length===7 && document.querySelectorAll('.home-card').length===4")) throw new Error('Progressive home must retain four shortcuts and seven real profile steps.');
  await visit('/contas/perfil/behavior/?q=1', '.quiz-form');
  await evaluate("document.querySelector('[name=value][value=\"4\"]').click()");
  await wait("document.getElementById('quiz-save-status').textContent.includes('Resposta salva')");
  await visit('/contas/perfil/behavior/?q=1', '.quiz-form');
  if (!await evaluate("document.querySelector('[name=value]:checked')?.value==='4'")) throw new Error('Partial response was not persisted.');
  await visit('/assistente/?entry=routine', '#assistant-app');
  await wait("document.getElementById('chat-messages').textContent.includes('Vamos organizar sua rotina') && !document.getElementById('assistant-send').disabled");
  if (!await evaluate("document.getElementById('conversation-title').textContent==='Organizar minha rotina'")) throw new Error('Routine must open the principal assistant in a new contextual conversation.');
  for (const item of [{title:'Trabalho',kind:'work',start:'08:00',end:'17:00'},{title:'Faculdade',kind:'class',start:'19:00',end:'22:30'}]) {
    await visit('/contas/perfil/rotina/nova/', '.profile-form');
    if (await evaluate("document.querySelector('[name=confirm]').checked")) throw new Error('Confirmation must never be selected automatically.');
    await evaluate(`document.getElementById('id_title').value=${JSON.stringify(item.title)};document.getElementById('id_kind').value=${JSON.stringify(item.kind)};document.getElementById('id_start_time').value=${JSON.stringify(item.start)};document.getElementById('id_end_time').value=${JSON.stringify(item.end)};document.getElementById('id_start_date').value=${JSON.stringify(process.env.PROFILE_ROUTINE_START)};document.getElementById('id_end_date').value=${JSON.stringify(process.env.PROFILE_ROUTINE_END)};document.querySelector('[data-days="0,1,2,3,4"]').click();document.querySelector('[name=confirm]').click();document.querySelector('.profile-form').requestSubmit()`);
    try { await wait("location.pathname==='/agenda/' && document.querySelector('.agenda-routine-actions')"); }
    catch(error) {
      await writeFile('.cache/profile-routine-submit-failure.png',Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
      throw Error(error.message+' '+JSON.stringify(await evaluate("({path:location.pathname,errors:[...document.querySelectorAll('.errorlist')].map(n=>n.textContent),invalid:[...document.querySelectorAll('input,select')].filter(n=>!n.validity.valid).map(n=>({name:n.name,message:n.validationMessage}))})")));
    }
  }
  const screenshots = [['/', '#setup-title', 'home'], ['/contas/perfil/', '.profile-content', 'personal'],
    ['/contas/perfil/behavior/?q=1', '.quiz-form', 'behavior'], ['/contas/perfil/learning/', '.quiz-form', 'learning'], ['/contas/perfil/behavior/?results=1','.quiz-results','results'], ['/contas/perfil/habits/', '.profile-form', 'habits'],
    ['/agenda/?view=routine', '#routine-configuration', 'routine'], ['/assistente/', '#assistant-app', 'proposal'],
    ['/contas/perfil/academic/', '.profile-form', 'academic'], ['/contas/perfil/goals/', '.profile-form', 'goals'], ['/contas/perfil/evolution/', '.evolution-summary', 'evolution']];
  for (const [theme,width,height] of [['new-horizon',1440,1100],['light',1440,1100],['dark',1440,1100],['new-horizon',768,1000],['new-horizon',1024,1000],['new-horizon',390,844],['dark',320,740]]) {
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<800});
    for (const [path,selector,name] of screenshots) {
      await visit(path,selector);
      await evaluate(`window.StudyAgentTheme.set('${theme}')`); await pause(60);
      if (await evaluate('document.documentElement.scrollWidth > innerWidth + 2')) throw new Error(`Profile overflow ${name}/${theme}/${width}`);
      if(name==='home' && !await evaluate("document.querySelector('.home-hero .brand-logo').getBoundingClientRect().width>0 && getComputedStyle(document.querySelector('.home-hero .brand-logo')).display!=='none'"))throw Error('Home logo must remain visible in compact navigation.');
      const missingIcons = await evaluate("[...document.querySelectorAll('svg use')].some(use=>!document.querySelector(use.getAttribute('href')))");
      if (missingIcons) throw new Error(`Missing icon in ${name}`);
      if (width===1440 && theme==='new-horizon' || name==='proposal' || name==='home')
        await writeFile(`.cache/profile-${name}-${theme}-${width}.png`, Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
    }
  }
  await visit('/agenda/?view=routine', '#routine-configuration');
  if (!await evaluate("document.querySelectorAll('.routine-agenda-row strong').length===2")) throw new Error('The central agenda must show both recurring commitments.');
  await visit('/agenda/', '.day-timeline');
  console.log('Profile browser OK: partial saves, follow-up, explicit confirmation, calendar, nine screens, three themes, desktop/mobile.');
}
