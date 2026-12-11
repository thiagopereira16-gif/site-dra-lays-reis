#!/usr/bin/env python3
"""Gera o site, a página de links, os redirecionamentos, os QR codes e os
impressos que levam ao WhatsApp profissional da Dra. Lays Reis.

Uso:
    python3 build.py              # gera dist/ (campos pendentes ficam destacados)
    python3 build.py --producao   # recusa gerar se restar campo [PREENCHER]
"""
import html
import json
import re
import datetime
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent
DIST = RAIZ / "dist"
CFG = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))

# Origens: código usado na URL -> (rótulo interno, trecho que o paciente envia)
ORIGENS = {
    "site": ("Site", "vim pelo site"),
    "instagram": ("Instagram (link da bio)", "vim pelo Instagram"),
    "facebook": ("Facebook", "vim pelo Facebook"),
    "google": ("Google Perfil da Empresa / Maps", "vim pelo Google"),
    "google-ads": ("Anúncio no Google", "vim pelo anúncio do Google"),
    "meta-ads": ("Anúncio no Instagram/Facebook", "vim pelo anúncio"),
    "impresso": ("Panfleto e cartão", "vi o panfleto"),
    "indicacao": ("Indicação de outro profissional", "fui indicado(a)"),
    "recepcao": ("QR code na recepção", "estou na recepção"),
}
QR_ORIGENS = ["impresso", "indicacao", "recepcao"]

ICONE_ZAP = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3'
    'A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7'
    '-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6'
    '-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6a2.7 2.7 0 0 0 1.8'
    '-1.3 2.2 2.2 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3Z"/></svg>'
)

pendencias = []


def pend(valor):
    return isinstance(valor, str) and valor.strip().startswith("[PREENCHER")


def v(chave):
    """Valor do config já escapado; pendências ficam destacadas em amarelo."""
    valor = CFG.get(chave, "")
    if pend(valor):
        pendencias.append(chave)
        return f'<span class="pendente">{html.escape(valor)}</span>'
    return html.escape(valor)


def numero_whatsapp():
    digitos = re.sub(r"\D", "", CFG.get("whatsapp", ""))
    if pend(CFG.get("whatsapp", "")) or len(digitos) not in (10, 11):
        return None
    return "55" + digitos


WA = numero_whatsapp()
if WA is None:
    pendencias.append("whatsapp")


def mensagem(origem):
    return (f"Olá! Gostaria de agendar uma consulta com a {CFG['medica_nome']} "
            f"({ORIGENS[origem][1]}).")


def link_wa(origem):
    if WA is None:
        return "#whatsapp-nao-configurado"
    return f"https://wa.me/{WA}?text={quote(mensagem(origem))}"


RQE = CFG.get("rqe_geriatria", "").strip()
POS = CFG.get("pos_lato_sensu", "").strip()
if RQE:
    TITULO = "Médica geriatra"
elif POS:
    # Fórmula da Resolução CFM 2.336/2023 para pós-graduação lato sensu
    TITULO = f"MÉDICA com pós-graduação em {html.escape(POS)} – NÃO ESPECIALISTA"
else:
    TITULO = "Médica"
REGISTRO = f"CRM-BA {v('crm')}" + (f" · RQE {html.escape(RQE)}" if RQE else "")
NOME = html.escape(CFG["medica_nome"])
INICIAIS = "".join(p[0] for p in CFG["medica_nome"].replace("Dra.", "").split()[:2]).upper()
DOMINIO = CFG.get("dominio", "").rstrip("/")


def botao(origem, texto="Agendar pelo WhatsApp", classe="btn btn-zap"):
    return (f'<a class="{classe}" data-zap data-robo data-origem="{origem}" href="{link_wa(origem)}" '
            f'target="_blank" rel="noopener">{ICONE_ZAP}<span>{texto}</span></a>')


