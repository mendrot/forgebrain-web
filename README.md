# forgeBRAIN Soluções — site

Landing page estática em `index.html` (HTML + CSS + JS, sem build).

## Publicação

Todo push na branch `main` gera o blog e publica apenas os arquivos públicos na
branch `site` (`.github/workflows/deploy.yml`). A Hostinger puxa a branch `site`
pela função *Avançado → Git* do hPanel, com implantação automática por webhook.

Para editar um artigo, altere o Markdown em `content/blog/` e faça push; o blog é
regenerado por `build_blog.py` (localmente: `pip install markdown` e `python build_blog.py`).

Arquivos publicados: `index.html`, `logo_fundo.png`, `og-image.png`,
`robots.txt`, `sitemap.xml` e a pasta `blog/` quando existir.

## Pastas

- `backup/` — versão anterior da landing page.
- `projetos/` — fichas dos produtos SaaS usadas como fonte de conteúdo.
- `ads/` — imagens preparadas para Google Ads.
