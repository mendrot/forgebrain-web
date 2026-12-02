#!/usr/bin/env python3
"""Gera o blog da forgeBRAIN a partir dos arquivos Markdown em content/blog/.

Saída:
  blog/index.html             índice do blog
  blog/<slug>/index.html      um por artigo
  sitemap.xml                 reescrito com a home + artigos

Uso:  python build_blog.py
Requer: pip install markdown
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("Instale a dependência: pip install markdown")

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content" / "blog"
OUT = ROOT / "blog"
INDEX_HTML = ROOT / "index.html"
SITE = "https://forgebrain.com.br"
WA = "5511982411760"
WA_MSG = "Ol%C3%A1%2C%20vim%20pelo%20blog%20da%20forgeBRAIN%20e%20gostaria%20de%20conversar."
GA_ID = "G-PPQ77QTZXH"

MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
          "agosto", "setembro", "outubro", "novembro", "dezembro"]


# ---------------------------------------------------------------- helpers
def fmt_date(d: date) -> str:
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def parse_front_matter(text: str):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise ValueError("arquivo sem cabeçalho ---")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        meta[k.strip()] = v
    return meta, m.group(2)


def site_css() -> str:
    """Copia tokens, base, botões, header e footer do index.html para manter o visual."""
    src = INDEX_HTML.read_text(encoding="utf-8")
    style = src[src.index("<style>") + len("<style>"): src.index("</style>")]
    a = style.index("/* ============ DESIGN TOKENS")
    b = style.index("/* ============ HERO")
    c = style.index("/* ============ FOOTER")
    return style[a:b] + style[c:]


BLOG_CSS = """
    /* ============ BLOG ============ */
    .blog-hero { padding: clamp(40px, 5vw, 64px) 0 clamp(28px, 3vw, 40px); border-bottom: 1px solid var(--border); background:
      radial-gradient(900px 400px at 80% -10%, rgba(240,112,32,.14), transparent 60%), var(--bg); }
    .blog-hero h1 { font-size: clamp(26px, 3.2vw, 38px); font-weight: 800; line-height: 1.1; letter-spacing: -.03em; max-width: 760px; }
    .blog-hero h1 em { font-style: normal; color: var(--accent); }
    .month { margin-top: clamp(28px, 4vw, 44px); }
    .month:first-child { margin-top: 0; }
    .month-h { display: flex; align-items: center; gap: 14px; font-family: var(--mono); font-size: 11px; font-weight: 600;
      letter-spacing: .14em; text-transform: uppercase; color: var(--accent); margin-bottom: 14px; }
    .month-h::after { content: ""; flex: 1; height: 1px; background: var(--border); }
    .post-list { display: flex; flex-direction: column; gap: 8px; max-width: 860px; }
    .post-row { display: grid; grid-template-columns: 54px 1fr auto; gap: 18px; align-items: center;
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px 20px;
      transition: transform .2s, border-color .2s; }
    .post-row:hover { transform: translateX(3px); border-color: var(--accent-line); }
    .post-day { font-family: var(--mono); font-size: 22px; font-weight: 600; color: var(--fg); line-height: 1; text-align: center; }
    .post-day small { display: block; font-size: 10px; color: var(--dim); letter-spacing: .08em; text-transform: uppercase; margin-top: 4px; }
    .post-row .cat { font-family: var(--mono); font-size: 10.5px; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); font-weight: 600; }
    .post-row h2 { font-size: 16.5px; line-height: 1.35; letter-spacing: -.01em; margin-top: 4px; max-width: none; }
    .post-row p { color: var(--muted); font-size: 13.5px; line-height: 1.55; margin-top: 4px;
      display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
    .post-min { font-family: var(--mono); font-size: 11px; color: var(--dim); white-space: nowrap; }
    @media (max-width: 600px) { .post-row { grid-template-columns: 44px 1fr; } .post-min { display: none; } .post-day { font-size: 18px; } }

    /* cards (leia também) */
    .post-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
    @media (max-width: 960px) { .post-grid { grid-template-columns: repeat(2, 1fr); } }
    @media (max-width: 600px) { .post-grid { grid-template-columns: 1fr; } }
    .post-card { display: flex; flex-direction: column; gap: 10px; background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 22px; transition: transform .2s, border-color .2s; }
    .post-card:hover { transform: translateY(-3px); border-color: var(--accent-line); }
    .post-card h2 { font-size: 17px; line-height: 1.3; letter-spacing: -.01em; max-width: none; }
    .post-card p { color: var(--muted); font-size: 14px; line-height: 1.6; flex: 1; }
    .post-meta { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-family: var(--mono); font-size: 11px;
      letter-spacing: .08em; text-transform: uppercase; color: var(--dim); }
    .post-meta .cat { color: var(--accent); font-weight: 600; }
    .post-meta .dot { width: 3px; height: 3px; border-radius: 50%; background: var(--dim); }
    .post-card .more { color: var(--accent); font-weight: 600; font-size: 14px; display: inline-flex; align-items: center; gap: 6px; }

    /* artigo */
    .article-head { padding: clamp(36px, 5vw, 56px) 0 clamp(20px, 2.5vw, 32px); }
    .crumbs { display: flex; gap: 8px; flex-wrap: wrap; font-size: 13px; color: var(--dim); margin-bottom: 22px; }
    .crumbs a:hover { color: var(--fg); }
    .article-head h1 { font-size: clamp(26px, 3.2vw, 38px); font-weight: 800; line-height: 1.15; letter-spacing: -.025em; max-width: 760px; }
    .article-head .lead { max-width: 760px; margin-top: 12px; font-size: 16px; }
    .article-head .post-meta { margin-top: 16px; }
    .article { max-width: 760px; margin: 0 auto; padding-bottom: clamp(48px, 6vw, 80px); font-size: 17px; line-height: 1.8; color: #D6DEF2; }
    .article > * + * { margin-top: 1.15em; }
    .article h2 { font-size: clamp(23px, 2.6vw, 30px); margin-top: 2em; letter-spacing: -.02em; max-width: none; color: var(--fg); }
    .article h3 { font-size: 20px; font-weight: 700; margin-top: 1.6em; color: var(--fg); }
    .article p strong, .article li strong { color: var(--fg); }
    .article ul, .article ol { padding-left: 1.3em; }
    .article ul { list-style: disc; }
    .article ol { list-style: decimal; }
    .article li { margin-top: .45em; }
    .article li::marker { color: var(--accent); }
    .article a { color: var(--accent); text-decoration: underline; text-decoration-color: var(--accent-line); text-underline-offset: 3px; }
    .article a:hover { text-decoration-color: var(--accent); }
    .article blockquote { border-left: 3px solid var(--accent); padding: 4px 0 4px 20px; color: var(--muted); font-style: italic; }
    .article table { width: 100%; border-collapse: collapse; font-size: 15px; margin-top: 1.4em; }
    .article th, .article td { text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--border); vertical-align: top; }
    .article th { font-family: var(--mono); font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--dim); font-weight: 600; }
    .article tr:nth-child(even) td { background: rgba(255,255,255,.02); }
    .article hr { border: 0; border-top: 1px solid var(--border); margin: 2em 0; }
    .article code { font-family: var(--mono); font-size: .9em; background: var(--surface); padding: 2px 6px; border-radius: 6px; }
    @media (max-width: 600px) { .article { font-size: 16px; } .article table { display: block; overflow-x: auto; } }

    /* CTA no fim do artigo */
    .post-cta { max-width: 760px; margin: 0 auto; border-radius: var(--radius); border: 1px solid var(--accent-line);
      background: linear-gradient(145deg, rgba(240,112,32,.16), rgba(240,112,32,.04)); padding: clamp(28px, 4vw, 44px); }
    .post-cta h2 { font-size: clamp(22px, 2.6vw, 30px); max-width: none; }
    .post-cta p { color: var(--muted); margin-top: 12px; line-height: 1.7; max-width: 620px; }
    .post-cta .ctas { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 24px; }

    .related { padding: clamp(48px, 6vw, 80px) 0; }
    .related h2 { font-size: 24px; margin-bottom: 22px; }
    .back { display: inline-flex; align-items: center; gap: 8px; color: var(--muted); font-size: 14px; margin-top: 28px; }
    .back:hover { color: var(--fg); }
