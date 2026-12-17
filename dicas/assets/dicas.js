/* Cadastro que libera o material das páginas /dicas/ (tarefa 20215). Config em window.FRC_MATERIAL. */
(function(){
  var M=window.FRC_MATERIAL||{},EDGE='https://abjzskmxfcqsxcoybsdg.supabase.co/functions/v1/hq-step1-capture';
  var $=function(i){return document.getElementById(i)},f=$('lead');if(!f)return;
  var ddi=$('ddi'),fone=$('fone'),btn=$('btn'),err=$('err'),chave='frc_guia_'+M.slug;
  function so(v){return (v||'').replace(/\D/g,'')}
  function mascara(){
    var d=so(fone.value),p=ddi.value;
    if(p==='55'){d=d.slice(0,11);fone.value=d.length<3?d:'('+d.slice(0,2)+') '+(d.length>7?d.slice(2,7)+'-'+d.slice(7):d.slice(2))}
    else if(p==='1'){d=d.slice(0,10);fone.value=d.length<4?d:'('+d.slice(0,3)+') '+(d.length>6?d.slice(3,6)+'-'+d.slice(6):d.slice(3))}
    else fone.value=d.slice(0,15);
  }
  function exemplo(){fone.placeholder=ddi.value==='55'?'(11) 99812-4577':ddi.value==='1'?'(407) 555-0182':'código do país + número'}
  fone.addEventListener('input',mascara);ddi.addEventListener('change',function(){mascara();exemplo()});exemplo();
  function obvio(n){
    if(/^(\d)\1+$/.test(n))return true;
    if(/(\d)\1{6,}/.test(n))return true;
    if(/0{6,}$/.test(n))return true;
    return '01234567890123456789'.indexOf(n)>=0||'98765432109876543210'.indexOf(n)>=0||/12345678|23456789|87654321|98765432$/.test(n);
  }
  window.frcValidaFone=function(p,raw){
    var d=so(raw);
    if(!d)return {erro:'Digite o seu WhatsApp, é por ele que o guia chega.'};
    if(p==='55'){
      if(d.length!==11)return {erro:'O celular do Brasil tem DDD + 9 dígitos. Exemplo: (11) 99812-4577.'};
      if(!/^[1-9][1-9]/.test(d))return {erro:'Esse DDD não existe. Confere os dois primeiros números?'};
      if(d.charAt(2)!=='9')return {erro:'O celular do Brasil começa com 9 depois do DDD. Confere o número?'};
      if(obvio(d.slice(3))||obvio(d.slice(2)))return {erro:'Esse número parece não existir. Confere para o guia chegar certinho?'};
      return {e164:'55'+d};
    }
    if(p==='1'){
      if(d.length!==10)return {erro:'O número dos EUA tem 10 dígitos. Exemplo: (407) 555-0182.'};
      if(!/^[2-9]\d\d[2-9]/.test(d)||obvio(d)||obvio(d.slice(3)))return {erro:'Esse número parece não existir. Confere para o guia chegar certinho?'};
      return {e164:'1'+d};
    }
    if(d.length<9||d.length>15||obvio(d))return {erro:'Digite o código do país e o número completo, por favor.'};
    return {e164:d};
  };
  function liberar(rolar){
    var t=$('completo');if(t&&t.content){$('travados').replaceWith(t.content.cloneNode(true));t.remove()}
    f.hidden=true;$('pronto').hidden=false;
    if(rolar)$('pronto').scrollIntoView({behavior:'smooth',block:'center'});
  }
  try{if(localStorage.getItem(chave))liberar(false)}catch(_){}
  document.addEventListener('click',function(e){
    if(e.target.closest&&e.target.closest('[data-botao=desbloquear]')){f.scrollIntoView({behavior:'smooth',block:'center'});$('nome').focus({preventScroll:true})}
  });
  $('semcadastro').addEventListener('click',function(){liberar(true)});
  var id=(window.crypto&&crypto.randomUUID)?crypto.randomUUID():'ig-'+Date.now(),enviando=false;
  btn.disabled=false;
  f.addEventListener('submit',function(e){
    e.preventDefault();if(enviando)return;err.textContent='';$('falha').hidden=true;
    if(M.teste){liberar(true);return}
    var nome=$('nome').value.trim();
    if(nome.length<2||!/[A-Za-zÀ-ÿ]{2}/.test(nome)){err.textContent='Como podemos te chamar? Escreva o seu nome.';return}
    var v=window.frcValidaFone(ddi.value,fone.value);
    if(v.erro){err.textContent=v.erro;fone.focus();return}
    if(!$('ok').checked){err.textContent='Marque a caixinha para a gente poder te mandar o guia.';return}
    enviando=true;btn.disabled=true;btn.textContent='Enviando...';
    var ctl=window.AbortController?new AbortController():null,t=setTimeout(function(){if(ctl)ctl.abort()},20000);
    var R=window.frcRastreio||{},mes=$('mes').value;
    fetch(EDGE,{method:'POST',signal:ctl?ctl.signal:undefined,headers:{'Content-Type':'application/json'},body:JSON.stringify({
      name:nome,phone:v.e164,pickup_date:mes||'',attempt_uuid:id,source:'instagram_post',aceite:'sim',sid:R.sid||'',material:M.slug,
      utm_source:'instagram',utm_medium:'post',utm_campaign:M.campanha,utm_content:'post-'+M.slug})})
    .then(function(r){if(!r.ok)throw new Error(r.status);return r.json()})
    .then(function(j){if(!j||!j.ok||!j.kommo_lead_id)throw new Error('sem lead');
      clearTimeout(t);
      try{fbq('track','Lead',{content_name:M.slug,content_category:M.campanha},{eventID:id})}catch(_){}
      try{localStorage.setItem(chave,'1')}catch(_){}
      if(j.guia_whatsapp==='enviado')$('pronto-wa').hidden=false;
      liberar(true);})
    .catch(function(){clearTimeout(t);enviando=false;btn.disabled=false;btn.textContent='Tentar de novo';$('falha').hidden=false});
  });
  var sel=$('mes'),d=new Date(),n=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
  for(var i=0;i<15;i++){var x=new Date(d.getFullYear(),d.getMonth()+i,1),o=document.createElement('option');o.value=x.getFullYear()+'-'+('0'+(x.getMonth()+1)).slice(-2)+'-01';o.textContent=n[x.getMonth()]+' de '+x.getFullYear();sel.appendChild(o)}
})();
