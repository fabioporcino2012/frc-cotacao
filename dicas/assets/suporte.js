/* Página de suporte FRC (tarefa 20215). */
(function(){
  var $=function(i){return document.getElementById(i)},f=$('sup'),b=$('btn'),ddi=$('ddi'),fone=$('fone'),ocupado=false;
  var q=new URLSearchParams(location.search);
  function valida(p,d){
    if(!d)return 'Digite o seu WhatsApp para a gente falar com você.';
    if(/^(\d)\1+$/.test(d)||/(\d)\1{6,}/.test(d)||/0{6,}$/.test(d)||/12345678|87654321/.test(d))return 'Esse número parece não existir. Confere, por favor?';
    if(p==='55'&&!/^[1-9][1-9]9\d{8}$/.test(d))return 'O celular do Brasil tem DDD + 9 dígitos. Exemplo: (11) 99812-4577.';
    if(p==='1'&&!/^[2-9]\d\d[2-9]\d{6}$/.test(d))return 'O número dos EUA tem 10 dígitos. Exemplo: (407) 555-0182.';
    if(!p&&(d.length<9||d.length>15))return 'Digite o código do país e o número completo, por favor.';
    return '';
  }
  b.disabled=false;
  f.addEventListener('submit',function(e){
    e.preventDefault();if(ocupado)return;$('err').textContent='';$('falha').hidden=true;
    var nome=$('nome').value.trim(),d=fone.value.replace(/\D/g,''),p=ddi.value,m=$('motivo').value,r=$('reserva').value.trim();
    if(p&&d.indexOf(p)===0&&d.length>(p==='55'?11:10))d=d.slice(p.length);
    var er=nome.length<2?'Escreva o seu nome, por favor.':valida(p,d)||(m?'':'Escolha sobre o que é, para a gente te passar para a pessoa certa.');
    if(er){$('err').textContent=er;return}
    ocupado=true;b.disabled=true;b.textContent='Enviando...';
    fetch('https://abjzskmxfcqsxcoybsdg.supabase.co/functions/v1/frc-suporte-landing',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
      nome:nome,fone:p+d,reserva:r,motivo:m,detalhe:$('detalhe').value,de:q.get('de')||'',post:q.get('post')||'',sid:(window.frcRastreio||{}).sid||''})})
    .then(function(x){return x.json()})
    .then(function(j){if(!j||!j.ok)throw 0;
      $('seguir').href='https://wa.me/14074586695?text='+encodeURIComponent('Oi! Sou '+nome+', preciso de ajuda do Suporte ('+$('motivo').selectedOptions[0].text+').'+(r?' Reserva: '+r:''));
      f.hidden=true;$('pronto').hidden=false;window.scrollTo(0,0);})
    .catch(function(){ocupado=false;b.disabled=false;b.textContent='Tentar de novo';$('falha').hidden=false});
  });
})();