"""

WA_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor"><path d="M.057 24l1.687-6.163c-1.041-1.804-1.588-3.849-1.587-5.946.003-6.556 '
          '5.338-11.891 11.893-11.891 3.181.001 6.167 1.24 8.413 3.488 2.245 2.248 3.481 5.236 3.48 8.414-.003 6.557-5.338 11.892-11.893 '
          '11.892-1.99-.001-3.951-.5-5.688-1.448L.057 24zm6.597-3.807c1.676.995 3.276 1.591 5.392 1.592 5.448 0 9.886-4.434 9.889-9.885.002-5.462'
          '-4.415-9.89-9.881-9.892-5.452 0-9.887 4.434-9.889 9.884-.001 2.225.651 3.891 1.746 5.634l-.999 3.648 3.742-.981zm11.387-5.464c-.074'
          '-.124-.272-.198-.57-.347-.297-.149-1.758-.868-2.031-.967-.272-.099-.47-.149-.669.149-.198.297-.768.967-.941 1.165-.173.198-.347.223'
          '-.644.074-.297-.149-1.255-.462-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149'
          '-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57'
          '-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 '
          '1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413z"/></svg>')


def page(title, description, canonical, body, ld, og_type="website", extra_meta=""):
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#0D1421">
  <meta property="og:site_name" content="forgeBRAIN Soluções">
  <meta property="og:locale" content="pt_BR">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:image" content="{SITE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{SITE}/og-image.png">{extra_meta}
  <link rel="icon" type="image/png" href="/logo_fundo.png">
  <link rel="canonical" href="{canonical}">

  <!-- Google tag (gtag.js) -->
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA_ID}');
  </script>

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">

  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
  </script>

  <style>
{site_css()}{BLOG_CSS}
  </style>
</head>
<body>

{HEADER}

<main>
{body}
</main>

{FOOTER}

<a class="wa-float" href="https://wa.me/{WA}?text={WA_MSG}" target="_blank" rel="noopener" aria-label="Falar no WhatsApp">
  {WA_SVG}
</a>

<script>
(function () {{
  var header = document.getElementById('header');
  function onScroll() {{ header.classList.toggle('scrolled', window.scrollY > 12); }}
  window.addEventListener('scroll', onScroll, {{ passive: true }}); onScroll();
  var burger = document.getElementById('burger'), mnav = document.getElementById('mobileNav');
  burger.addEventListener('click', function () {{
    var open = mnav.classList.toggle('open');
    burger.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  }});
  var io = new IntersectionObserver(function (entries) {{
    entries.forEach(function (e) {{ if (e.isIntersecting) {{ e.target.classList.add('in'); io.unobserve(e.target); }} }});
  }}, {{ threshold: 0.12, rootMargin: '0px 0px -40px 0px' }});
  document.querySelectorAll('.reveal').forEach(function (el) {{ io.observe(el); }});
  document.getElementById('year').textContent = new Date().getFullYear();
  document.querySelectorAll('a[href^="https://wa.me/"]').forEach(function (a) {{
    a.addEventListener('click', function () {{ if (typeof gtag === 'function') gtag('event', 'generate_lead', {{ method: 'whatsapp', source: 'blog' }}); }});
  }});
}})();
</script>
</body>
</html>
"""


