# -*- coding: utf-8 -*-
"""
Genera il sito: index, privati, imprese, pubblica-amministrazione, contatti, (realizzazioni), 404, sitemap.xml, robots.txt.

    python3 src/build.py            # genera i file definitivi nella cartella del sito
    python3 src/build.py --demo     # anteprima di Realizzazioni con dati FITTIZI (da dev/, se presente) in _demo/ (NON da pubblicare)

I contenuti si modificano in src/dati.py; il codice delle pagine è in src/comp.py e in questo file.
Ogni build esegue anche i controlli automatici (link, titoli, H1, SVG, TODO): se qualcosa non va, si ferma.
"""
import json
import math
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dati as D
import gallerie as G
import progetti as P
import comp as C
import servizi_pagine as SP
import lavora as LAV
import offerte as OF
from art import ART, DEFS

ROOT = C.ROOT
esc, qa = C.esc, C.qa

# ----------------------------------------------------------------------------- pagine: metadati SEO
PAGINE = {
    'home': dict(path='/', file='index.html',
                 title='Impianti Fotovoltaici Mondragone, Caserta | Rivetti Impianti',
                 desc='Impianti fotovoltaici e sistemi di accumulo a Mondragone, in provincia di Caserta e in Campania: progetto, installazione e manutenzione dal 2008.'),
    'privati': dict(path='/privati.html', file='privati.html', crumbs=[('Privati', '/privati.html')],
                    title='Fotovoltaico con Accumulo Casa a Caserta | Rivetti Impianti',
                    desc='Impianti fotovoltaici con sistemi di accumulo per la tua casa a Mondragone, Caserta e in Campania: progetto, installazione, manutenzione e monitoraggio.'),
    'imprese': dict(path='/imprese.html', file='imprese.html', crumbs=[('Imprese', '/imprese.html')],
                    title='Fotovoltaico Industriale a Caserta | Rivetti Impianti',
                    desc='Impianti fotovoltaici industriali, sistemi di accumulo e manutenzione fotovoltaico per aziende a Mondragone, Caserta e in Campania. O&M, lavaggio e CER.'),
    'pa': dict(path='/pubblica-amministrazione.html', file='pubblica-amministrazione.html', crumbs=[('Pubblica Amministrazione', '/pubblica-amministrazione.html')],
               title='Fotovoltaico e Riqualificazione per la PA | Rivetti Impianti',
               desc='Fotovoltaico PA, riqualificazione energetica, manutenzione e assistenza per la Pubblica Amministrazione.'),
    'realizzazioni': dict(path='/realizzazioni.html', file='realizzazioni.html', crumbs=[('Realizzazioni', '/realizzazioni.html')],
                          title='Realizzazioni | Rivetti Impianti',
                          desc='I lavori realizzati da Rivetti Impianti per privati, imprese e Pubblica Amministrazione: impianti fotovoltaici, termoidraulici e manutenzione.'),
    'offerte': dict(path='/offerte.html', file='offerte.html', crumbs=[('Offerte', '/offerte.html')],
                    title='Offerte Speciali | Rivetti Impianti',
                    desc='Offerte per fotovoltaico con accumulo, climatizzazione, caldaie e manutenzione: prezzi chiari, detrazione fiscale 50% e finanziamento a tasso agevolato.'),
    'contatti': dict(path='/contatti.html', file='contatti.html', crumbs=[('Contatti', '/contatti.html')],
                     title='Contatti e Preventivo a Mondragone (CE) | Rivetti Impianti',
                     desc='Contatta Rivetti Impianti a Mondragone (CE): telefono, WhatsApp e modulo per un preventivo su impianti fotovoltaici e accumulo in Campania.'),
    'preventivo': dict(path='/preventivo.html', file='preventivo.html', crumbs=[('Richiedi un preventivo', '/preventivo.html')],
                       title='Richiedi un Preventivo Gratuito | Rivetti Impianti',
                       desc='Richiedi un preventivo gratuito a Rivetti Impianti: compila il modulo con comune, CAP, tipo di tetto e consumo, un tecnico ti darà tutte le informazioni.'),
    'lavora-con-noi': dict(path='/lavora-con-noi.html', file='lavora-con-noi.html', crumbs=[('Lavora con noi', '/lavora-con-noi.html')],
                           title='Lavora con noi | Rivetti Impianti',
                           desc='Candidati a Rivetti Impianti: invia il tuo curriculum per posizioni di tecnico, installatore o professionista nel fotovoltaico e nella termoidraulica.'),
    '404': dict(path='/404.html', file='404.html', title='Pagina non trovata | Rivetti Impianti',
                desc='La pagina richiesta non esiste o è stata spostata.', noindex=True),
}
LEGALI = ['privacy.html', 'cookie.html', 'note-legali.html']          # generate da legal.py
ALTRE = {'recensione.html'}                                          # pagina a parte (noindex)


