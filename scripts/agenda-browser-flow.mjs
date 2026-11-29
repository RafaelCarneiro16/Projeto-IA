import {writeFile} from 'node:fs/promises';
import {setTimeout as pause} from 'node:timers/promises';

export async function previewAgenda({base,call,evaluate,wait}){
 for(const [path,selector,name] of [['/agenda/','.day-timeline','day'],['/agenda/?view=week','.fc-timegrid','week'],['/agenda/?view=month','.fc-daygrid','month'],['/agenda/?view=commitments','.agenda-search','commitments'],['/agenda/?view=routine','.agenda-routine-actions','routine']]){
  await call('Page.navigate',{url:base+path});await wait(`document.readyState==='complete' && Boolean(document.querySelector(${JSON.stringify(selector)}))`);
  await evaluate("window.StudyAgentTheme.set('new-horizon')");await pause(150);
  if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error('Live agenda overflow: '+name);
  await writeFile(`.cache/agenda-live-${name}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
 }
 console.log('Live agenda preview OK: GET only, five real views.');
}

export async function verifyAgenda({base,call,evaluate,wait}){
 const fixture=JSON.parse(process.env.AGENDA_FIXTURE);
 async function visit(path,selector){await call('Page.navigate',{url:base+path});await wait(`location.pathname===${JSON.stringify(path.split('?')[0])} && document.readyState==='complete' && Boolean(document.querySelector(${JSON.stringify(selector)}))`);}
 await visit('/agenda/','.day-timeline');
 if(!await evaluate("document.body.classList.contains('rail') && document.querySelectorAll('.agenda-context nav a').length===5"))throw Error('Agenda must default to compact global navigation with five contextual views.');
 await evaluate("document.querySelector('#sidebar .sidebar-mode').click()");
 await wait("!document.body.classList.contains('rail')");
 await visit('/contas/perfil/','.profile-layout');
 if(await evaluate("localStorage.getItem('studyagent:sidebar')!==null"))throw Error('Automatic agenda behavior must not overwrite the manual preference.');
 await evaluate("document.querySelector('#sidebar .sidebar-mode').click()");
 await wait("document.body.classList.contains('rail')");
 await visit('/agenda/','.day-timeline');await visit('/contas/perfil/','.profile-layout');
 if(!await evaluate("document.body.classList.contains('rail')"))throw Error('Manual compact preference was not restored.');
 await evaluate("document.querySelector('#sidebar .sidebar-mode').click()");
 await visit('/agenda/','.day-timeline');
 await evaluate(`document.querySelector('form[action="/agenda/eventos/${fixture.event}/situacao/"]').requestSubmit()`);
 await wait("document.querySelector('.activity-done')");
 await visit(`/planos/${fixture.plan}/`,'.progress');
 if(!await evaluate("document.querySelector('.progress').value===50"))throw Error('Calendar completion was not reflected in plan progress.');
 await visit(`/agenda/eventos/${fixture.event}/`,'.activity-checklist');
 await evaluate("document.querySelector('.activity-checklist form').requestSubmit()");
 await wait("document.querySelector('.completed-text')");
 await evaluate("document.getElementById('id_status').value='partial';document.getElementById('id_actual_minutes').value='25';document.getElementById('id_difficulty').value='Dúvida na fatoração';document.getElementById('id_perception').value='developing';document.querySelector('.agenda-form').requestSubmit()");
 await wait("document.querySelector('.activity-detail-meta')?.textContent.includes('25 min informados')");
 await visit(`/planos/${fixture.plan}/`,'.progress');
 if(!await evaluate("document.querySelector('.progress').value===0"))throw Error('Partial activity cannot count as complete.');
 await visit(`/agenda/eventos/novo/?category=task&task=${fixture.task}`,'.agenda-form');
 await evaluate(`document.getElementById('id_title').value='Exercícios de aplicação';document.getElementById('id_start').value=${JSON.stringify(fixture.start)};document.getElementById('id_end').value=${JSON.stringify(fixture.end)};document.getElementById('id_flexible').checked=true;document.getElementById('id_checklist_text').value='Revisar exemplos\\nResolver três exercícios';document.querySelector('.agenda-form').requestSubmit()`);
 await wait("location.pathname!=='/agenda/eventos/novo/' && document.querySelector('.activity-detail-meta')");
 const paths=[['/agenda/','.day-timeline','day'],['/agenda/?view=week','.fc-timegrid','week'],['/agenda/?view=month','.fc-daygrid','month'],['/agenda/?view=commitments','.agenda-search','commitments'],['/agenda/?view=routine','.agenda-routine-actions','routine']];
 for(const [theme,width,height] of [['new-horizon',1440,1050],['light',1440,1050],['dark',1440,1050],['new-horizon',1024,900],['new-horizon',768,1000],['new-horizon',390,844],['dark',320,740]]){
  await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
  for(const [path,selector,name]of paths){await visit(path,selector);await evaluate(`window.StudyAgentTheme.set('${theme}')`);await pause(100);
   if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error(`Agenda overflow ${name}/${theme}/${width}`);
   if(!await evaluate("document.querySelectorAll('.agenda-context nav a').length===5"))throw Error('Missing context navigation');
   if(theme==='new-horizon'||width===320)await writeFile(`.cache/agenda-${name}-${theme}-${width}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
  if(width<1440){await evaluate("document.querySelector('[data-sidebar-toggle]').click()");await wait("document.querySelector('.app-main').inert");await evaluate("window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))");await wait("!document.querySelector('.app-main').inert");}
 }
 console.log('Agenda browser OK: day/week/month/commitments/routine, checks, partial execution, actual minutes, linked plan progress, creation, seven viewport/theme combinations and sidebar preference.');
}