NAV_LINKS = [("/#inicio", "Início"), ("/#solucoes", "Soluções"), ("/#servicos", "Serviços"),
             ("/#produtos", "Produtos"), ("/#como-trabalhamos", "Como trabalhamos"), ("/blog/", "Blog"),
             ("/#sobre", "Sobre"), ("/#contato", "Contato")]

HEADER = f"""<header id="header">
  <div class="wrap nav">
    <a href="/" class="logo" aria-label="forgeBRAIN Soluções — início">
      <img src="/logo_fundo.png" alt="Logo forgeBRAIN Soluções" width="38" height="38">
      <div>
        <div class="logo-name">forge<span>BRAIN</span></div>
        <div class="logo-sub">Soluções</div>
      </div>
    </a>
    <nav class="menu" aria-label="Navegação principal">
{chr(10).join(f'      <a href="{h}"{" class=\"active\"" if h == "/blog/" else ""}>{t}</a>' for h, t in NAV_LINKS)}
    </nav>
    <div class="nav-cta">
      <a href="/#contato" class="btn">Fale com a forgeBRAIN</a>
      <button class="burger" id="burger" aria-label="Abrir menu" aria-expanded="false" aria-controls="mobileNav">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </div>
</header>
  <nav class="mobile-nav" id="mobileNav" aria-label="Navegação móvel">
{chr(10).join(f'    <a href="{h}">{t}</a>' for h, t in NAV_LINKS)}
    <a href="/#contato" class="btn btn-lg">Fale com a forgeBRAIN</a>
  </nav>"""