def pagina(key):
    p = dict(PAGINE[key], key=key)
    schema = []
    if key == 'home':
        schema = [C.schema_azienda(), C.schema_faq(key)]
    elif key in ('contatti', 'preventivo'):
        schema = [C.schema_azienda(), C.schema_briciole(p)]
    elif key in ('privati', 'imprese', 'pa'):
        schema = [C.schema_azienda(), C.schema_briciole(p), C.schema_faq(key)]
    elif 'crumbs' in p:
        schema = [C.schema_briciole(p)]
    p['schema'] = schema
    return p


def doc(p, body, dialoghi=True, pre='', scripts=('ri.js', 'site.js')):
    root_rel = (pre == '')
    sc = ''.join(f'<script src="{pre}{s}" defer></script>\n' for s in scripts)
    return (C.head(p, root_rel=root_rel) +
            f'<body data-page="{p["key"]}">\n{DEFS}\n{C.SPRITE}\n' + C.nav(p, pre) +
            f'<main id="main">\n{body}\n</main>\n' + (C.incentivi_dialogs() if dialoghi else '') +
            C.footer(p, pre) + sc + '</body>\n</html>\n')


def home():
    p = pagina('home')
    H = D.HERO_HOME
    if not os.path.exists(os.path.join(ROOT, H['video'])):
        print('NOTA: manca %s — la Hero mostra solo il poster finché il video non viene caricato.' % H['video'])
    
    video_src = H['video_drone'] if os.path.exists(os.path.join(ROOT, H.get('video_drone', ''))) and H.get('video_drone') else H['video']
    hero = f'''<!-- HERO CON VIDEO IN BACKGROUND -->
<section class="hero-section hero-bg" id="home">
  <div class="hero-media">
    <video id="hero-video" autoplay loop muted playsinline preload="metadata" poster="{H['poster']}" aria-hidden="true" tabindex="-1">
      <source src="{video_src}" type="video/mp4">
    </video>
  </div>
  <div class="hero-overlay" aria-hidden="true"></div>
  <button id="audio-toggle-btn" class="audio-btn" type="button" aria-label="{H['audio_on']}" aria-pressed="false" data-on="{H['audio_on']}" data-off="{H['audio_off']}">
    <svg class="icon-mute" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M16.5 12c0-1.77-1.02-3.29-2.5-4.03v2.21l2.45 2.45c.03-.2.05-.41.05-.63zm2.5 0c0 .94-.2 1.82-.54 2.64l1.51 1.51C20.63 14.91 21 13.5 21 12c0-4.28-2.99-7.86-7-8.77v2.06c2.89.86 5 3.54 5 6.71zM4.27 3L3 4.27 7.73 9H3v6h4l5 5v-6.73l4.25 4.25c-.67.52-1.42.93-2.25 1.18v2.06c1.38-.31 2.63-.95 3.69-1.81L19.73 21 21 19.73l-9-9L4.27 3zM12 4L9.91 6.09 12 8.18V4z"/></svg>
    <svg class="icon-unmute" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false" style="display:none;"><path fill="currentColor" d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02zM14 3.23v2.06c2.89.86 5 3.54 5 6.71s-2.11 5.85-5 6.71v2.06c4.01-.91 7-4.49 7-8.77s-2.99-7.86-7-8.77z"/></svg>
  </button>
  <div class="hero-container">
    <div class="hero-content">
      <span class="hero-tag">{H['tag']}</span>
      <h1 class="hero-title">{H['titolo']}</h1>
      <p class="hero-subtitle">{H['sottotitolo']}</p>
      <div class="hero-actions cta"><a class="btn btn-light" href="preventivo.html" data-service="Sopralluogo">{H['cta1']} &rarr;</a>
        <a class="btn btn-wa" href="{C.qa(C.wa_for('home'))}" target="_blank" rel="noopener">{C.WA}{H['cta2']} &rarr;</a></div>
    </div>
  </div>
</section>'''

    body = '\n\n'.join(x for x in [
        hero, C.stats_section(), C.impatto_section(), C.simulatore_widget(), C.finanziamenti_section(), C.real_home_section(),
        C.perche_sceglierci_section(), C.come_section(), C.incentivi_section(), C.about_section(), C.qualifiche_section(), C.marchi_section(),
        C.reviews_section(), C.faq_section('home', 'Domande frequenti', 'FAQ'),
        C.contact_section(p, 'Parliamo del tuo impianto', 'Descrivici ciò di cui hai bisogno. Puoi chiamarci, scriverci su WhatsApp oppure utilizzare il modulo: raccoglieremo le informazioni necessarie e, quando serve, organizzeremo un sopralluogo.')] if x)
    return p, doc(p, body, scripts=('ri.js', 'recensioni.js', 'site.js'))


