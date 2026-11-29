import {writeFile} from 'node:fs/promises';
import {setTimeout as pause} from 'node:timers/promises';

export async function verifyAgendaZoom({base,call,evaluate,wait,zoom}) {
 const rows=[];
 for(const view of ['day','week','month','commitments','routine']){
  await call('Page.navigate',{url:`${base}/agenda/?view=${view}`});
  await wait("document.readyState==='complete' && document.querySelector('.agenda-content')");
  if(['week','routine'].includes(view))await wait("document.querySelector('.fc-timegrid-slot')");
  if(view==='month')await wait("document.querySelector('.fc-daygrid-day')");
  if(['week','month','routine'].includes(view))await wait("document.getElementById('calendar').getAttribute('aria-busy')!=='true'");
  await evaluate("window.StudyAgentTheme.set('new-horizon')");await pause(120);
  const metrics=await evaluate("({innerWidth,outerWidth,dpr:devicePixelRatio,pinch:visualViewport.scale,cssZoom:getComputedStyle(document.body).zoom,overflow:document.documentElement.scrollWidth>innerWidth+2,contextLinks:[...document.querySelectorAll('.agenda-context nav a')].every(n=>n.getBoundingClientRect().width>0)})");
  if(Math.abs(metrics.dpr-zoom)>.02 || metrics.pinch!==1 || metrics.cssZoom!=='1')throw Error('Browser zoom not established independently of emulation: '+JSON.stringify({zoom,metrics}));
  if(metrics.overflow||!metrics.contextLinks)throw Error('Real zoom layout failure '+JSON.stringify({view,zoom,metrics}));
  rows.push({view,zoom,metrics});
  await writeFile(`.cache/agenda-zoom-${Math.round(zoom*100)}-${view}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
 }
 await writeFile(`.cache/agenda-zoom-${Math.round(zoom*100)}.json`,JSON.stringify(rows,null,2));
 console.log('Real Chrome browser zoom verified',zoom,JSON.stringify(rows));
}

export async function verifyRedesign({base,call,evaluate,wait}) {
 const f=JSON.parse(process.env.AGENDA_FIXTURE);
 const day=`/agenda/?date=${f.day}`;
 async function visit(path,selector){await call('Page.navigate',{url:base+path});await wait(`location.pathname===${JSON.stringify(path.split('?')[0])} && document.readyState==='complete' && Boolean(document.querySelector(${JSON.stringify(selector)}))`);}
 async function submit(selector,values){await evaluate(`(()=>{const form=document.querySelector(${JSON.stringify(selector)});for(const [name,value]of Object.entries(${JSON.stringify(values)})){const field=form.elements.namedItem(name);if(field.type==='checkbox')field.checked=value;else field.value=value;}form.requestSubmit();})()`);}
 async function api(path,body){return evaluate(`(async()=>{const csrf=document.cookie.split('; ').find(x=>x.startsWith('csrftoken='))?.slice(10);const r=await fetch(${JSON.stringify(path)},{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':decodeURIComponent(csrf||'')},body:JSON.stringify(${JSON.stringify(body)})});return {status:r.status,body:await r.json()};})()`);}
 await visit(day,'.day-timeline');
 const isolation=await evaluate(`(async()=>{const read=await fetch('/agenda/eventos/${f.private}/');const token=document.querySelector('[name=csrfmiddlewaretoken]').value;const write=await fetch('/agenda/eventos/${f.private}/situacao/',{method:'POST',headers:{'X-CSRFToken':token,'Content-Type':'application/x-www-form-urlencoded'},body:'status=done'});return {read:read.status,write:write.status};})()`);
 if(isolation.read!==404||isolation.write!==404)throw Error('Browser ownership isolation failed '+JSON.stringify(isolation));
 if(!await evaluate("document.querySelectorAll('.agenda-stats>div').length===3 && document.querySelector('.agenda-goal').compareDocumentPosition(document.querySelector('.agenda-stats'))===4"))throw Error('Goal must precede the three planned-duration metrics.');
 if(!await evaluate("document.querySelector('.agenda-unscheduled').textContent.includes('Meta sem sessão') && !document.querySelector('.agenda-unscheduled').textContent.includes('Estudo vinculado')"))throw Error('Linked goal must not repeat a session obligation.');
 await evaluate("document.querySelector('.activity-row .agenda-action-menu summary').focus()");
 if(!await evaluate("document.activeElement.matches('.activity-row .agenda-action-menu summary')"))throw Error('Action summary did not receive keyboard focus');
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,text:'\r',unmodifiedText:'\r'});
 await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
 await wait("document.querySelector('.activity-row .agenda-action-menu').open");
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 if(!await evaluate("document.activeElement.matches('.agenda-action-menu a')"))throw Error('Action menu cannot be reached by keyboard.');
 await evaluate("document.querySelector('.activity-row .agenda-action-menu').open=false");
 await evaluate("document.querySelector('#sidebar .sidebar-mode').click()");
 await call('Emulation.setDeviceMetricsOverride',{width:1600,height:1050,deviceScaleFactor:1,mobile:false});
 await pause(200);
 if(await evaluate("document.body.classList.contains('rail')"))throw Error('Resize erased manual sidebar expansion.');
 await visit(day+'&filter=done','.day-timeline');
 if(await evaluate("document.querySelector('.agenda-unscheduled')?.textContent.includes('Meta sem sessão')"))throw Error('Goal ignored completed filter.');
 await visit('/contas/perfil/rotina/nova/','.profile-form');
 await evaluate("document.querySelector('[data-days=\"0,1,2,3,4,5,6\"]').click()");
 await submit('.profile-form',{title:'Expediente em dois períodos',kind:'work',start_time:'07:00',end_time:'11:00',second_start:'12:30',second_end:'17:30',start_date:f.day,end_date:f.endDate,confirm:true});
 await wait("location.pathname==='/agenda/' && document.querySelector('.fc-timegrid-event')");
 if(!await evaluate("JSON.parse(document.getElementById('routine-grid-data').textContent).filter(e=>e.title.includes('Expediente')).length===14"))throw Error('Split periods did not produce two habitual blocks per day.');
 if(f.night){
  if(!await evaluate("JSON.parse(document.getElementById('routine-grid-data').textContent).filter(e=>e.title.includes('Sono noturno')).length===8"))throw Error('Overnight structure must include Sunday-to-Monday continuation.');
  for(const time of ['00:00:00','22:00:00']){
   await evaluate(`document.getElementById('calendar')._calendar.scrollToTime('${time}')`);await pause(150);
   if(!await evaluate("(()=>{const s=document.querySelector('.fc-timegrid-body').closest('.fc-scroller').getBoundingClientRect();return [...document.querySelectorAll('.fc-timegrid-event.event-sleep')].some(e=>{const r=e.getBoundingClientRect();return r.height>0&&r.bottom>s.top&&r.top<s.bottom;});})()"))throw Error('Night routine is inaccessible at '+time);
   await writeFile(`.cache/agenda-night-${time.slice(0,2)}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
 }
 const seriesLink=await evaluate("document.querySelector('.routine-series-list a[href*=editar]').getAttribute('href')");
 await visit(`/agenda/?view=commitments&date=${f.day}&q=Expediente`,'.commitments-table');
 if(!await evaluate("document.querySelectorAll('.commitments-table tbody tr').length===2"))throw Error('Commitments must group each recurring period as one series.');
 const occurrence=await evaluate("document.querySelector('.commitment-name').getAttribute('href')");
 await visit(occurrence+'editar/','.agenda-form');
 await submit('.agenda-form',{start:`${f.day}T05:00`,end:`${f.day}T06:00`});
 await wait("document.querySelector('.activity-detail-meta')");
 await visit(seriesLink,'.profile-form');
 await submit('.profile-form',{start_time:'06:30',confirm:true});
 await wait("location.pathname==='/agenda/' && document.querySelector('#routine-grid-data')");
 await visit(occurrence,'.activity-detail-meta');
 if(!await evaluate("document.querySelector('.agenda-heading').textContent.includes('05:00')"))throw Error('Editing series overwrote occurrence exception.');
 await visit(`/agenda/eventos/${f.event}/`,'.activity-detail-meta');
 await evaluate("document.querySelector('form[action$=\"/iniciar/\"]').requestSubmit()");
 await wait("document.querySelector('.activity-started') || document.body.textContent.includes('Início registrado')");
 await submit('.agenda-form',{status:'partial',actual_minutes:25,difficulty:'Rever fatoração',perception:'developing'});
 await wait("document.querySelector('.activity-detail-meta')?.textContent.includes('25 min informados')");
 await visit(`/planos/${f.plan}/`,'.progress');
 if(!await evaluate("document.querySelector('.progress').value===0"))throw Error('Partial work counted as completion.');
 await visit(`/agenda/eventos/${f.event}/`,'.activity-detail-meta');
 await submit('.agenda-form',{status:'done'});await wait("document.querySelector('.activity-detail-meta')?.textContent.includes('Cumprido')");
 await visit(`/planos/${f.plan}/`,'.progress');
 if(!await evaluate("document.querySelector('.progress').value===50"))throw Error('Calendar did not update plan progress.');
 // Plan route comes from the rendered form, not an assumed endpoint.
 const form=await evaluate(`Array.from(document.querySelectorAll('form')).find(x=>x.action.includes('/${f.task}/') && x.querySelector('button'))?.getAttribute('action')`);
 if(!form)throw Error('Plan task toggle missing');
 await evaluate(`document.querySelector('form[action=${JSON.stringify(form)}]').requestSubmit()`);await pause(150);
 await visit(`/agenda/eventos/${f.event}/`,'.activity-detail-meta');
 if(!await evaluate("document.getElementById('id_status').value==='planned'"))throw Error('Plan reopening did not update calendar.');
 await visit(`/agenda/?view=week&date=${f.day}`,'.fc-timegrid-event');
 await wait("document.getElementById('calendar')._calendar?.getEventById(String("+f.event+"))");
 async function gesture(hours,accept=true,resize=false,expectSaved=true){
  const previousVersion=await evaluate(`document.getElementById('calendar')._calendar.getEventById('${f.event}').extendedProps.version`);
  await evaluate("document.getElementById('calendar')._calendar.scrollToTime('17:00:00')");await pause(200);
  if(resize){
   const target=await evaluate(`(()=>{const r=document.querySelector('a.fc-timegrid-event[href="/agenda/eventos/${f.event}/"]').getBoundingClientRect();return {x:r.x+r.width/2,y:r.bottom-3};})()`);
   await call('Input.dispatchMouseEvent',{type:'mouseMoved',...target});await pause(150);
  }
  const rect=await evaluate(`(()=>{const a=document.querySelector('a.fc-timegrid-event[href="/agenda/eventos/${f.event}/"]');const n=${resize?"a.querySelector('.fc-event-resizer-end')":"a"};if(!n)throw Error('Gesture handle missing');const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+${resize?'r.height/2':'Math.min(14,r.height/3)'},step:document.querySelector('.fc-timegrid-slot-lane').getBoundingClientRect().height*2};})()`);
  await call('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x,y:rect.y});
  await call('Input.dispatchMouseEvent',{type:'mousePressed',x:rect.x,y:rect.y,button:'left',clickCount:1});
  for(let n=1;n<=8;n++){await call('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x,y:rect.y+rect.step*hours*n/8,button:'left',buttons:1});await pause(25);}
  await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x,y:rect.y+rect.step*hours,button:'left',clickCount:1});
  await pause(150);
  try{await call('Page.handleJavaScriptDialog',{accept});}catch(error){
   await writeFile('.cache/agenda-drag-failure.png',Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
   throw Error('Drag failed '+JSON.stringify({rect,hours,resize,state:await evaluate(`({url:location.href,w:innerWidth,h:innerHeight,scroll:scrollY,event:document.getElementById('calendar')?._calendar?.getEventById('${f.event}')?.toPlainObject()})`)})+' '+error.message);
  }
  await pause(200);
  if(accept && expectSaved)await wait(`document.getElementById('calendar')._calendar.getEventById('${f.event}').extendedProps.version!==${JSON.stringify(previousVersion)} && document.getElementById('calendar').getAttribute('aria-busy')!=='true'`);
 }
 await gesture(1,true);
 await wait(`document.getElementById('calendar')._calendar.getEventById('${f.event}').start.getHours()===19 && document.getElementById('calendar-status').textContent.includes('reagendada')`);
 await gesture(1,false);
 if(!await evaluate(`document.getElementById('calendar')._calendar.getEventById('${f.event}').start.getHours()===19`))throw Error('Cancelled drag did not restore original position.');
 await gesture(.5,true,true);
 await wait(`document.getElementById('calendar')._calendar.getEventById('${f.event}').end.getMinutes()===30`);
 const version=await evaluate(`document.getElementById('calendar')._calendar.getEventById('${f.event}').extendedProps.version`);
 const moved=await api(`/agenda/eventos/${f.event}/mover/`,{start:`${f.day}T19:00:00-03:00`,end:`${f.day}T20:00:00-03:00`,confirmed:true,version});
 if(moved.status!==200)throw Error('Allowed move failed '+JSON.stringify(moved));
 const conflict=await api(`/agenda/eventos/${f.event}/mover/`,{start:`${f.day}T13:00:00-03:00`,end:`${f.day}T14:00:00-03:00`,confirmed:true,version:moved.body.version});
 if(conflict.status!==409)throw Error('Conflict must be rejected.');
 await visit(`/agenda/eventos/${f.event}/`,'.activity-detail-meta');
 if(!await evaluate("document.querySelector('.agenda-heading').textContent.includes('19:00')"))throw Error('Conflict changed persisted time.');
 await visit(`/agenda/eventos/novo/?copy=${f.event}`,'.agenda-form');
 if(!await evaluate("document.getElementById('id_title').value==='Estudo vinculado' && !document.getElementById('id_study_task').value"))throw Error('Duplicate retained planning link.');
 await submit('.agenda-form',{title:'Compromisso pontual revisado',category:'personal',start:`${f.day}T21:00`,end:`${f.day}T22:00`});
 await wait("location.pathname!=='/agenda/eventos/novo/' && document.querySelector('.activity-detail-meta')");
 const created=await evaluate('location.pathname');await visit(created,'.activity-detail-meta');
 if(!await evaluate("document.querySelector('.agenda-heading').textContent.includes('Compromisso pontual revisado')"))throw Error('Created activity did not survive reload.');
 await visit(`/agenda/?view=week&date=${f.day}`,'.fc-timegrid-event');
 await gesture(2,true,false,false);
 await wait("document.getElementById('calendar-status').textContent.includes('conflito')");
 if(!await evaluate(`document.getElementById('calendar')._calendar.getEventById('${f.event}').start.getHours()===19`))throw Error('Rejected drag was not restored visually.');
 await visit(`/agenda/?view=month&date=${f.day}&scope=tasks`,'.fc-daygrid');
 await wait("document.querySelector('.deadline-marker')");
 if(await evaluate("document.querySelector('.fc-daygrid').textContent.includes('Expediente')"))throw Error('Monthly task filter leaked routines.');
 await submit('.agenda-calendar-filter',{scope:'routine'});
 await wait("document.querySelector('.fc-daygrid').textContent.includes('Expediente')");
 await submit('.agenda-calendar-filter',{scope:'tasks'});
 await wait("document.querySelector('.deadline-marker') && !document.querySelector('.fc-daygrid').textContent.includes('Expediente')");
 await evaluate(`document.querySelector('.fc-daygrid-day[data-date="${f.day}"] .fc-daygrid-day-number').click()`);
 await wait(`location.search.includes('date=${f.day}') && document.querySelector('.day-timeline')`);
 await visit(`/agenda/?view=commitments&date=${f.day}&q=Cadastro&category=personal&recurrence=single`,'.commitments-table');
 await evaluate("[...document.querySelectorAll('.pagination a')].find(a=>a.textContent==='Próxima').click()");
 await wait("location.search.includes('page=2') && document.querySelectorAll('.commitments-table tbody tr').length===3");
 if(!await evaluate("document.querySelector('[name=q]').value==='Cadastro' && document.querySelector('[name=category]').value==='personal' && document.querySelector('[name=recurrence]').value==='single'"))throw Error('Pagination lost filters.');
 await visit('/agenda/?view=routine','.agenda-ai-entry');
 await evaluate("document.querySelector('.agenda-ai-entry a').click()");
 await wait("document.getElementById('chat-messages')?.textContent.includes('Vamos organizar sua rotina')");
 await visit('/contas/perfil/evolution/','.evolution-summary');
 await visit('/semestre/avaliacoes/nova/','.form-fields');
 await submit('.form-fields',{title:'Prova criada no semestre',category:'exam',subject:f.subject,start:`${f.day}T22:00`,end:`${f.day}T23:00`});
 await wait("location.pathname==='/semestre/' && document.body.textContent.includes('Prova criada no semestre')");
 await visit(day,'.day-timeline');
 const examPath=await evaluate("[...document.querySelectorAll('.activity-copy')].find(a=>a.textContent.includes('Prova criada no semestre')).getAttribute('href')");
 await visit(examPath+'editar/','.agenda-form');
 await submit('.agenda-form',{title:'Entrega corrigida na agenda',category:'assignment'});
 await wait("document.querySelector('.activity-detail-meta') && document.body.textContent.includes('Entrega corrigida na agenda')");
 await visit('/semestre/','.page-content');
 if(!await evaluate("document.body.textContent.includes('Entrega corrigida na agenda') && !document.body.textContent.includes('Prova criada no semestre')"))throw Error('Academic source and agenda did not share the corrected record.');
 await visit(`/agenda/?view=month&date=${f.day}`,'.fc-daygrid');
 const originalDate=await evaluate("new URL(location.href).searchParams.get('date')");
 await evaluate("document.querySelector('.fc-next-button').click()");
 await wait(`new URL(location.href).searchParams.get('date')!==${JSON.stringify(originalDate)}`);
 if(!await evaluate("document.querySelector('.fc-daygrid-day.agenda-selected-day')?.dataset.date===new URL(location.href).searchParams.get('date')"))throw Error('Month navigation did not update the selected date highlight.');
 await evaluate("document.querySelector('.fc-today-button').click()");
 await wait("document.querySelector('.fc-daygrid-day.agenda-selected-day')?.dataset.date===new Date().toLocaleDateString('en-CA') && new URL(location.href).searchParams.get('date')===new Date().toLocaleDateString('en-CA')");
 const paths=[['day',day,'.day-timeline'],['week',`/agenda/?view=week&date=${f.day}`,'.fc-timegrid-event'],['month',`/agenda/?view=month&date=${f.day}`,'.fc-daygrid'],['commitments',`/agenda/?view=commitments&date=${f.day}&until=${f.endDate}`,'.commitments-table'],['routine','/agenda/?view=routine','.fc-timegrid-event']];
 for(const [theme,width,height]of [['new-horizon',1920,1080],['new-horizon',1440,900],['light',1440,900],['dark',1440,900],['new-horizon',1024,768],['new-horizon',768,1024],['new-horizon',390,844],['dark',320,740]]){
  await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
  for(const [name,path,selector]of paths){await visit(path,selector);await evaluate(`window.StudyAgentTheme.set('${theme}')`);await pause(100);
   if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error(`Redesign overflow ${name}/${width}/${theme}`);
   if(name==='commitments' && width<768){
    await evaluate("document.querySelector('.commitments-table .agenda-action-menu summary').click()");
    if(!await evaluate("(()=>{const r=document.querySelector('.commitments-table .agenda-action-menu[open]>div').getBoundingClientRect();return r.x>=0 && r.right<=innerWidth && r.width>=100;})()"))throw Error('Mobile commitment actions are clipped or unreadably narrow');
    await evaluate("document.querySelector('.commitments-table .agenda-action-menu summary').click()");
   }
   if(theme==='new-horizon' && [1920,390].includes(width)||theme==='dark'&&width===1440)await writeFile(`.cache/agenda-redesign-${name}-${theme}-${width}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
 }
 console.log('Redesign Chrome OK: split recurrence, series/occurrence exception, grouped table, goals, start/partial/done/reopen, plan sync, move/conflict, duplicate/reload, month markers/filter, main assistant context, profile/evolution/semester and eight viewport/theme combinations. No paid inference.');
}