def rastreamento():
    """Banner de consentimento e tags opcionais. Nada carrega sem aceite."""
    ga, px = CFG.get("ga4_id", "").strip(), CFG.get("meta_pixel_id", "").strip()
    gtm = CFG.get("gtm_id", "").strip()
    links_origem = json.dumps({k: link_wa(k) for k in ORIGENS}, ensure_ascii=False)
    js_origem = f"""
<script>
// Ajusta a mensagem do WhatsApp conforme a origem da visita (?origem= ou utm_source=)
(function () {{
  var links = {links_origem};
  var p = new URLSearchParams(location.search);
  var o = p.get('origem') || p.get('utm_source');
  if (o && links[o]) {{
    document.querySelectorAll('a[data-zap]').forEach(function (a) {{ a.href = links[o]; a.dataset.origem = o; }});
  }}
}})();
</script>"""
    if not ga and not px and not gtm:
        return js_origem
    carregar = []
    if gtm:
        carregar.append(f"""window.dataLayer=window.dataLayer||[];dataLayer.push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});
      var g=document.createElement('script');g.async=1;g.src='https://www.googletagmanager.com/gtm.js?id={gtm}';document.head.appendChild(g);""")
    if ga:
        carregar.append(f"""var s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtag/js?id={ga}';document.head.appendChild(s);
      window.dataLayer=window.dataLayer||[];window.gtag=function(){{dataLayer.push(arguments)}};gtag('js',new Date());gtag('config','{ga}');""")
    if px:
        carregar.append(f"""!function(f,b,e,v,n,t,s){{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)}};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
      fbq('init','{px}');fbq('track','PageView');""")
    return js_origem + f"""
<div class="cookies" id="cookies" role="dialog" aria-label="Aviso de cookies">
  Usamos cookies de medição para saber quais canais trazem visitas. Nenhum dado de saúde é coletado.
  <a href="privacidade/">Política de privacidade</a>.
  <div class="acoes"><button class="btn btn-zap" id="ck-sim">Aceitar</button>
  <button class="btn btn-borda" id="ck-nao">Recusar</button></div>
</div>
<script>
(function () {{
  function carregar() {{ {''.join(carregar)} }}
  var c = localStorage.getItem('consentimento');
  var box = document.getElementById('cookies');
  if (c === 'sim') carregar(); else if (!c) box.style.display = 'block';
  document.getElementById('ck-sim').onclick = function () {{ localStorage.setItem('consentimento','sim'); box.style.display='none'; carregar(); }};
  document.getElementById('ck-nao').onclick = function () {{ localStorage.setItem('consentimento','nao'); box.style.display='none'; }};
  document.addEventListener('click', function (e) {{
    var a = e.target.closest('a[data-zap]');
    if (!a || localStorage.getItem('consentimento') !== 'sim') return;
    if (window.gtag) gtag('event', 'clique_whatsapp', {{ origem: a.dataset.origem }});
    if (window.dataLayer) dataLayer.push({{ event: 'clique_whatsapp', origem: a.dataset.origem || 'site', via: 'botao' }});
    if (window.fbq) fbq('track', 'Contact');
  }});
}})();
</script>"""


def pagina(titulo, descricao, corpo, raiz="", extra_head="", caminho=None, robo=True):
    canon = f'<link rel="canonical" href="{DOMINIO}/{caminho}">' if DOMINIO and caminho is not None else ""
    verif = CFG.get("google_site_verification", "").strip()
    verif = f'<meta name="google-site-verification" content="{html.escape(verif)}">' if verif else ""
    foto_og = CFG.get("foto_principal", "")
    og_img = f'<meta property="og:image" content="{DOMINIO}/static/img/{foto_og}">' if DOMINIO and foto_og else ""
    robo_js = ""
    if robo:
        conf = {
            "wa": WA or "",
            "nome": CFG["medica_nome"],
            "foto": f"{raiz}static/img/{CFG.get('foto_principal', '')}",
            "faqs": [{"p": p, "r": html.escape(r)} for p, r in faqs_robo()],
            "origens": {k: o[1] for k, o in ORIGENS.items()},
        }
        robo_js = (f'<script>window.ROBO = {json.dumps(conf, ensure_ascii=False)};</script>'
                   f'<script src="{raiz}static/robo.js" defer></script>')
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{descricao}">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{descricao}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
{og_img}
<meta name="theme-color" content="#24174a">
{verif}
{canon}
<link rel="stylesheet" href="{raiz}static/style.css">
<link rel="preload" href="{raiz}static/fonts/great-vibes.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{raiz}static/fonts/jakarta.woff2" as="font" type="font/woff2" crossorigin>
{extra_head}
</head>
<body>
{corpo}
{robo_js}
<script>
(function () {{
  if (!('IntersectionObserver' in window)) return;
  var alvos = document.querySelectorAll('.item, .lista-check li, details, section h2, .sinais li');
  var obs = new IntersectionObserver(function (es) {{
    es.forEach(function (e) {{ if (e.isIntersecting) {{ e.target.classList.add('visivel'); obs.unobserve(e.target); }} }});
  }}, {{ rootMargin: '0px 0px -40px 0px' }});
  alvos.forEach(function (el, i) {{ el.classList.add('revelar'); el.style.transitionDelay = (i % 4) * 70 + 'ms'; obs.observe(el); }});
}})();
</script>
</body>
</html>
"""


def faqs_robo():
    def val(k):
        x = CFG.get(k, "")
        return "Essa informação será confirmada pelo WhatsApp." if pend(x) else x
    return [
        ("Onde é o consultório?", f"{val('endereco')}, {val('local_nome')}, {CFG['cidade']}."),
        ("Atende plano de saúde?", "Não. O atendimento é somente particular. Valores e horários pelo WhatsApp."),
        ("Quais os horários?", val("horarios")),
        ("Quanto tempo dura a consulta?", val("duracao_consulta")),
        ("O que levar na primeira consulta?", "Documento com foto, todos os remédios em uso "
         "ou as receitas, exames recentes e, se possível, um acompanhante que conheça a rotina do paciente."),
        ("Atende em casa?", val("atende_domicilio")),
        ("É uma emergência", "Em caso de emergência, não aguarde: ligue 192 (SAMU) ou procure o pronto-atendimento mais próximo."),
    ]


# ---------------------------------------------------------------- conteúdos
def carregar_posts():
    import yaml
    import markdown
    hoje = datetime.date.today()
    posts = []
    for arq in sorted((RAIZ / "conteudos").glob("*.md")):
        bruto = arq.read_text(encoding="utf-8")
        _, fm, corpo = bruto.split("---", 2)
        meta = yaml.safe_load(fm)
        data = meta["data"] if isinstance(meta["data"], datetime.date) else datetime.date.fromisoformat(str(meta["data"]))
        if data > hoje:
            continue  # agendado: só publica na data
        meta["data"] = data
        meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", arq.stem)
        meta["html"] = markdown.markdown(corpo, extensions=["extra"])
        posts.append(meta)
    posts.sort(key=lambda p: (p["data"], p["slug"]), reverse=True)
    return posts


def data_br(d):
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
             "setembro", "outubro", "novembro", "dezembro"]
    return f"{d.day} de {meses[d.month - 1]} de {d.year}"


def cartao_post(p, raiz):
    return (f'<a class="item card-post" data-cat="{html.escape(p["categoria"])}" href="{raiz}conteudos/{p["slug"]}/">'
            f'<span class="cat">{html.escape(p["categoria"])}</span><h3>{html.escape(p["titulo"])}</h3>'
            f'<p>{html.escape(p["resumo"])}</p><time datetime="{p["data"]}">{data_br(p["data"])}</time></a>')


def topo(raiz):
    return f"""<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="topo"><div class="wrap">
  <a class="marca" href="{raiz or './'}"><strong class="assinatura">{NOME}</strong><span>Atendimento ao Idoso</span></a>
  <nav class="menu" aria-label="Seções"><a href="{raiz}#atendimento">Atendimento</a><a href="{raiz}conteudos/">Conteúdos</a>
  <a href="{raiz}#sobre">A médica</a><a href="{raiz}#onde">Onde</a></nav>
  <a class="btn btn-zap" href="{link_wa('site')}" data-robo>{ICONE_ZAP}<span>Fale comigo</span></a>
