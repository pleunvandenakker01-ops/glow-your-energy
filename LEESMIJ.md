# GlowYourEnergy

- `bron/index.html`: alle teksten en pagina's. `bron/style.css`: vormgeving. `bron/gegevens.json`: telefoon, mail, Instagram, Search Console-tag, formulier.
- Na een wijziging: `python3 build.py`. Dat maakt `site/` opnieuw en stopt bij fouten (dode links, te lange titels, ontbrekende h1).
- `site/` is wat online staat. Nooit met de hand aanpassen.
- `vercel.json` zorgt dat Vercel alleen `site/` toont.
- Nieuwe versie: eerst in GitHub op een aparte branch (Vercel maakt een testlink), daarna samenvoegen met `main` = live.
