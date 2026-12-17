/* Rastreio padrão FRC (tarefa 20215): pixel + clique de todo link/botão.
   Uso: <script src="https://cotacao.floridarentalcar.com.br/dicas/assets/rastreio.js" data-pagina="slug" defer></script> */
(function(){
  if(window.frcRastreio)return;
  var s=document.currentScript,PX='946623723392200';
  var pagina=(s&&s.getAttribute('data-pagina'))||location.pathname.replace(/^\/|\/$/g,'').replace(/\//g,'-')||'inicio';
  var EDGE='https://abjzskmxfcqsxcoybsdg.supabase.co/functions/v1/frc-pagina-evento';
  if(!window.fbq){
    !function(f,b,e,v,n,t,x){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;x=b.getElementsByTagName(e)[0];x.parentNode.insertBefore(t,x)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
    fbq('init',PX);fbq('track','PageView');
  }
  function novo(){return (window.crypto&&crypto.randomUUID)?crypto.randomUUID():'s'+Date.now()+Math.random().toString(16).slice(2)}
  var sid;try{sid=localStorage.getItem('frc_sid');if(!sid){sid=novo();localStorage.setItem('frc_sid',sid)}}catch(_){sid=novo()}
  var q=new URLSearchParams(location.search),utm={};
  ['utm_source','utm_medium','utm_campaign','utm_content','de','post'].forEach(function(k){if(q.get(k))utm[k]=q.get(k).slice(0,120)});
  function enviar(botao,texto,href){
    var b=JSON.stringify({sid:sid,pagina:pagina,botao:botao,texto:(texto||'').slice(0,120),href:(href||'').slice(0,400),url:location.origin+location.pathname,utm:utm});
    try{if(navigator.sendBeacon&&navigator.sendBeacon(EDGE,new Blob([b],{type:'text/plain'})))return}catch(_){}
    try{fetch(EDGE,{method:'POST',keepalive:true,headers:{'Content-Type':'text/plain'},body:b})}catch(_){}
  }
  function nome(el){
    var d=el.getAttribute('data-botao');if(d)return d;
    var h=(el.getAttribute('href')||'').toLowerCase();
    if(/wa\.me|whatsapp/.test(h))return 'whatsapp';
    if(/google\.[^/]+\/maps|maps\.app|goo\.gl\/maps/.test(h))return 'maps';
    if(/\.pdf($|\?)/.test(h))return 'pdf';
    if(/instagram\.com/.test(h))return 'instagram';
    if(/^tel:/.test(h))return 'telefone';
    if(/cotacao|reserv/.test(h))return 'cotacao';
    return (el.innerText||el.value||'botao').trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^a-z0-9]+/g,'-').slice(0,40)||'botao';
  }
  document.addEventListener('click',function(e){
    var el=e.target&&e.target.closest&&e.target.closest('a[href],button,input[type=submit],[data-botao]');
    if(!el)return;
    var b=nome(el);
    try{fbq('trackCustom','CliqueBotao',{pagina:pagina,botao:b})}catch(_){}
    enviar(b,el.innerText||el.value,el.getAttribute('href'));
  },true);
  window.frcRastreio={sid:sid,pagina:pagina,utm:utm,enviar:enviar};
  enviar('_visita','',document.referrer);
})();
