const $=s=>[...document.querySelectorAll(s)],N="0904b",K='pick-'+N,out=document.getElementById('out'),note=document.getElementById('note'),btn=document.getElementById('copy');
const ins=$('input');
function line(){const on=$('.d input[type=checkbox]').filter(i=>i.checked).map(i=>i.value+' ('+i.dataset.id+')');
const say=$('.d input[type=text]').filter(i=>i.value.trim()).map(i=>i.dataset.n+': '+i.value.trim());const n=note.value.trim();
return N+' pick: '+(on.join(', ')||'none')+(say.length?' · '+say.join(' · '):'')+(n?' · note: '+n:'')}
function show(){out.textContent=line()}
function save(){show();try{localStorage.setItem(K,JSON.stringify(ins.map(i=>i.type=='checkbox'?i.checked:i.value)))}catch(_){}}
try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.length==ins.length)ins.forEach((i,k)=>{if(i.type=='checkbox')i.checked=s[k];else i.value=s[k]})}catch(_){}
document.addEventListener('input',save);show();
btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my picks',1800)};
const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}};