</div></header>"""


def rodape(raiz):
    return f"""<footer><div class="wrap">
  <div><strong>{NOME}</strong> · {TITULO} · {REGISTRO}</div>
  <div>{v('local_nome')} · {v('endereco')} · {html.escape(CFG['cidade'])}</div>
  <div class="aviso">As informações deste site têm caráter informativo e não substituem a consulta médica.
  Em caso de emergência, ligue 192 (SAMU).</div>
  <div><a href="{raiz}conteudos/">Conteúdos</a> · <a href="{raiz}privacidade/">Política de privacidade</a></div>
</div></footer>"""


def chamada_robo(raiz):
    return f"""<aside class="chamada-robo"><img src="{raiz}static/img/{CFG.get('foto_principal', '')}" alt="">
  <div><strong>Ficou com alguma dúvida?</strong><br>Converse com a assistente e fale direto com a {NOME} pelo WhatsApp.</div>
  <a class="btn btn-zap" href="{link_wa('site')}" data-robo>{ICONE_ZAP}<span>Conversar agora</span></a></aside>"""


def pagina_conteudos(posts):
    raiz = "../"
    cats = sorted({p["categoria"] for p in posts})
    filtros = '<button type="button" aria-pressed="true" data-f="">Todos</button>' + "".join(
        f'<button type="button" aria-pressed="false" data-f="{html.escape(c)}">{html.escape(c)}</button>' for c in cats)
    cards = "\n".join(cartao_post(p, raiz) for p in posts)
    corpo = f"""{topo(raiz)}
<main id="conteudo"><section><div class="wrap">
  <h1>Conteúdos sobre saúde da pessoa idosa</h1>
  <p class="intro">Pesquisas, curiosidades e respostas às dúvidas mais frequentes de pacientes e familiares,
  com referências científicas. Novos conteúdos toda semana.</p>
  <div class="filtros" role="group" aria-label="Filtrar por tema">{filtros}</div>
  <div class="grade" id="lista">{cards}</div>
  {chamada_robo(raiz)}