FOOTER = f"""<footer>
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <a href="/" class="logo" aria-label="forgeBRAIN Soluções">
          <img src="/logo_fundo.png" alt="Logo forgeBRAIN Soluções" width="38" height="38">
          <div>
            <div class="logo-name">forge<span>BRAIN</span></div>
            <div class="logo-sub">Soluções</div>
          </div>
        </a>
        <p class="foot-desc">Consultoria, tecnologia, dados e IA para acelerar empresas. Forjamos soluções inteligentes para transformar desafios de negócio em resultado.</p>
      </div>
      <div>
        <div class="foot-h">Navegação</div>
        <div class="foot-links">
          <a href="/#inicio">Início</a>
          <a href="/#solucoes">Soluções</a>
          <a href="/#servicos">Serviços</a>
          <a href="/#produtos">Software as a Service</a>
          <a href="/blog/">Blog</a>
          <a href="/#contato">Contato</a>
        </div>
      </div>
      <div>
        <div class="foot-h">Contato</div>
        <div class="foot-links">
          <a href="mailto:contato@forgebrain.com.br"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg>contato@forgebrain.com.br</a>
          <a href="https://wa.me/{WA}" target="_blank" rel="noopener">{WA_SVG}WhatsApp +55 11 98241-1760</a>
        </div>
      </div>
    </div>
    <div class="foot-bottom">
      <span>© <span id="year">2026</span> forgeBRAIN Soluções. Todos os direitos reservados.</span>
      <span>CNPJ 67.521.057/0001-07</span>
    </div>
  </div>
</footer>"""

CTA = f"""<section class="section" style="padding-top:0">
  <div class="wrap">
    <div class="post-cta reveal">
      <span class="eyebrow">Próximo passo</span>
      <h2>Quer ver como isso funciona no seu negócio?</h2>
      <p>A primeira conversa com a forgeBRAIN é um diagnóstico inicial: entendemos o seu contexto e mapeamos onde tecnologia, dados e IA geram mais retorno para você. Sem compromisso com nenhuma ferramenta.</p>
      <div class="ctas">
        <a href="/#contato" class="btn btn-lg">Fale com a forgeBRAIN</a>
        <a href="https://wa.me/{WA}?text={WA_MSG}" target="_blank" rel="noopener" class="btn btn-lg btn-ghost">{WA_SVG} Chamar no WhatsApp</a>
      </div>
    </div>
  </div>
</section>"""


def post_meta(p, with_time=True):
    bits = [f'<span class="cat">{html.escape(p["category"])}</span>', '<span class="dot"></span>',
            f'<time datetime="{p["date"].isoformat()}">{fmt_date(p["date"])}</time>']
    if with_time:
        bits += ['<span class="dot"></span>', f'<span>{p["reading_time"]} min de leitura</span>']
    return f'<div class="post-meta">{" ".join(bits)}</div>'


def card(p, featured=False, delay=0):
    cls = "post-card featured reveal" if featured else "post-card reveal"
    d = f' data-delay="{delay}"' if delay else ""
    return f"""<a class="{cls}"{d} href="{p['url']}">
        {post_meta(p)}
        <h2>{html.escape(p['title'])}</h2>
        <p>{html.escape(p['description'])}</p>
        <span class="more">Ler artigo <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg></span>
      </a>"""


# ---------------------------------------------------------------- build
def load_posts():
    posts = []
    for f in sorted(CONTENT.glob("*.md")):
        meta, body = parse_front_matter(f.read_text(encoding="utf-8"))
        for k in ("title", "slug", "date", "category", "description"):
            if k not in meta:
                raise ValueError(f"{f.name}: falta '{k}' no cabeçalho")
        words = len(re.findall(r"\w+", body))
        posts.append({
            **meta,
            "date": date.fromisoformat(meta["date"]),
            "reading_time": int(meta.get("reading_time") or max(1, round(words / 200))),
            "url": f"/blog/{meta['slug']}/",
            "html": markdown.markdown(body, extensions=["tables", "sane_lists"]),
        })
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def related(p, posts, n=3):
    same = [q for q in posts if q is not p and q["category"] == p["category"]]
    other = [q for q in posts if q is not p and q["category"] != p["category"]]
    return (same + other)[:n]


