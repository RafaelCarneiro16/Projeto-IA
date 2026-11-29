document.addEventListener('DOMContentLoaded',()=>{
 const form=document.getElementById('quiz-form');if(!form)return;
 const status=document.getElementById('quiz-save-status');let saving=Promise.resolve(),failed=false;
 const csrf=form.querySelector('[name=csrfmiddlewaretoken]').value;
 function save(){const selected=[...form.querySelectorAll('[name=value]:checked')].map(n=>n.value);const value=form.dataset.multiple==='yes'?selected:selected[0]??null;
  saving=saving.catch(()=>{}).then(async()=>{status.textContent='Salvando…';const response=await fetch(form.dataset.saveUrl,{method:'POST',credentials:'same-origin',headers:{'X-CSRFToken':csrf,'Content-Type':'application/json'},body:JSON.stringify({key:form.dataset.key,value,version:form.dataset.version})});if(!response.ok)throw Error();failed=false;status.textContent='Resposta salva na sua conta.';});
  saving.catch(()=>{failed=true;status.textContent='Não foi possível salvar. Mantenha esta página aberta e tente novamente pelo botão Salvar.';});return saving;
 }
 form.addEventListener('change',save);
 document.querySelectorAll('.quiz-nav').forEach(link=>link.addEventListener('click',async event=>{event.preventDefault();try{await saving;if(!failed)location.assign(link.href);}catch{}}));
 form.addEventListener('submit',async event=>{event.preventDefault();try{await save();const target=new URL(location.href);const total=Number(document.querySelector('.quiz-progress progress').max);const current=Number(target.searchParams.get('q')||document.querySelector('.quiz-form .eyebrow').textContent.match(/\d+/)[0]);if(current>=total){target.searchParams.delete('q');target.searchParams.set('results','1');}else target.searchParams.set('q',String(current+1));location.assign(target);}catch{}});
 window.addEventListener('beforeunload',event=>{if(status.textContent==='Salvando…'||failed){event.preventDefault();event.returnValue='';}});
});