</div></section></main>
{rodape(raiz)}
<script>
document.querySelectorAll('.filtros button').forEach(function (b) {{
  b.onclick = function () {{
    document.querySelectorAll('.filtros button').forEach(function (x) {{ x.setAttribute('aria-pressed', x === b); }});
    document.querySelectorAll('#lista .card-post').forEach(function (c) {{
      c.style.display = !b.dataset.f || c.dataset.cat === b.dataset.f ? '' : 'none';
    }});
  }};
}});
</script>
{rastreamento()}"""
    return pagina(f"Conteúdos sobre saúde do idoso | {NOME}",
                  "Dúvidas frequentes, pesquisas e curiosidades sobre a saúde da pessoa idosa, com referências científicas.",
                  corpo, raiz=raiz, caminho="conteudos/")


def pagina_post(p):
    raiz = "../../"
    refs = "".join(f'<li>{html.escape(r["texto"])} <a href="{html.escape(r["url"])}" target="_blank" rel="noopener">Acessar</a></li>'
                   for r in p.get("referencias", []))
    faq = p.get("faq") or []
    faq_html = "".join(f"<details><summary>{html.escape(q['p'])}</summary><p>{html.escape(q['r'])}</p></details>" for q in faq)
    revisao = (f"Revisado pela {NOME} em {data_br(p['revisado_em'])}." if p.get("revisado_em")
               else f"Conteúdo informativo. Responsável técnica: {NOME}, {TITULO}, {REGISTRO}.")
    schema = [{
        "@context": "https://schema.org", "@type": "MedicalWebPage", "headline": p["titulo"],
        "description": p["resumo"], "datePublished": str(p["data"]), "inLanguage": "pt-BR",
        "keywords": ", ".join(p.get("palavras_chave", [])),
        "publisher": {"@type": "Person", "name": CFG["medica_nome"]},
        "citation": [r["url"] for r in p.get("referencias", [])],
    }]
    if faq:
        schema.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q["p"], "acceptedAnswer": {"@type": "Answer", "text": q["r"]}} for q in faq]})
    head = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in schema)
    outros = [x for x in POSTS if x["slug"] != p["slug"]][:3]
    corpo = f"""{topo(raiz)}
<main id="conteudo"><section><div class="wrap artigo">
  <p class="meta"><a href="../">Conteúdos</a> · {html.escape(p['categoria'])} · <time datetime="{p['data']}">{data_br(p['data'])}</time></p>
  <h1>{html.escape(p['titulo'])}</h1>
  <p class="intro">{html.escape(p['resumo'])}</p>
  {p['html']}
  {('<h2>Perguntas frequentes</h2>' + faq_html) if faq else ''}
  {chamada_robo(raiz)}
  <div class="referencias"><strong>Referências</strong><ol>{refs}</ol>
  <p>{revisao} Este conteúdo não substitui a consulta médica.</p></div>
</div></section>
{('<section class="alt"><div class="wrap"><h2>Leia também</h2><div class="grade">' + ''.join(cartao_post(x, raiz) for x in outros) + '</div></div></section>') if outros else ''}
</main>
{rodape(raiz)}
{rastreamento()}"""
    return pagina(f"{p['titulo']} | {NOME}", html.escape(p["resumo"]), corpo, raiz=raiz,
                  extra_head=head, caminho=f"conteudos/{p['slug']}/")


POSTS = []


def foto(chave, classe, eager=False, raiz=""):
    arq = CFG.get(chave, "").strip()
    if not arq:
        return ""
    carga = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<div class="{classe}"><img src="{raiz}static/img/{html.escape(arq)}" '
            f'alt="{NOME}, médica" {carga}></div>')


def site():
    def item_formacao(f):
        texto = html.escape(f)
        return f'<li><span class="pendente">{texto}</span></li>' if pend(f) else f"<li>{texto}</li>"
    formacao = "".join(item_formacao(f) for f in CFG.get("formacao", []))
    if any(pend(f) for f in CFG.get("formacao", [])):
        pendencias.append("formacao")
    mapa = "https://www.google.com/maps/search/?api=1&query=" + quote(
        f"{CFG.get('endereco', '')} {CFG['cidade']}")
    foto_hero = foto("foto_principal", "foto-hero", eager=True)
    if foto_hero:
        chips = ('<a class="chip chip-1" href="#" data-robo><span class="ponto"></span><span>Agende pelo WhatsApp'
                 '<small>Converse direto com a médica</small></span></a>'
                 '<div class="chip chip-2"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                 'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 '
                 '5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/></svg></span>'
                 '<span>Cuidado integral<small>Paciente e família juntos</small></span></div>')
        foto_hero = foto_hero[:-len("</div>")] + chips + "</div>"
    foto_sobre = foto("foto_sobre", "foto-sobre") or f'<div class="monograma" aria-hidden="true">{INICIAIS}</div>'
    titulo_pag = f"{NOME} | Atendimento ao Idoso em Vitória da Conquista"
    recentes = ""
    if POSTS:
        recentes = ('<section id="conteudos-recentes"><div class="wrap"><span class="eyebrow">Novidades toda semana</span><h2>Conteúdos recentes</h2>'
                    '<p class="intro">Pesquisas, curiosidades e dúvidas frequentes sobre a saúde da pessoa idosa.</p>'
                    '<div class="grade">' + "".join(cartao_post(p, "") for p in POSTS[:3]) +
                    '</div><div class="acoes"><a class="btn btn-borda" href="conteudos/">Ver todos os conteúdos</a></div></div></section>')
    descricao = (f"{CFG['medica_nome']}, médica, CRM-BA {CFG['crm']}. Atendimento ao idoso em Vitória da Conquista/BA: "
                 "avaliação global, revisão de medicamentos e acompanhamento. Fale pelo WhatsApp.")
    schema = {
        "@context": "https://schema.org", "@type": "Physician", "name": CFG["medica_nome"],
        "telephone": ("+" + WA) if WA else "", "description": TITULO.replace("–", "-"),
        "image": (DOMINIO + "/static/img/" + CFG.get("foto_principal", "")) if DOMINIO else "",
        "address": {"@type": "PostalAddress", "streetAddress": CFG.get("endereco", ""),
                    "addressLocality": "Vitória da Conquista", "addressRegion": "BA", "addressCountry": "BR"},
    }
    if RQE:
        schema["medicalSpecialty"] = "Geriatric"
    if DOMINIO:
        schema["url"] = DOMINIO + "/"
    head = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'

    corpo = f"""
{topo("")}