# ----------------------------------------------------------------------------- PRIVATI / IMPRESE / PA
def _j(parti):
    """Unisce i blocchi della pagina saltando quelli vuoti (es. la Galleria lavori quando non è pubblicata)."""
    return '\n'.join(x for x in parti if x)


def privati():
    p = pagina('privati')
    H = D.PRIVATI_HERO
    body = _j([
        C.phero(p, H['h1'], H['lead'], C.hero_visual('fv', 'privati')),
        C.quicknav_privati(),
        C.privati_fv_sections(),
        C.simulatore_widget(),
        C.finanziamenti_section(),
        C.impatto_section(),
        C.sistema_section(),
        C.servizi_privati_section(),
        C.privati_man_sections(),
        C.impianto_esistente_section(p, cta=False),
        C.privati_man_finale(p),
        C.galleria_section('privati'),
        C.incentivo_singolo('m-priv', 'Bonus e detrazioni per la tua casa'),
        C.come_section(D.COME_LAVORIAMO_PRIVATI),
        C.reviews_section(),
        C.faq_section('privati', 'Domande frequenti sulle soluzioni per la casa', 'FAQ'),
        C.contact_section(p, 'Richiedi un sopralluogo', tipo='Privato')])
    return p, doc(p, body, scripts=('ri.js', 'recensioni.js', 'site.js'))


def imprese():
    p = pagina('imprese')
    H = D.IMPRESE_HERO
    body = _j([
        C.phero(p, H['h1'], H['lead'], C.hero_visual('utility', 'imprese'), tags=H['tags']),
        C.quicknav(D.SERVIZI_IMPRESE, D.IMPIANTO_ESISTENTE_IMPRESE),
        C.imprese_fv_sections(),
        C.sistema_section(D.SISTEMA_IMPRESE),
        C.imprese_principali_section(),
        C.om_section(),
        C.imprese_specialistici_section(),
        C.impianto_esistente_section(p, D.IMPIANTO_ESISTENTE_IMPRESE),
        C.imprese_revamping_section(),
        C.imprese_finale(p),
        C.galleria_section('imprese'),
        C.incentivo_singolo('m-imp', 'Bandi e agevolazioni per la tua impresa'),
        C.come_section(D.COME_LAVORIAMO_IMPRESE),
        C.reviews_section(),
        C.faq_section('imprese', 'Domande frequenti per le imprese', 'FAQ'),
        C.contact_section(p, 'Richiedi una valutazione tecnica', tipo='Impresa')])
    return p, doc(p, body, scripts=('ri.js', 'recensioni.js', 'site.js'))