def build_post(p, posts):
    url = SITE + p["url"]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BlogPosting", "@id": url + "#article", "headline": p["title"], "description": p["description"],
         "datePublished": p["date"].isoformat(), "dateModified": p["date"].isoformat(), "inLanguage": "pt-BR",
         "image": SITE + "/og-image.png", "mainEntityOfPage": url, "articleSection": p["category"],
         "author": {"@type": "Organization", "@id": SITE + "/#organization", "name": "forgeBRAIN Soluções"},
         "publisher": {"@type": "Organization", "@id": SITE + "/#organization", "name": "forgeBRAIN Soluções",
                       "logo": {"@type": "ImageObject", "url": SITE + "/logo_fundo.png"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]}
    rel = related(p, posts)
    rel_html = ""
    if rel:
        rel_html = f"""<section class="related section-alt">
  <div class="wrap">
    <h2>Leia também</h2>
    <div class="post-grid">
      {chr(10).join(card(q, delay=i) for i, q in enumerate(rel))}
    </div>
  </div>
</section>"""
    body = f"""<article>
  <div class="wrap">
    <header class="article-head">
      <nav class="crumbs" aria-label="Você está em"><a href="/">Início</a><span>/</span><a href="/blog/">Blog</a><span>/</span><span>{html.escape(p['category'])}</span></nav>
      <h1>{html.escape(p['title'])}</h1>
      <p class="lead">{html.escape(p['description'])}</p>
      {post_meta(p)}
    </header>
    <div class="article">
{p['html']}
      <a class="back" href="/blog/">← Voltar para o blog</a>
    </div>
  </div>
</article>
{CTA}
{rel_html}"""
    extra = f'\n  <meta property="article:published_time" content="{p["date"].isoformat()}">\n  <meta property="article:section" content="{html.escape(p["category"])}">'
    out = OUT / p["slug"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"{p['title']} | Blog forgeBRAIN", p["description"], url, body, ld, "article", extra), encoding="utf-8", newline="\n")


def build_index(posts):
    url = SITE + "/blog/"
    ld = {"@context": "https://schema.org", "@type": "Blog", "@id": url + "#blog", "url": url,
          "name": "Blog forgeBRAIN", "inLanguage": "pt-BR",
          "description": "Tecnologia, dados e inteligência artificial explicados para quem decide.",
          "publisher": {"@id": SITE + "/#organization"},
          "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": SITE + p["url"], "datePublished": p["date"].isoformat()} for p in posts]}
    groups = []
    for p in posts:
        key = (p["date"].year, p["date"].month)
        if not groups or groups[-1][0] != key:
            groups.append((key, []))
        groups[-1][1].append(p)
    sections = []
    for (y, m), items in groups:
        rows = "\n".join(f"""      <a class="post-row reveal" href="{p['url']}">
        <span class="post-day">{p['date'].day:02d}<small>{MONTHS[m - 1][:3]}</small></span>
        <div><span class="cat">{html.escape(p['category'])}</span><h2>{html.escape(p['title'])}</h2><p>{html.escape(p['description'])}</p></div>
        <span class="post-min">{p['reading_time']} min</span>
      </a>""" for p in items)
        sections.append(f"""    <section class="month">
      <h2 class="month-h">{MONTHS[m - 1].capitalize()} de {y}</h2>
      <div class="post-list">
{rows}
      </div>
    </section>""")
    body = f"""<section class="blog-hero">
  <div class="wrap">
    <span class="eyebrow">Blog</span>
    <h1>Tecnologia, dados e IA <em>explicados para quem decide</em></h1>
    <p class="lead">Guias práticos sobre inteligência artificial, automação e dados para empresas, em linguagem de negócio. Sem jargão, com exemplos reais.</p>
  </div>
</section>
<section class="section" style="padding-top: clamp(36px, 4vw, 56px)">
  <div class="wrap">
{chr(10).join(sections)}
  </div>
</section>
{CTA}"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(page("Blog forgeBRAIN | IA, dados e tecnologia para empresas",
                                         "Guias práticos sobre inteligência artificial, automação e dados para empresas, em linguagem de negócio.",
                                         url, body, ld), encoding="utf-8", newline="\n")


def build_sitemap(posts):
    today = date.today().isoformat()
    last_post = max((p["date"] for p in posts), default=date.today()).isoformat()
    items = [f"""  <url>
    <loc>{SITE}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>1.0</priority>
    <image:image>
      <image:loc>{SITE}/og-image.png</image:loc>
      <image:title>forgeBRAIN Soluções: consultoria em IA, dados e software para empresas</image:title>
    </image:image>
  </url>
  <url>
    <loc>{SITE}/blog/</loc>
    <lastmod>{last_post}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>"""]
    for p in posts:
        items.append(f"""  <url>
    <loc>{SITE}{p['url']}</loc>
    <lastmod>{p['date'].isoformat()}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.7</priority>
  </url>""")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
           + "\n".join(items) + "\n</urlset>\n")
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8", newline="\n")


def main():
    posts = load_posts()
    for p in posts:
        build_post(p, posts)
    build_index(posts)
    build_sitemap(posts)
    print(f"{len(posts)} artigo(s) gerado(s) em {OUT.relative_to(ROOT)}/ e sitemap.xml atualizado")
    for p in posts:
        print(f"  {p['date']}  {p['url']}  {p['title']}")


if __name__ == "__main__":
    main()