<main id="conteudo">
<section class="hero"><div class="wrap">
  <div>
    <h1 class="assinatura">{NOME}</h1>
    <span class="filete"></span>
    <p class="tema">Atendimento ao Idoso</p>
    <p class="lead">Cuidado integral e personalizado para mais qualidade de vida e autonomia, com tempo
    para ouvir o paciente e a família.</p>
    <div class="acoes"><a class="btn btn-zap" href="{link_wa('site')}" data-robo>{ICONE_ZAP}<span>Conversar com a {NOME}</span></a>
      <a class="btn btn-borda" href="#atendimento">Conheça o atendimento</a></div>
    <p class="nota">{html.escape(CFG['cidade'])} · A mensagem já vai pronta. É só tocar no botão e enviar.</p>
  </div>
  {foto_hero}
</div></section>

<section class="sinais"><div class="wrap">
  <h2>Quando vale a pena marcar uma consulta</h2>
  <ul>
    <li>Quedas ou medo de cair</li>
    <li>Esquecimentos ou mudança de comportamento</li>
    <li>Uso de muitos medicamentos ao mesmo tempo</li>
    <li>Depois de internação ou cirurgia</li>
    <li>Pressão alta, diabetes e outras condições de longa duração</li>
    <li>Perda de peso, de apetite ou de ânimo</li>
  </ul>
</div></section>

<section id="atendimento"><div class="wrap">
  <span class="eyebrow">Como é o atendimento</span>
  <h2>Atendimento voltado à pessoa idosa</h2>
  <p class="intro">A consulta olha para a pessoa como um todo, e não apenas para cada doença
  isoladamente. O objetivo é preservar a autonomia, a segurança e a qualidade de vida.</p>
  <div class="grade">
    <div class="item"><h3>Avaliação global</h3><p>Além das queixas e dos exames, são avaliados memória,
    humor, equilíbrio e marcha, nutrição, sono, visão e audição, e a capacidade de realizar as atividades
    do dia a dia.</p></div>
    <div class="item"><h3>Revisão de medicamentos</h3><p>Todos os remédios em uso são revistos em conjunto,
    inclusive os receitados por outros médicos, para reduzir riscos e simplificar a rotina.</p></div>
    <div class="item"><h3>Plano de cuidado</h3><p>Orientações por escrito, combinadas com o paciente e a
    família, e acompanhamento com retornos programados.</p></div>
    <div class="item"><h3>Família junto</h3><p>O familiar ou cuidador é bem-vindo na consulta e participa
    das decisões. Muitas vezes é ele quem percebe as primeiras mudanças.</p></div>
  </div>
</div></section>

<section id="temas"><div class="wrap">
  <span class="eyebrow">Informação de qualidade</span>
  <h2>Temas de saúde da pessoa idosa</h2>
  <p class="intro">Informações gerais para pacientes e familiares. Elas não substituem a avaliação
  individual em consulta.</p>
  <div class="grade grade-temas">
    <article class="item"><h3>Quedas</h3><p>Uma queda pode ser o primeiro sinal de que algo mudou: força muscular, visão, pressão, efeito de remédios ou riscos dentro de casa. Avaliar a causa e adaptar o ambiente ajuda a prevenir a próxima.</p></article>
    <article class="item"><h3>Memória e comportamento</h3><p>Esquecimentos frequentes, confusão, desorientação ou mudança de humor não devem ser vistos apenas como coisa da idade. Merecem avaliação, porque há causas tratáveis.</p></article>
    <article class="item"><h3>Muitos medicamentos</h3><p>Quem usa vários remédios, receitados por médicos diferentes, tem mais risco de interações e efeitos indesejados. A revisão periódica de tudo o que está em uso é parte central do cuidado.</p></article>
    <article class="item"><h3>Doenças de longa duração</h3><p>Pressão alta, diabetes, colesterol, problemas do coração, dos rins e da tireoide costumam aparecer juntos. O acompanhamento integrado evita tratamentos que se contradizem.</p></article>
    <article class="item"><h3>Sono</h3><p>Dormir mal, cochilar demais durante o dia ou acordar muitas vezes à noite afeta a memória, o humor e o risco de quedas. Vale investigar antes de recorrer a remédios para dormir.</p></article>
    <article class="item"><h3>Alimentação e peso</h3><p>Perda de peso sem explicação, falta de apetite ou dificuldade para mastigar e engolir são sinais de alerta. Nutrição adequada preserva força e autonomia.</p></article>
    <article class="item"><h3>Mobilidade e atividade física</h3><p>Manter-se ativo, com orientação adequada à condição de cada um, ajuda a preservar o equilíbrio, a força e a independência no dia a dia.</p></article>
    <article class="item"><h3>Saúde emocional</h3><p>Tristeza persistente, isolamento, perda de interesse e ansiedade também atingem a pessoa idosa e precisam de atenção, assim como as mudanças de rotina após a aposentadoria ou uma perda.</p></article>
    <article class="item"><h3>Vacinação</h3><p>A pessoa idosa tem calendário de vacinação próprio. Manter as vacinas em dia, conforme orientação do Ministério da Saúde, é uma das medidas de prevenção mais simples.</p></article>
    <article class="item"><h3>Cuidar de quem cuida</h3><p>Familiares e cuidadores também adoecem com a sobrecarga. Orientação sobre a rotina de cuidados e a divisão de tarefas faz parte do atendimento à família.</p></article>
  </div>
  <div class="acoes">{botao('site', 'Agendar consulta pelo WhatsApp')}</div>
