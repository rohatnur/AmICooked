function refreshCountdowns(){document.querySelectorAll('[data-countdown]').forEach(el=>{const ms=Math.max(0,new Date(el.dataset.countdown).getTime()-Date.now());const total=Math.floor(ms/60000);const tr=document.documentElement.lang.startsWith('tr');el.textContent=`${Math.floor(total/1440)}${tr?' gün':'d'} ${String(Math.floor(total/60)%24).padStart(2,'0')}${tr?' sa':'h'} ${String(total%60).padStart(2,'0')}${tr?' dk':'m'}`;});}refreshCountdowns();setInterval(refreshCountdowns,30000);

const toggle=document.querySelector('.nav-toggle'),nav=document.getElementById('main-nav');
if(toggle&&nav){
 toggle.hidden=false;document.documentElement.classList.add('js-nav');
 const backdrop=document.querySelector('.menu-backdrop');
 const setOpen=open=>{toggle.setAttribute('aria-expanded',String(open));nav.classList.toggle('open',open);document.body.classList.toggle('menu-open',open);if(backdrop)backdrop.hidden=!open;if(open)nav.querySelector('a')?.focus();};
 toggle.addEventListener('click',()=>setOpen(toggle.getAttribute('aria-expanded')!=='true'));
 backdrop?.addEventListener('click',()=>{setOpen(false);toggle.focus();});
 document.addEventListener('keydown',e=>{
  if(!nav.classList.contains('open'))return;
  if(e.key==='Escape'){setOpen(false);toggle.focus();return;}
  if(e.key==='Tab'){
   const items=[toggle,...nav.querySelectorAll('a[href],button:not([disabled])')];
   if(e.shiftKey&&document.activeElement===items[0]){e.preventDefault();items.at(-1)?.focus();}
   else if(!e.shiftKey&&document.activeElement===items.at(-1)){e.preventDefault();toggle.focus();}
  }
 });
 nav.querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>setOpen(false)));
}
const navIcons=['⌂','▤','▦','◷','▥','⚙'];
document.querySelectorAll('.workspace #main-nav a').forEach((link,i)=>{const icon=document.createElement('span');icon.className='nav-icon';icon.setAttribute('aria-hidden','true');icon.textContent=navIcons[i]||'·';link.prepend(icon);const path=new URL(link.href).pathname;const here=location.pathname;const active=path==='/'?here==='/':here.startsWith(path)||(path.startsWith('/exams/')&&here.startsWith('/analysis/'))||(path.startsWith('/progress/')&&here.startsWith('/achievements/'))||(path.startsWith('/planner/')&&here.startsWith('/simulation/'));if(active)link.setAttribute('aria-current','page');});
const themeButton=document.querySelector('.theme-toggle');
if(themeButton){const sync=()=>{const light=document.documentElement.dataset.theme==='light';themeButton.setAttribute('aria-pressed',String(light));themeButton.querySelector('.theme-symbol').textContent=light?'☾':'☀';};sync();themeButton.addEventListener('click',()=>{const theme=document.documentElement.dataset.theme==='light'?'dark':'light';document.documentElement.dataset.theme=theme;try{localStorage.setItem('amicooked-theme',theme);}catch(e){}sync();});}
const taskFilters=[...document.querySelectorAll('[data-task-filter]')];
taskFilters.forEach(button=>button.addEventListener('click',()=>{taskFilters.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));document.querySelectorAll('.plan-task').forEach(task=>task.hidden=button.dataset.taskFilter!=='all'&&task.dataset.kind!==button.dataset.taskFilter);}));
document.querySelectorAll('[data-extra]').forEach(button=>button.addEventListener('click',()=>{const field=document.getElementById('id_extra');if(field){field.value=button.dataset.extra;field.focus();}}));
const capacityLink=document.querySelector('a[href="#capacity-settings"]');if(capacityLink)capacityLink.addEventListener('click',()=>{const settings=document.getElementById('capacity-settings');if(settings)settings.open=true;});

const examCourse=document.getElementById('id_course');
const examNotes=[...document.querySelectorAll('input[type=checkbox][data-course]')];
if(examCourse&&examNotes.length){
 const filterExamNotes=(clear=false)=>examNotes.forEach(input=>{const visible=!examCourse.value||input.dataset.course===examCourse.value;const wrapper=input.closest('label')?.parentElement;if(wrapper)wrapper.hidden=!visible;if(clear&&!visible)input.checked=false;});
 filterExamNotes();examCourse.addEventListener('change',()=>filterExamNotes(true));
}

document.querySelectorAll('[data-open-dialog]').forEach(link=>link.addEventListener('click',e=>{const dialog=document.getElementById(link.dataset.openDialog);if(dialog?.showModal){e.preventDefault();dialog.showModal();}}));
document.querySelectorAll('[data-close-dialog]').forEach(button=>button.addEventListener('click',()=>button.closest('dialog').close()));
const account=document.querySelector('.account-menu');if(account){document.addEventListener('click',e=>{if(!account.contains(e.target))account.open=false;});document.addEventListener('keydown',e=>{if(e.key==='Escape')account.open=false;});}