def pa():
    p = pagina('pa')
    H = D.PA_HERO
    body = _j([
        C.phero(p, H['h1'], H['lead'], C.hero_visual('pa_hero', 'pa')),
        C.quicknav(D.SERVIZI_PA_PAGINA, D.IMPIANTO_ESISTENTE_PA),
        C.pa_intro_section(),
        C.sistema_section(D.SISTEMA_PA),
        C.pa_aree_section(),
        C.impianto_esistente_section(p, D.IMPIANTO_ESISTENTE_PA),
        C.galleria_section('pa'),
        C.pa_incentivi_section(),
        C.come_section(D.COME_LAVORIAMO_PA),
        C.pa_riepilogo_section(),
        C.pa_finale(p),
        C.faq_section('pa', 'Domande frequenti per la Pubblica Amministrazione', 'FAQ'),
        C.contact_section(p, 'Richiedi un confronto tecnico', tipo='Pubblica Amministrazione')])
    return p, doc(p, body)


def offerte():
    p = pagina('offerte')
    body = '\n'.join([
        C.phero(p, 'Offerte Speciali', 'Soluzioni complete per la tua casa a condizioni chiare: energia dal sole, comfort tutto l&rsquo;anno e impianti sempre efficienti. Con detrazione fiscale e finanziamento agevolato.',
                visual=OF.vetrina(), tags=['Prezzi chiari', 'Detrazione fiscale 50%', 'Finanziamento agevolato']),
        OF.sezioni(p), C.contact_section(p)])
    return p, doc(p, body)


def contatti():
    p = pagina('contatti')
    body = '\n'.join([
        C.phero(p, 'Parla con Rivetti Impianti', 'Per privati, imprese e Pubbliche Amministrazioni: scegli come contattarci e un tecnico ti risponderà.'),
        C.contact_section(p)])
    return p, doc(p, body)


def preventivo():
    p = pagina('preventivo')
    body = '\n'.join([
        C.phero(p, 'Richiedi un preventivo gratuito', 'Compila il modulo: un tecnico di Rivetti Impianti ti darà tutte le informazioni che servono.', cta=False,
                foto='assets/sfondi/preventivo-tecnico-hero.jpg'),
        C.preventivo_section(p)])
    return p, doc(p, body, dialoghi=False)


def lavora_con_noi():
    p = pagina('lavora-con-noi')
    return p, doc(p, LAV.corpo(p), dialoghi=False, scripts=('ri.js', 'lavora.js', 'site.js'))


def pagine_servizio():
    """Una funzione-pagina per ogni voce del menu «Servizi» (dati in src/servizi_pagine.py)."""
    def crea(s):
        def f():
            p = dict(path='/' + s['file'], file=s['file'], key='sv-' + SP.slug(s), title=s['title'], desc=s['desc'],
                     crumbs=[(SP.MACRO[s['macro']]['nome'], '/' + SP.MACRO[s['macro']]['pagina']), (s['menu'], '/' + s['file'])])
            p['schema'] = [C.schema_briciole(p)]
            return p, doc(p, SP.corpo(s, p), scripts=('ri.js', 'site.js'))
        return f
    return [crea(s) for s in SP.PAGINE_SERVIZI]