</div></section>

{recentes}
<section class="alt" id="como-funciona"><div class="wrap">
  <span class="eyebrow">Passo a passo</span>
  <h2>Como funciona</h2>
  <div class="grade passos">
    <div class="item passo"><h3>Fale pelo WhatsApp</h3><p>Toque no botão verde. A equipe responde
    com os horários disponíveis e tira as dúvidas sobre o atendimento.</p></div>
    <div class="item passo"><h3>Consulta</h3><p>Conversa detalhada, exame clínico e revisão de exames
    e medicamentos. Duração: {v('duracao_consulta')}.</p></div>
    <div class="item passo"><h3>Acompanhamento</h3><p>Plano de cuidado combinado com o paciente e a
    família, com retornos programados.</p></div>
  </div>
  <div class="acoes">{botao('site', 'Quero agendar')}</div>
</div></section>

<section id="o-que-levar"><div class="wrap">
  <span class="eyebrow">Prepare-se</span>
  <h2>O que levar na primeira consulta</h2>
  <ul class="lista-check">
    <li>Documento com foto</li>
    <li>Todos os medicamentos em uso, nas caixas, ou as receitas</li>
    <li>Exames feitos nos últimos 12 meses</li>
    <li>Um acompanhante que conheça a rotina do paciente</li>
  </ul>
</div></section>

<section class="alt" id="sobre"><div class="wrap medica">
  {foto_sobre}
  <div>
    <span class="eyebrow">Quem vai cuidar de você</span>
    <h2 class="assinatura">{NOME}</h2>
    <p class="registro">{TITULO} · {REGISTRO}</p>
    <ul>{formacao}</ul>
  </div>
</div></section>

<section id="onde"><div class="wrap">
  <span class="eyebrow">Localização</span>
  <h2>Onde e quando</h2>
  <div class="grade">
    <div class="item"><h3>Endereço</h3><p>{v('local_nome')}<br>{v('endereco')}<br>{html.escape(CFG['cidade'])}</p>
      <a class="btn btn-borda" href="{mapa}" target="_blank" rel="noopener">Como chegar</a></div>
    <div class="item"><h3>Horários</h3><p>{v('horarios')}</p></div>
    <div class="item"><h3>Atendimento particular</h3><p>{v('convenios')}</p></div>
  </div>
</div></section>

<section class="alt" id="duvidas"><div class="wrap">
  <span class="eyebrow">Perguntas e respostas</span>
  <h2>Dúvidas frequentes</h2>
  <details><summary>Atende convênio?</summary><p>Não. {v('convenios')}</p></details>
  <details><summary>Faz atendimento em casa?</summary><p>{v('atende_domicilio')}</p></details>
  <details><summary>Quanto tempo dura a consulta?</summary><p>{v('duracao_consulta')}</p></details>
  <details><summary>Preciso ir com acompanhante?</summary><p>É recomendado. O acompanhante ajuda a
  contar a rotina e a entender as orientações.</p></details>
  <details><summary>Meu pai ou minha mãe não quer ir. O que fazer?</summary><p>É comum. Um familiar pode
  falar antes com a equipe pelo WhatsApp para entender como é a consulta e como conversar com o paciente.</p></details>
  <details><summary>Posso tirar dúvidas de saúde pelo WhatsApp?</summary><p>O WhatsApp serve para
  agendamento e informações sobre o atendimento. Orientações médicas são dadas em consulta.</p></details>
</div></section>

<section class="chamada"><div class="wrap">
  <h2>Vamos cuidar juntos</h2>
  <p>Agende a consulta pelo WhatsApp. A mensagem já vai pronta.</p>
  {botao('site', 'Agendar consulta pelo WhatsApp')}
