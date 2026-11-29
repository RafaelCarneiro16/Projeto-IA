import { writeFile } from 'node:fs/promises';
import { setTimeout as pause } from 'node:timers/promises';

export async function verifyLearning({base,call,evaluate,wait}) {
  async function visit(path,selector) {
    await call('Page.navigate',{url:base+path});
    await wait(`document.readyState==='complete' && document.querySelector(${JSON.stringify(selector)})`);
  }
  async function capture(name) {
    if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error('Page overflow: '+name);
    await writeFile(`.cache/learning-${name}.png`,Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  }
  await visit(process.env.LEARNING_CLASS_PATH,'.class-checkin');
  for(const [theme,width,height] of [['new-horizon',1440,1100],['light',1440,1100],['dark',1440,1100],['new-horizon',390,844],['dark',320,740]]) {
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<800});
    await evaluate(`window.StudyAgentTheme.set('${theme}')`);await pause(100);
    await capture(`class-${theme}-${width}`);
  }
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await evaluate("document.getElementById('id_concentration').value='2';document.getElementById('id_comprehension').value='1';document.getElementById('id_importance').value='5';document.getElementById('id_content').value='Limites e continuidade';document.getElementById('id_wants_review').click();document.querySelector('.class-checkin form').requestSubmit()");
  await wait("document.querySelector('.class-checkin a[href*=\"aprendizagem/revisoes\"]')");
  await evaluate("document.querySelector('.class-checkin a[href*=\"aprendizagem/revisoes\"]').click()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Confirmar e adicionar revisão à agenda')");
  await capture('review-proposal');
  await evaluate("document.querySelector('input[name=action][value=confirm]').form.requestSubmit()");
  await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Registrar início agora')");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Registrar início agora').click()");
  await wait("document.body.textContent.includes('Início registrado por você')");
  await evaluate("[...document.querySelectorAll('a')].find(a=>a.textContent==='Registrar resultado da revisão').click()");
  await wait("document.getElementById('id_retrieval')");
  await evaluate("document.getElementById('id_retrieval').value='independent';document.getElementById('id_explanation').value='independent';document.getElementById('id_application').value='independent';document.getElementById('id_correct').value='4';document.getElementById('id_attempted').value='5';document.getElementById('id_actual_minutes').value='20';document.querySelector('input[name=action][value=complete]').form.requestSubmit()");
  await wait("location.pathname==='/agenda/' && document.body.textContent.includes('Resultado registrado')");
  await visit('/contas/perfil/evolution/','.evolution-summary');
  await capture('evolution-desktop');
  if(!await evaluate("document.body.textContent.includes('data de cadastro') && document.body.textContent.includes('não têm resultado registrado')"))throw Error('Evolution must disclose missing records.');
  await visit('/contas/perfil/learning/','.quiz-heading');
  if(await evaluate("Boolean(document.getElementById('quiz-form'))"))throw Error('Completed questionnaire must open results directly.');
  await visit('/contas/perfil/learning/?q=1','#quiz-form');
  await visit('/agenda/?view=routine','#routine-configuration');
  await evaluate("document.querySelector('#routine-configuration > summary').click();document.querySelector('.routine-window > summary').click();document.getElementById('id_form-0-end_time').value='12:00';document.querySelector('#routine-configuration form').requestSubmit()");
  await wait("document.body.textContent.includes('Rotina e disponibilidade atualizadas')");
  const views=[['/agenda/','.day-timeline','day'],['/agenda/?view=week','.fc-timegrid','week'],['/agenda/?view=month','.fc-daygrid','month'],['/agenda/?view=commitments','.agenda-search','commitments'],['/agenda/?view=routine','#routine-configuration','routine'],['/contas/perfil/evolution/','.evolution-summary','evolution'],['/semestre/','.section-title','semester']];
  for(const [theme,width,height] of [['new-horizon',1440,1100],['light',1440,1100],['dark',1440,1100],['new-horizon',1024,1000],['new-horizon',768,1000],['new-horizon',390,844],['dark',320,740]]) {
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<800});
    for(const [path,selector,name] of views) {
      await visit(path,selector);await evaluate(`window.StudyAgentTheme.set('${theme}')`);await pause(80);
      if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error(`Layout overflow ${name}/${theme}/${width}`);
      if(width===1440 && theme==='new-horizon' || width===320)await capture(`${name}-${theme}-${width}`);
    }
  }
  // Chrome viewport/DPR emulation reproduces desktop page-zoom layout dimensions.
  for(const zoom of [.75,.9,1,1.1,1.25,1.5]) {
    await call('Emulation.setDeviceMetricsOverride',{width:Math.round(1440/zoom),height:Math.round(1100/zoom),deviceScaleFactor:zoom,mobile:false});
    for(const [path,selector,name] of views.slice(0,5)) {
      await visit(path,selector);await pause(80);
      if(await evaluate('document.documentElement.scrollWidth>innerWidth+2'))throw Error(`Zoom layout overflow ${name}/${zoom}`);
    }
  }
  await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
  await visit('/agenda/?view=routine','#routine-configuration');
  await evaluate("document.querySelector('a[href*=\"entry=routine\"]').click()");
  await wait("document.getElementById('chat-messages')?.textContent.includes('Vamos organizar sua rotina') && !document.getElementById('assistant-send').disabled");
  await capture('principal-routine-entry');
  console.log('Learning browser OK: reflection → proposal → explicit confirmation → recorded start → attempt → next proposal; questionnaire results, central routine, evolution, themes and six emulated page-zoom factors. No paid LLM calls.');
}