def pagina_404():
    p = pagina('404')
    body = f'''<section class="phero"><div class="phero-in"><div class="phero-text">
  <h1>Pagina non trovata</h1>
  <p class="lead">La pagina che cerchi non esiste o è stata spostata. Puoi ripartire da qui:</p>
  <div class="cta"><a class="btn btn-light" href="/index.html">Torna alla Home</a><a class="btn btn-outline-light" href="/preventivo.html">Contatti</a></div>
</div></div></section>
<section class="sec intro">
  {C.sec_head('Dove vuoi andare?', 'I nostri percorsi')}
  <div class="paths">
    <a class="path p1" href="/privati.html"><div><b>Privati · Residenziale</b><span>Per la tua casa e il tuo condominio</span></div><i aria-hidden="true">&rarr;</i></a>
    <a class="path p2" href="/imprese.html"><div><b>Imprese · Industriale</b><span>Per capannoni, industrie e grandi impianti</span></div><i aria-hidden="true">&rarr;</i></a>
    <a class="path p3" href="/pubblica-amministrazione.html"><div><b>PA · Pubblica Amministrazione</b><span>Per enti e strutture comunali</span></div><i aria-hidden="true">&rarr;</i></a>
  </div>
</section>'''
    return p, doc(p, body, dialoghi=False, pre='/', scripts=('ri.js', 'site.js'))


# ----------------------------------------------------------------------------- sitemap, robots
def sitemap(percorsi, out):
    base = D.SITO['url'].rstrip('/')
    urls = [base + x for x in percorsi] + [f'{base}/{f}' for f in LEGALI if os.path.exists(os.path.join(out, f))]
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    x += ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n'
    return x


def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {D.SITO['url'].rstrip('/')}/sitemap.xml\n"


# ----------------------------------------------------------------------------- controlli automatici
def controlla(out, files):
    errori = []
    titoli, descr = {}, {}
    ids_per_file = {}
    for f in files + LEGALI + sorted(ALTRE):
        path = os.path.join(out, f)
        if os.path.exists(path):
            ids_per_file[f] = set(re.findall(r'\sid="([^"]+)"', open(path, encoding='utf-8').read()))
    for f in files:
        h = open(os.path.join(out, f), encoding='utf-8').read()
        if re.findall(r'\{\{|\}\}', re.sub(r'<script type="application/ld\+json">.*?</script>', '', h, flags=re.S)):
            errori.append(f'{f}: segnaposto non sostituito')
        if re.search(r'\bTODO\b|DA COMPLETARE|DA CONFERMARE|lorem ipsum', h):
            errori.append(f'{f}: testo provvisorio visibile (TODO/lorem)')
        if len(re.findall(r'<h1[\s>]', h)) != 1:
            errori.append(f'{f}: deve avere esattamente un H1')
        t = re.search(r'<title>(.*?)</title>', h, re.S).group(1)
        d = re.search(r'<meta name="description" content="(.*?)">', h).group(1)
        if t in titoli:
            errori.append(f'{f}: title duplicato con {titoli[t]}')
        if d in descr:
            errori.append(f'{f}: description duplicata con {descr[d]}')
        titoli[t], descr[d] = f, f
        if len(d) > 170:
            errori.append(f'{f}: description troppo lunga ({len(d)})')
        for tag in re.findall(r'<svg\b[^>]*>', h):
            if 'aria-hidden="true"' not in tag and 'role="img"' not in tag:
                errori.append(f'{f}: SVG senza aria-hidden né role="img": {tag[:80]}')
        ids = re.findall(r'\sid="([^"]+)"', h)
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            errori.append(f'{f}: id duplicati {sorted(dup)}')
        # niente salti di livello tra i titoli
        lvl = [int(x) for x in re.findall(r'<h([1-6])[\s>]', h)]
        for a, b in zip(lvl, lvl[1:]):
            if b > a + 1:
                errori.append(f'{f}: salto di livello H{a} → H{b}')
                break
        # link interni
        if f == '404.html':
            continue
        for href in re.findall(r'<a [^>]*href="([^"]+)"', h):
            if re.match(r'(https?:|mailto:|tel:|javascript:)', href):
                continue
            pth, _, frag = href.partition('#')
            target = pth or f
            if pth and not os.path.exists(os.path.join(out, pth)):
                errori.append(f'{f}: link a file inesistente {href}')
                continue
            if frag and frag not in ids_per_file.get(target, set()):
                errori.append(f'{f}: ancora inesistente {href}')
    return errori