</div></section>
</main>

{rodape("")}

{rastreamento()}"""
    return pagina(titulo_pag, descricao, corpo, extra_head=head, caminho="")


def links():
    mapa = "https://www.google.com/maps/search/?api=1&query=" + quote(
        f"{CFG.get('local_nome', '')} {CFG.get('endereco', '')} {CFG['cidade']}")
    corpo = f"""
<main class="links-pagina"><div class="links-caixa">
  <div class="monograma" aria-hidden="true">{INICIAIS}</div>
  <h1>{NOME}</h1>
  <p class="registro">{TITULO} · {REGISTRO}</p>
  <p class="nota">{html.escape(CFG['cidade'])}</p>
  {botao('instagram', 'Agendar consulta pelo WhatsApp')}
  <a class="btn btn-borda" href="../#como-funciona">Como funciona a consulta</a>
  <a class="btn btn-borda" href="../#o-que-levar">O que levar na primeira consulta</a>
  <a class="btn btn-borda" href="{mapa}" target="_blank" rel="noopener">Como chegar</a>
</div></main>
{rastreamento()}"""
    return pagina(f"{NOME} | Links", "Agende sua consulta pelo WhatsApp.", corpo, raiz="../")


def redirecionamento(origem):
    destino = link_wa(origem)
    corpo = f"""
<main class="redir"><div>
  <p>Abrindo o WhatsApp...</p>
  <p><a class="btn btn-zap" href="{destino}">{ICONE_ZAP}<span>Toque aqui se não abrir</span></a></p>
</div></main>
<script>location.replace({json.dumps(destino)});</script>"""
    head = f'<meta http-equiv="refresh" content="1;url={html.escape(destino)}"><meta name="robots" content="noindex">'
    return pagina(f"{NOME} | WhatsApp", "Redirecionando para o WhatsApp.", corpo, raiz="../../", extra_head=head, robo=False)


def privacidade():
    corpo = f"""
<header class="topo"><div class="wrap"><a class="marca" href="../"><strong>{NOME}</strong>
<span>{TITULO} · {REGISTRO}</span></a></div></header>
<main><section><div class="wrap" style="max-width:780px">
<h1>Política de privacidade</h1>
<p><strong>Responsável pelo tratamento dos dados:</strong> {v('responsavel_dados')}.</p>
<h2>O que este site coleta</h2>
<p>Este site não tem formulário e não pede dados de saúde. Ao tocar no botão de WhatsApp, você é levado ao
aplicativo WhatsApp, e a conversa passa a seguir as regras daquele serviço e desta política.</p>
<p>Se você aceitar os cookies, usamos ferramentas de medição (Google Tag Manager, Google Ads, Google Analytics e Pixel da Meta, quando
ativos) para saber de qual canal veio a visita e se houve clique no botão de WhatsApp. Esses dados não
identificam a sua condição de saúde. Se recusar, nenhuma ferramenta de medição é carregada.</p>
<h2>Conversas no WhatsApp</h2>
<p>Os dados informados na conversa (nome, telefone e informações para agendamento) são usados apenas para
agendar e organizar o atendimento. Não enviamos mensagens promocionais sem a sua autorização.</p>
<h2>Seus direitos</h2>
<p>Você pode pedir confirmação de tratamento, acesso, correção, eliminação de dados e revogação de
consentimento, nos termos do art. 18 da Lei 13.709/2018 (LGPD), pelo contato indicado acima.</p>
<p><a href="../">Voltar ao site</a></p>
</div></section></main>"""
    return pagina(f"Política de privacidade | {NOME}", "Política de privacidade.", corpo, raiz="../")


def qr_svg(origem):
    if WA is None:
        return None
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(link_wa(origem), image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    return img.to_string(encoding="unicode")


def impressos():
    qr = qr_svg("impresso")
    caixa_qr = qr if qr else '<div class="pendente" style="padding:20px">QR code: preencha o WhatsApp no config.json</div>'
    corpo = f"""
