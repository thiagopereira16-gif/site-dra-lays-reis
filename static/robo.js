/* Assistente virtual: conduz o visitante até o WhatsApp profissional da médica.
   Não envia dados a nenhum servidor: as respostas só compõem a mensagem do WhatsApp. */
(function () {
  var C = window.ROBO;
  if (!C) return;
  var origem = (function () {
    var p = new URLSearchParams(location.search);
    return p.get('origem') || p.get('utm_source') || C.origem || 'site';
  })();
  var dados = {};
  var deOnde = (C.origens && C.origens[origem]) || 'vim pelo site';
  deOnde = deOnde.charAt(0).toUpperCase() + deOnde.slice(1);

  var raiz = document.createElement('div');
  raiz.className = 'robo';
  raiz.innerHTML =
    '<div class="robo-balao" id="robo-balao" hidden>Olá! Posso te ajudar a falar com a ' + C.nome + '?</div>' +
    '<button class="robo-botao" id="robo-abrir" aria-expanded="false" aria-controls="robo-janela">' +
      '<img src="' + C.foto + '" alt=""><span class="robo-online"></span>' +
      '<span class="robo-rotulo">Fale com a ' + C.nome + '</span></button>' +
    '<section class="robo-janela" id="robo-janela" role="dialog" aria-label="Assistente virtual" hidden>' +
      '<header><img src="' + C.foto + '" alt=""><div><strong>' + C.nome + '</strong>' +
      '<small>Assistente virtual · responde na hora</small></div>' +
      '<button class="robo-fechar" id="robo-fechar" aria-label="Fechar">×</button></header>' +
      '<div class="robo-corpo" id="robo-corpo" aria-live="polite"></div>' +
      '<footer id="robo-rodape"></footer>' +
    '</section>';
  document.body.appendChild(raiz);

  var corpo = raiz.querySelector('#robo-corpo');
  var rodape = raiz.querySelector('#robo-rodape');
  var janela = raiz.querySelector('#robo-janela');
  var botaoAbrir = raiz.querySelector('#robo-abrir');
  var balao = raiz.querySelector('#robo-balao');
  var iniciado = false;

  function rolar() { corpo.scrollTop = corpo.scrollHeight; }

  function fala(texto, depois) {
    var dig = document.createElement('div');
    dig.className = 'msg bot digitando';
    dig.innerHTML = '<span></span><span></span><span></span>';
    corpo.appendChild(dig); rolar();
    setTimeout(function () {
      dig.className = 'msg bot';
      dig.innerHTML = texto;
      rolar();
      if (depois) depois();
    }, Math.min(400 + texto.length * 12, 1300));
  }

  function minha(texto) {
    var m = document.createElement('div');
    m.className = 'msg eu';
    m.textContent = texto;
    corpo.appendChild(m); rolar();
  }

  function opcoes(lista) {
    rodape.innerHTML = '';
    var box = document.createElement('div');
    box.className = 'robo-opcoes';
    lista.forEach(function (o) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = o.t;
      b.onclick = function () { rodape.innerHTML = ''; minha(o.t); o.f(); };
      box.appendChild(b);
    });
    rodape.appendChild(box);
  }

  function campo(placeholder, aoEnviar, pular) {
    rodape.innerHTML =
      '<form class="robo-campo"><input type="text" maxlength="60" autocomplete="off" placeholder="' + placeholder + '">' +
      '<button type="submit">Enviar</button></form>' +
      (pular ? '<button type="button" class="robo-pular">Prefiro não informar</button>' : '');
    var f = rodape.querySelector('form'), i = rodape.querySelector('input');
    i.focus();
    f.onsubmit = function (e) {
      e.preventDefault();
      var v = i.value.trim(); if (!v) return;
      rodape.innerHTML = ''; minha(v); aoEnviar(v);
    };
    var p = rodape.querySelector('.robo-pular');
    if (p) p.onclick = function () { rodape.innerHTML = ''; minha('Prefiro não informar'); aoEnviar(''); };
  }

  function linkWhats(texto) {
    return 'https://wa.me/' + C.wa + '?text=' + encodeURIComponent(texto);
  }

  function irWhats(texto) {
    var url = linkWhats(texto);
    try {
      if (window.gtag && localStorage.getItem('consentimento') === 'sim') gtag('event', 'clique_whatsapp', { origem: origem, via: 'robo' });
      if (window.dataLayer && localStorage.getItem('consentimento') === 'sim') dataLayer.push({ event: 'clique_whatsapp', origem: origem, via: 'robo' });
      if (window.fbq && localStorage.getItem('consentimento') === 'sim') fbq('track', 'Contact');
    } catch (e) {}
    rodape.innerHTML = '<a class="robo-zap" href="' + url + '" target="_blank" rel="noopener">Abrir conversa no WhatsApp</a>';
    window.open(url, '_blank', 'noopener');
  }

  function inicio() {
    fala('Olá! Sou a assistente virtual da <strong>' + C.nome + '</strong>. Em poucos passos eu te levo direto para conversar com ela no WhatsApp.', function () {
      fala('Como posso ajudar?', menu);
    });
  }

  function menu() {
    opcoes([
      { t: 'Quero agendar uma consulta', f: agendar },
      { t: 'Tenho uma dúvida sobre o atendimento', f: duvidas },
      { t: 'Falar direto no WhatsApp', f: direto }
    ]);
  }

  function direto() {
    fala('Perfeito! Estou abrindo o WhatsApp da ' + C.nome + ' para você.', function () {
      irWhats('Olá, ' + C.nome + '! ' + deOnde + ' e gostaria de conversar.');
    });
  }

  function agendar() {
    fala('Ótimo! A consulta é para quem?', function () {
      opcoes(['Para mim', 'Para meu pai ou minha mãe', 'Para outro familiar', 'Para alguém de quem eu cuido'].map(function (t) {
        return { t: t, f: function () { dados.para = t.replace('Para ', '').toLowerCase(); nome(); } };
      }));
    });
  }

  function nome() {
    fala('Qual é o primeiro nome do paciente?', function () {
      campo('Primeiro nome', function (v) { dados.nome = v; idade(); }, true);
    });
  }

  function idade() {
    fala('Qual a faixa de idade?', function () {
      opcoes(['60 a 69 anos', '70 a 79 anos', '80 anos ou mais', 'Menos de 60 anos'].map(function (t) {
        return { t: t, f: function () { dados.idade = t; pagamento(); } };
      }));
    });
  }

  function pagamento() {
    fala('Importante: o atendimento é <strong>somente particular</strong> (não atende planos de saúde). Podemos seguir?', function () {
      opcoes([
        { t: 'Sim, quero agendar', f: function () { dados.pagamento = 'Particular'; periodo(); } },
        { t: 'Quero saber o valor', f: function () { dados.pagamento = 'Particular – gostaria de saber o valor'; periodo(); } }
      ]);
    });
  }

  function periodo() {
    fala('Qual período é melhor para a consulta?', function () {
      opcoes(['Manhã', 'Tarde', 'Tanto faz'].map(function (t) {
        return { t: t, f: function () { dados.periodo = t; concluir(); } };
      }));
    });
  }

  function concluir() {
    var msg = 'Olá, ' + C.nome + '! ' + deOnde + ' e gostaria de agendar uma consulta.\n' +
      '• Para: ' + dados.para + '\n' +
      (dados.nome ? '• Paciente: ' + dados.nome + '\n' : '') +
      '• Idade: ' + dados.idade + '\n' +
      '• Atendimento: ' + dados.pagamento + '\n' +
      '• Período preferido: ' + dados.periodo;
    fala('Pronto! Preparei a mensagem com essas informações. É só tocar em <strong>enviar</strong> no WhatsApp que a ' + C.nome + ' recebe e responde com os horários disponíveis.', function () {
      fala('<small>Por segurança, não envie exames ou detalhes de saúde pelo chat antes da consulta. Em emergência, ligue 192 (SAMU).</small>', function () {
        irWhats(msg);
      });
    });
  }

  function duvidas() {
    fala('Escolha a sua dúvida:', function () {
      var lista = C.faqs.map(function (q) {
        return { t: q.p, f: function () { fala(q.r, depoisDuvida); } };
      });
      opcoes(lista);
    });
  }

  function depoisDuvida() {
    fala('Posso ajudar em algo mais?', function () {
      opcoes([
        { t: 'Agendar uma consulta', f: agendar },
        { t: 'Outra dúvida', f: duvidas },
        { t: 'Falar direto no WhatsApp', f: direto }
      ]);
    });
  }

  function abrir() {
    janela.hidden = false; balao.hidden = true;
    botaoAbrir.setAttribute('aria-expanded', 'true');
    raiz.classList.add('aberto');
    if (!iniciado) { iniciado = true; inicio(); }
  }
  function fechar() {
    janela.hidden = true;
    botaoAbrir.setAttribute('aria-expanded', 'false');
    raiz.classList.remove('aberto');
  }

  botaoAbrir.onclick = function () { janela.hidden ? abrir() : fechar(); };
  raiz.querySelector('#robo-fechar').onclick = fechar;
  balao.onclick = abrir;
  document.querySelectorAll('[data-robo]').forEach(function (el) {
    el.addEventListener('click', function (e) { e.preventDefault(); abrir(); });
  });
  window.abrirRobo = abrir;

  // Convite automático: balão após 4 s; janela abre sozinha só em telas grandes e uma vez por sessão.
  setTimeout(function () {
    if (!janela.hidden) return;
    if (window.innerWidth >= 900 && !sessionStorage.getItem('robo-auto')) {
      sessionStorage.setItem('robo-auto', '1'); abrir();
    } else { balao.hidden = false; }
  }, 4000);
})();