# ----------------------------------------------------------------------------- realizzazioni (elenco e dettaglio)
def realizzazioni():
    p = pagina('realizzazioni')
    body = '\n'.join([
        C.phero(p, 'Le nostre realizzazioni', 'Progetti realizzati per privati, imprese e Pubblica Amministrazione: impianti fotovoltaici, termoidraulici e attività di manutenzione.', cta=False),
        C.realizzazioni_section(),
        C.contact_section(p, 'Hai un progetto simile? Parliamone')])
    return p, doc(p, body)


def progetto(r):
    p = C.progetto_page(r)
    p['schema'] = [C.schema_briciole(p)]
    return p, doc(p, C.progetto_body(p, r))


# ----------------------------------------------------------------------------- main
def scrivi(out, funzioni):
    """Scrive le pagine e restituisce l'elenco (metadati, file)."""
    risultati = []
    for fn in funzioni:
        p, html = fn()
        open(os.path.join(out, p['file']), 'w', encoding='utf-8').write(html)
        risultati.append(p)
    return risultati


def carica_demo(out):
    """Dati di PROVA (cartella dev/, fuori dal sito): servono solo per l'anteprima in _demo/."""
    import importlib.util
    f = os.path.join(ROOT, 'dev', 'fixture_progetti.py')
    if not os.path.exists(f):
        sys.exit('Anteprima non disponibile: manca dev/fixture_progetti.py')
    spec = importlib.util.spec_from_file_location('fixture_progetti', f)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    P.FOTO_DIR = os.path.join(out, 'assets', 'realizzazioni')
    C_FOTO = P.FOTO_DIR
    os.makedirs(C_FOTO, exist_ok=True)
    m.crea_foto(C_FOTO)
    P.PROGETTI[:] = m.PROGETTI
    P.HOME_ATTIVA = True
    # gallerie e copertine di PROVA (solo in _demo/): privati sopra soglia, imprese esattamente alla soglia, PA sotto soglia
    gm = importlib.util.module_from_spec(importlib.util.spec_from_file_location('fixture_gallerie', os.path.join(ROOT, 'dev', 'fixture_gallerie.py')))
    gm.__spec__.loader.exec_module(gm)
    G.DIR = os.path.join(out, 'assets', 'gallerie')
    C.SERVIZI_DIR = os.path.join(out, 'assets', 'servizi')
    gm.crea(G.DIR, C.SERVIZI_DIR)
    for k in G.FOTO:
        G.FOTO[k][:] = gm.FOTO[k]


def controlla_indicizzazione(out, pagine):
    """Coerenza SEO: noindex solo dove previsto, canonical corretto su ogni pagina indicizzabile, sitemap = pagine indicizzabili."""
    NOINDEX_OK = {'404.html', 'recensione.html'}
    base = D.SITO['url'].rstrip('/')
    err, attese = [], set()
    elenco = [(p['file'], p['path'], bool(p.get('noindex'))) for p in pagine]
    elenco += [(f, '/' + f, False) for f in LEGALI] + [(f, '/' + f, True) for f in sorted(ALTRE)]
    for f, path, noidx in elenco:
        fp = os.path.join(out, f)
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        has_noindex = bool(re.search(r'<meta name="robots" content="[^"]*noindex', h))
        can = re.findall(r'<link rel="canonical" href="([^"]+)"', h)
        if has_noindex and f not in NOINDEX_OK:
            err.append(f'{f}: noindex non previsto')
        if not has_noindex:
            if can != [base + path]:
                err.append(f'{f}: canonical {can} invece di {base + path}')
            attese.add(base + path)
        elif can:
            err.append(f'{f}: pagina noindex con canonical')
    sm = set(re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(out, 'sitemap.xml'), encoding='utf-8').read()))
    for u in sorted(attese - sm):
        err.append(f'sitemap: manca {u}')
    for u in sorted(sm - attese):
        err.append(f'sitemap: URL non previsto {u}')
    return err