<style>
  body {{ background:#ddd; }}
  .folha {{ background:#fff; margin:20px auto; box-shadow:0 2px 10px rgba(0,0,0,.2); }}
  .cartao {{ width:85mm; height:55mm; padding:6mm; display:flex; gap:4mm; align-items:center; font-size:7.6pt; line-height:1.3; }}
  .cartao h1 {{ font-size:13pt; margin:0 0 1mm; }}
  .cartao .qr svg, .cartao .qr div {{ width:30mm; height:30mm; }}
  .flyer {{ width:148mm; min-height:210mm; padding:12mm; font-size:11pt; }}
  .flyer h1 {{ font-size:22pt; margin:0 0 4mm; }}
  .flyer .qr svg {{ width:45mm; height:45mm; }}
  .flyer ul {{ padding-left:5mm; }}
  .rotulo {{ text-align:center; font:600 10pt sans-serif; color:#555; margin-top:24px; }}
  @media print {{ body {{ background:#fff; }} .folha {{ box-shadow:none; margin:0; page-break-after:always; }} .rotulo {{ display:none; }} }}
</style>
<p class="rotulo">Cartão de visita (85 x 55 mm)</p>
<div class="folha cartao">
  <div style="flex:1"><h1>{NOME}</h1><div class="registro">{TITULO} · {REGISTRO}</div>
  <div style="margin-top:2mm">{v('local_nome')}<br>{v('endereco')}<br>{html.escape(CFG['cidade'])}</div>
  <div style="margin-top:2mm"><strong>Agende pelo WhatsApp:</strong> aponte a câmera para o código</div></div>
  <div class="qr">{caixa_qr}</div>
</div>
<p class="rotulo">Panfleto A5 (148 x 210 mm)</p>
<div class="folha flyer">
  <h1>Cuidado médico atento para quem você ama</h1>
  <p>Consultas com tempo para ouvir o paciente e a família, revisar os medicamentos e organizar o acompanhamento.</p>
  <p><strong>Vale a pena marcar uma consulta quando há:</strong></p>
  <ul><li>quedas ou medo de cair;</li><li>esquecimentos ou mudança de comportamento;</li>
  <li>uso de muitos medicamentos;</li><li>internação ou cirurgia recente;</li>
  <li>pressão alta, diabetes e outras condições de longa duração.</li></ul>
  <div style="display:flex;gap:8mm;align-items:center;margin-top:8mm">
    <div class="qr">{caixa_qr}</div>
    <div><strong style="font-size:14pt">Agende pelo WhatsApp</strong><br>Aponte a câmera do celular para o código.
    A mensagem já vai pronta.</div>
  </div>
  <p style="margin-top:10mm"><strong>{NOME}</strong> · {TITULO} · {REGISTRO}<br>
  {v('local_nome')} · {v('endereco')} · {html.escape(CFG['cidade'])}<br>{v('horarios')}</p>
  <p style="font-size:8.5pt;color:#555">Material informativo. Não substitui a consulta médica. Emergência: 192 (SAMU).</p>
</div>"""
    return pagina(f"Impressos | {NOME}", "Impressos para impressão.", corpo, raiz="../", robo=False)


def gravar(caminho, conteudo):
    destino = DIST / caminho
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(conteudo, encoding="utf-8")


def main():
    producao = "--producao" in sys.argv
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(RAIZ / "static", DIST / "static")

    POSTS.extend(carregar_posts())
    gravar("index.html", site())
    gravar("conteudos/index.html", pagina_conteudos(POSTS))
    for p in POSTS:
        gravar(f"conteudos/{p['slug']}/index.html", pagina_post(p))
    gravar("links/index.html", links())
    gravar("privacidade/index.html", privacidade())
    gravar("impressos/index.html", impressos())
    for origem in ORIGENS:
        gravar(f"agendar/{origem}/index.html", redirecionamento(origem))

    for origem in QR_ORIGENS:
        svg = qr_svg(origem)
        if svg:
            gravar(f"qrcodes/whatsapp-{origem}.svg", svg)

    # Domínio próprio (ex.: https://www.dralaysreis.com.br): o GitHub Pages lê o arquivo CNAME
    host = re.sub(r"^https?://", "", DOMINIO).split("/")[0]
    if host and not host.endswith("github.io"):
        gravar("CNAME", host + "\n")

    if DOMINIO:
        gravar("robots.txt", f"User-agent: *\nDisallow: /agendar/\nDisallow: /impressos/\nSitemap: {DOMINIO}/sitemap.xml\n")
        urls = [("", datetime.date.today()), ("conteudos/", POSTS[0]["data"] if POSTS else datetime.date.today())]
        urls += [(f"conteudos/{p['slug']}/", p["data"]) for p in POSTS]
        corpo_sm = "".join(f"<url><loc>{DOMINIO}/{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
        gravar("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + corpo_sm + "</urlset>\n")

    # Tabela de links rastreáveis, por canal
    linhas = ["# Links de agendamento por canal", "",
              "Gerado por build.py. Cada link abre o WhatsApp com a mensagem que identifica o canal.", "",
              "| Canal | Link curto no site | Link direto do WhatsApp |", "|---|---|---|"]
    for origem, (rotulo, _) in ORIGENS.items():
        curto = f"{DOMINIO or '[domínio]'}/agendar/{origem}/"
        linhas.append(f"| {rotulo} | {curto} | {link_wa(origem)} |")
    gravar("LINKS.md", "\n".join(linhas) + "\n")

    unicas = sorted(set(pendencias))
    print(f"Site gerado em {DIST}")
    print("Título profissional usado:", TITULO)
    print("Conteúdos publicados:", len(POSTS))
    if unicas:
        print("Campos pendentes:", ", ".join(unicas))
        if producao:
            sys.exit("ERRO: modo produção recusado enquanto houver campos pendentes.")
    elif producao:
        print("Pronto para publicação.")


if __name__ == "__main__":
    main()