def main():
    demo = '--demo' in sys.argv
    out = ROOT
    if demo:
        out = os.path.join(ROOT, '_demo')
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for f in ['site.css', 'pagine.css', 'ri.js', 'site.js', 'recensioni.js', 'recensione.html'] + LEGALI:
            if os.path.exists(os.path.join(ROOT, f)):
                shutil.copy(os.path.join(ROOT, f), out)
        shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(out, 'assets'))
        carica_demo(out)
        # legal.py non viene rieseguito: si usano le copie già generate
    try:
        attivi = P.attivi()
        for area in G.MACROAREE:
            G.pubblicate(area)                      # ferma la build se una foto pubblicata è incompleta o non è una foto reale
    except (P.ErroreProgetto, G.ErroreGalleria) as e:
        sys.exit(f'\nBUILD FERMATA: {e}')
    err_sv = SP.errori()
    if err_sv:
        sys.exit('\nBUILD FERMATA (pagine servizio):\n  ' + '\n  '.join(err_sv))
    funzioni = [home, privati, imprese, pa] + pagine_servizio()
    if attivi:
        funzioni.append(realizzazioni)
        funzioni += [(lambda r=r: progetto(r)) for r in attivi]
    funzioni += [lavora_con_noi] + ([offerte] if D.OFFERTE_ATTIVE else []) + [contatti, preventivo, pagina_404]
    # niente file orfani: pagine di dettaglio o elenco di build precedenti che ora non devono esistere
    voluti = {'realizzazioni.html'} if attivi else set()
    voluti |= {P.pagina_progetto(r) for r in attivi}
    for f in os.listdir(out):
        if (f == 'realizzazioni.html' or re.fullmatch(r'progetto-[a-z0-9-]+\.html', f)) and f not in voluti:
            os.remove(os.path.join(out, f))
    if not D.OFFERTE_ATTIVE and os.path.exists(os.path.join(out, 'offerte.html')):      # pagina oscurata: il file va da parte, non si cancella
        dest = os.path.join(ROOT, 'backup-offerte-nascosta')
        os.makedirs(dest, exist_ok=True)
        shutil.move(os.path.join(out, 'offerte.html'), os.path.join(dest, 'offerte.html'))
    pagine = scrivi(out, funzioni)
    if not demo:                                                    # vercel.json: /offerte.html rimanda alla Home finché la pagina è oscurata
        rd = [{'source': '/index.html', 'destination': '/', 'permanent': True}]
        if not D.OFFERTE_ATTIVE:
            rd.append({'source': '/offerte.html', 'destination': '/', 'permanent': False})
        open(os.path.join(ROOT, 'vercel.json'), 'w', encoding='utf-8').write(json.dumps({'redirects': rd}, indent=2) + '\n')
    files = [p['file'] for p in pagine]
    percorsi = [p['path'] for p in pagine if not p.get('noindex')]
    open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8').write(sitemap(percorsi, out))
    open(os.path.join(out, 'robots.txt'), 'w', encoding='utf-8').write(robots())
    err = controlla(out, files) + controlla_indicizzazione(out, pagine)
    for f in files:
        print(f'{f:32s}{os.path.getsize(os.path.join(out, f)) // 1024:4d} KB')
    for a in P.avvisi() + G.avvisi():
        print('NOTA:', a)
    if err:
        print('\nCONTROLLI FALLITI:')
        for e in err:
            print(' -', e)
        sys.exit(1)
    print('\nControlli automatici superati (link, ancore, titoli, H1, SVG, id, TODO).')
    if demo:
        print('Anteprima con dati FITTIZI creata in _demo/ — NON pubblicare questa cartella.')


if __name__ == '__main__':
    main()
