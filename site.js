/* Funzioni comuni delle pagine del sito: menu, finestre, filtri, moduli.
   Non imposta cookie e non usa localStorage/sessionStorage. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const page = document.body.dataset.page;
  const ctx = window.RI ? RI.context() : {};

  const y = $('#y'); if (y) y.textContent = new Date().getFullYear();

  /* UTM: se l'indirizzo d'ingresso li contiene, vengono riportati sui link interni, così non si perdono
     passando da una pagina all'altra (nessuna memorizzazione). */
  const utmQ = Object.keys(ctx).filter(k => k.startsWith('utm_')).map(k => k + '=' + encodeURIComponent(ctx[k])).join('&');
  if (utmQ) $$('a[href]').forEach(a => {
    const h = a.getAttribute('href');
    if (!/^\/?[\w\-]+\.html(#.*)?$/.test(h)) return;
    const [p, hash] = h.split('#');
    a.setAttribute('href', p + '?' + utmQ + (hash ? '#' + hash : ''));
  });

  /* ============ MENU ============ */
  const head = $('#siteHead'), burger = $('#burger'), menu = $('#menu');
  const onScroll = () => head.classList.toggle('scrolled', scrollY > 30);
  onScroll(); addEventListener('scroll', onScroll, { passive: true });
  const setMenu = open => {
    menu.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Chiudi il menu' : 'Apri il menu');
  };
  burger.addEventListener('click', () => setMenu(!menu.classList.contains('open')));
  /* tendine: su desktop si aprono al passaggio del mouse o con la tastiera; su tablet/telefono con un tocco */
  const dds = $$('.dropdown'), narrow = matchMedia('(max-width:1320px)');
  dds.forEach(d => $('.dd-trigger', d).addEventListener('click', e => {
    if (!narrow.matches) return;
    e.preventDefault(); e.stopPropagation();
    const open = d.classList.toggle('open'); e.currentTarget.setAttribute('aria-expanded', open);
  }));
  menu.addEventListener('click', e => { if (e.target.closest('a')) { setMenu(false); dds.forEach(d => d.classList.remove('open')); } });
  addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.classList.contains('open')) { setMenu(false); burger.focus(); }
  });

  /* Hero: pulsante audio del video showreel */
  (function () {
    const v = document.getElementById('hero-video') || document.querySelector('.hero video, .hero-video-wrapper video'), b = document.getElementById('audio-toggle-btn');
    if (!v || !b) return;
    const set = on => {
      v.muted = !on; b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.setAttribute('aria-label', on ? b.dataset.off : b.dataset.on);
      b.querySelector('.icon-mute').style.display = on ? 'none' : '';
      b.querySelector('.icon-unmute').style.display = on ? '' : 'none';
    };
    b.addEventListener('click', () => { const on = v.muted; set(on); if (on && v.paused) v.play().catch(() => {}); });
    if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { v.removeAttribute('autoplay'); v.pause(); }
  })();

  /* evidenzia la voce di menu della sezione visibile (solo Home) */
  if (page === 'home' && 'IntersectionObserver' in window) {
    const MAP = { home: 'home', numeri: 'home', servizi: 'servizi',
      incentivi: 'incentivi', informazioni: 'informazioni', lavora: 'lavora', recensioni: 'recensioni', faq: 'recensioni', contatti: 'contatti' };
    const links = $$('#menu a[data-spy]');
    const spy = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) links.forEach(a => a.classList.toggle('active', a.dataset.spy === MAP[e.target.id]));
    }), { rootMargin: '-40% 0px -55% 0px' });
    Object.keys(MAP).forEach(id => { const s = document.getElementById(id); if (s) spy.observe(s); });
  }

  /* ============ FINESTRE (incentivi) ============ */
  const openDialog = id => {
    const d = document.getElementById(id);
    if (d && d.showModal) { d.showModal(); document.body.classList.add('modal-open'); return true; }
    return false;
  };
  $$('[data-modal]').forEach(b => b.addEventListener('click', e => { if (openDialog(b.dataset.modal)) e.preventDefault(); }));
  $$('[data-open]').forEach(b => b.addEventListener('click', () => openDialog(b.dataset.open)));
  $$('dialog.modal').forEach(d => {
    d.addEventListener('click', e => { if (e.target === d || e.target.closest('[data-close]')) d.close(); });   // sfondo, X o pulsante
    d.addEventListener('close', () => document.body.classList.remove('modal-open'));                            // anche con ESC
  });

  /* ============ FILTRI REALIZZAZIONI ============
     Senza JavaScript tutte le schede restano visibili. Due gruppi (cliente, tipologia): le scelte si combinano. */
  const filters = $('.r-filters');
  if (filters) {
    filters.hidden = false;
    const cards = $$('.r-card'), vuoto = $('#rVuoto'), conta = $('#rCount');
    const sel = { cliente: '*', tipo: '*' };
    const applica = () => {
      let n = 0;
      cards.forEach(c => {
        const ok = (sel.cliente === '*' || c.dataset.cliente === sel.cliente) &&
                   (sel.tipo === '*' || (c.dataset.tipo || '').split(' ').includes(sel.tipo));
        c.hidden = !ok; if (ok) n++;
      });
      if (vuoto) vuoto.hidden = n > 0;
      if (conta) { conta.hidden = false; conta.textContent = n === 1 ? '1 progetto' : n + ' progetti'; }
    };
    filters.addEventListener('click', e => {
      const b = e.target.closest('[data-filter]'); if (!b) return;
      const g = b.closest('[data-group]');
      sel[g.dataset.group] = b.dataset.filter;
      $$('.chip', g).forEach(c => { const on = c === b; c.classList.toggle('on', on); c.setAttribute('aria-pressed', on); });
      applica();
    });
  }

  /* ============ GALLERIA DEL PROGETTO (visualizzatore accessibile da tastiera) ============
     Pulsanti reali, finestra modale nativa (focus intrappolato, ESC chiude), frecce ← → e pulsanti per scorrere. */
  const lb = $('#lightbox');
  if (lb && lb.showModal) {
    const btns = $$('.gal-btn'), img = $('#galImg'), cap = $('#galCap'), num = $('#galNum');
    let i = 0, ultimo = null;
    const mostra = n => {
      i = (n + btns.length) % btns.length;
      const b = btns[i];
      img.src = b.dataset.full; img.alt = b.dataset.alt;
      cap.textContent = b.dataset.cap || (b.dataset.nocap ? '' : b.dataset.alt);   // Galleria lavori: nessun testo se non compilato
      num.textContent = (i + 1) + ' di ' + btns.length;
    };
    btns.forEach(b => b.addEventListener('click', () => { ultimo = b; mostra(+b.dataset.gal); lb.showModal(); document.body.classList.add('modal-open'); }));
    $('#galPrev').addEventListener('click', () => mostra(i - 1));
    $('#galNext').addEventListener('click', () => mostra(i + 1));
    lb.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft') { e.preventDefault(); mostra(i - 1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); mostra(i + 1); }
      if (e.key === 'Tab') {                                   /* il focus resta dentro la finestra: dall'ultimo pulsante si torna al primo */
        const f = $$('button', lb).filter(x => !x.hidden && x.offsetParent !== null), primo = f[0], ultimo2 = f[f.length - 1];
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === primo) { e.preventDefault(); ultimo2.focus(); }
        else if (!e.shiftKey && document.activeElement === ultimo2) { e.preventDefault(); primo.focus(); }
      }
    });
    /* scorrimento con il dito: trascina a sinistra/destra per cambiare foto */
    let x0 = null, y0 = null;
    lb.addEventListener('touchstart', e => { if (e.touches.length === 1) { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; } }, { passive: true });
    lb.addEventListener('touchend', e => {
      if (x0 === null || btns.length < 2) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      x0 = y0 = null;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) mostra(i + (dx < 0 ? 1 : -1));
    }, { passive: true });
    lb.addEventListener('close', () => { if (ultimo) ultimo.focus(); });          // il focus torna alla miniatura
    if (btns.length < 2) $$('#galPrev, #galNext', lb).forEach(x => { x.hidden = true; });
  }

  /* ============ RECENSIONI PUBBLICATE (Home) ============
     Le recensioni arrivano via email; quelle approvate si incollano in recensioni.js. */
  /* Senza recensioni reali la sezione, la voce di menu e il link nel footer restano nascosti (attributo [data-rev]). */
  const grid = $('#revGrid');
  if (grid && window.RI) {
    const list = (window.RECENSIONI_APPROVATE || []).filter(r => r && r.testo && r.nome);
    if (list.length) { $$('[data-rev]').forEach(n => { n.hidden = false; });
      const G = '<svg class="rev-g" viewBox="0 0 48 48" width="22" height="22" aria-label="Recensione Google" role="img"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.600 13.200l7.900 6.100C12.400 13.600 17.700 9.500 24 9.500z"/><path fill="#4285F4" d="M46.500 24.500c0-1.600-.1-3.100-.4-4.500H24v9h12.700c-.6 3-2.300 5.500-4.800 7.200l7.600 5.900c4.400-4.100 7-10.100 7-17.600z"/><path fill="#FBBC05" d="M10.500 28.700A14.500 14.500 0 0 1 9.500 24c0-1.600.3-3.200.8-4.700l-7.900-6.100A24 24 0 0 0 0 24c0 3.900.9 7.500 2.600 10.800l7.900-6.100z"/><path fill="#34A853" d="M24 48c6.500 0 11.900-2.100 15.900-5.800l-7.600-5.900c-2.100 1.400-4.900 2.300-8.300 2.300-6.300 0-11.600-4.100-13.500-9.800l-7.900 6.100C6.500 42.600 14.600 48 24 48z"/></svg>';
      const col = ['#0284c7', '#10b981', '#0f172a', '#1f6fd1'];
      grid.innerHTML = list.map((r, k) => { const long = String(r.testo).length > 220;
        const ini = RI.esc(String(r.nome).trim().charAt(0).toUpperCase());
        return `<figure class="rev"><div class="rev-top"><span class="rev-av" style="background:${col[k % col.length]}" aria-hidden="true">${ini}</span>
        <div class="rev-who"><b>${RI.esc(r.nome)}</b><span>${RI.esc(r.tipo || 'Cliente')}${r.data ? ' · ' + RI.esc(r.data) : ''}</span></div>${r.fonte === 'google' ? G : ''}</div>
        ${RI.stars(r.stelle || 5)}
        <blockquote class="${long ? 'rev-clamp' : ''}">“${RI.esc(r.testo)}”</blockquote>
        ${long ? '<button class="rev-more" type="button" aria-expanded="false">Leggi di più</button>' : ''}
        ${r.link ? `<a class="rev-link" href="${RI.esc(r.link)}" target="_blank" rel="noopener">Vedi su Google</a>` : ''}</figure>`; }).join('');
      grid.addEventListener('click', e => { const b = e.target.closest('.rev-more'); if (!b) return;
        const q = b.previousElementSibling, open = q.classList.toggle('rev-clamp') === false;
        b.textContent = open ? 'Mostra meno' : 'Leggi di più'; b.setAttribute('aria-expanded', open); });
      const pv = $('.rev-prev'), nx = $('.rev-next');
      const step = () => { const c = grid.querySelector('.rev'); return c ? c.getBoundingClientRect().width + 22 : 300; };
      const upd = () => { pv.disabled = grid.scrollLeft < 4; nx.disabled = grid.scrollLeft + grid.clientWidth >= grid.scrollWidth - 4;
        const nav = grid.scrollWidth <= grid.clientWidth + 4; pv.hidden = nx.hidden = nav; };
      pv.addEventListener('click', () => grid.scrollBy({ left: -step(), behavior: 'smooth' }));
      nx.addEventListener('click', () => grid.scrollBy({ left: step(), behavior: 'smooth' }));
      grid.addEventListener('scroll', upd, { passive: true }); addEventListener('resize', upd); setTimeout(upd, 50); }
  }

  /* ============ LAVORA CON NOI ============ */
  const job = $('#jobMail');
  if (job) job.href = 'mailto:' + RI.MAIL_TO + '?subject=' + encodeURIComponent('Candidatura – Lavora con noi') +
    '&body=' + encodeURIComponent('Buongiorno,\nmi chiamo … e mi propongo come (tecnico / installatore / professionista).\nAllego il mio curriculum.\n\nRecapiti: \nZona di residenza: \n\nGrazie.');

  /* ============ PULSANTI «RICHIEDI UN PREVENTIVO»: aprono preventivo.html portando con sé il servizio scelto ============ */
  $$('a[data-service][href^="preventivo.html"]').forEach(a => {
    const u = new URL(a.getAttribute('href'), location.href);
    u.searchParams.set('servizio', a.dataset.service);
    if (a.dataset.msg) u.searchParams.set('note', a.dataset.msg);
    a.setAttribute('href', 'preventivo.html' + u.search);
  });

  /* ============ PULSANTI "RICHIEDI UN SOPRALLUOGO": preselezionano il servizio ============ */
  $$('[data-service]').forEach(a => a.addEventListener('click', () => {
    const sel = $('#servizio'), v = a.dataset.service;
    if (sel && [...sel.options].some(o => o.value === v)) sel.value = v;
    const m = $('#msg');
    if (a.dataset.msg && m && !m.value.trim()) m.value = a.dataset.msg;
  }));

  /* ============ MODULO DI RICHIESTA ============
     Invio in POST tramite RI.send (vedi ri.js). Se la consegna non è confermata si apre la posta con il
     messaggio già compilato: nessuna richiesta si perde. Pagina di invio, provenienza e UTM sono raccolti
     in automatico nei campi nascosti: il cliente non deve compilare nulla in più. */
  const form = $('#quoteForm');
  if (form && window.RI) {
    const msg = $('#formMsg'), sendBtn = $('#sendBtn');
    const setMsg = (t, cls) => { msg.textContent = t; msg.className = 'form-msg full ' + (cls || ''); };
    const fill = () => Object.keys(ctx).forEach(k => { if (form.elements[k]) form.elements[k].value = ctx[k]; });
    fill();
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (form._honey.value) return;                                   // antispam: campo invisibile compilato solo dai robot
      if (!form.checkValidity()) { form.reportValidity(); setMsg('Compila correttamente i campi obbligatori.', 'err'); return; }
      const f = new FormData(form), v = k => String(f.get(k) || '').trim();
      const d = { nome: v('nome'), tel: v('telefono'), email: v('email'), tipo: v('tipo'), servizio: v('servizio'), comune: v('comune'), msg: v('messaggio') };
      const tecnici = {};
      if (v('pagina')) tecnici['Pagina di invio'] = v('pagina');
      if (v('referrer')) tecnici['Provenienza (referrer)'] = v('referrer');
      ['source', 'medium', 'campaign', 'content', 'term'].forEach(k => { if (v('utm_' + k)) tecnici['UTM ' + k] = v('utm_' + k); });
      sendBtn.disabled = true; setMsg('Invio in corso…');
      try {
        await RI.send(Object.assign({
          'Nome': d.nome, 'Telefono': d.tel, 'Tipo cliente': d.tipo, 'Comune o CAP': d.comune,
          'Servizio di interesse': d.servizio || 'Non indicato', 'Email': d.email || 'Non indicata', 'Messaggio': d.msg || '—'
        }, tecnici, {
          'Presa visione Informativa Privacy': 'Sì — ' + RI.now(),
          _subject: 'Richiesta dal sito — ' + d.tipo + (d.servizio ? ' — ' + d.servizio : ''), _template: 'table', _captcha: 'false'
        }));
        form.reset(); fill(); setMsg('Grazie! Richiesta inviata: ti ricontatteremo al più presto.', 'ok');
      } catch (err) {
        setMsg('Invio automatico non riuscito: si apre la tua posta per completare la richiesta.', 'err');
        RI.mailto('Richiesta dal sito — ' + d.tipo + (d.servizio ? ' — ' + d.servizio : ''),
          `Nome: ${d.nome}\nTelefono: ${d.tel}\nEmail: ${d.email}\nTipo cliente: ${d.tipo}\nComune o CAP: ${d.comune}\nServizio: ${d.servizio}\n\n${d.msg}\n\n(Pagina: ${v('pagina')})`);
      } finally { sendBtn.disabled = false; }
    });
  }

  /* ============ PAGINA PREVENTIVO ============
     Campi precompilati dall'indirizzo (simulatore): comune, tetto, consumo, unita. Il testo di conferma compare
     solo quando la richiesta è stata consegnata; se la consegna non riesce si apre la posta con il messaggio pronto. */
  const pf = $('#prevForm');
  if (pf && window.RI) {
    const pmsg = $('#prevMsg'), pbtn = $('#prevBtn'), pok = $('#prevOk');
    const setMsg = (t, cls) => { pmsg.textContent = t; pmsg.className = 'form-msg full ' + (cls || ''); };
    const q = new URLSearchParams(location.search);
    const pre = (name, val) => { if (val && pf.elements[name]) { const el = pf.elements[name];
      if (el.tagName === 'SELECT') { if ([...el.options].some(o => o.value === val || o.text === val)) el.value = [...el.options].find(o => o.value === val || o.text === val).value; }
      else el.value = val; } };
    pre('comune', (q.get('comune') || '').slice(0, 60)); pre('tetto', q.get('tetto')); pre('unita', q.get('unita'));
    const cq = parseFloat(q.get('consumo')); if (cq > 0) pre('consumo', String(cq));
    const fillP = () => Object.keys(ctx).forEach(k => { if (pf.elements[k]) pf.elements[k].value = ctx[k]; });
    fillP();
    if (pf.elements.servizio) pf.elements.servizio.value = (q.get('servizio') || '').slice(0, 120);
    if (pf.elements.note) pf.elements.note.value = (q.get('note') || '').slice(0, 300);
    pf.addEventListener('submit', async e => {
      e.preventDefault();
      if (pf._honey.value) return;                                     // antispam
      if (!pf.checkValidity()) { pf.reportValidity(); setMsg('Compila correttamente i campi obbligatori.', 'err'); return; }
      const f = new FormData(pf), v = k => String(f.get(k) || '').trim();
      const consumo = v('consumo') + ' ' + v('unita'), nome = v('nome') + ' ' + v('cognome');
      const tecnici = {};
      if (v('pagina')) tecnici['Pagina di invio'] = v('pagina');
      if (v('referrer')) tecnici['Provenienza (referrer)'] = v('referrer');
      ['source', 'medium', 'campaign', 'content', 'term'].forEach(k => { if (v('utm_' + k)) tecnici['UTM ' + k] = v('utm_' + k); });
      pbtn.disabled = true; setMsg('Invio in corso…');
      try {
        await RI.send(Object.assign({
          'Nome': v('nome'), 'Cognome': v('cognome'), 'Telefono': v('telefono'), 'Email': v('email') || 'Non indicata',
          'Comune': v('comune'), 'CAP': v('cap'), 'Tipo di tetto': v('tetto'), 'Consumo': consumo,
          'Servizio di interesse': v('servizio') || 'Preventivo fotovoltaico', 'Note': v('note') || '—'
        }, tecnici, {
          'Accettazione termini e Informativa Privacy': 'Sì — ' + RI.now(),
          _subject: 'Richiesta preventivo dal sito — ' + nome + ' — ' + v('comune'), _template: 'table', _captcha: 'false'
        }));
        pf.hidden = true; pok.hidden = false; pok.focus();
      } catch (err) {
        setMsg('Invio automatico non riuscito: si apre la tua posta per completare la richiesta.', 'err');
        RI.mailto('Richiesta preventivo dal sito — ' + nome + ' — ' + v('comune'),
          `Nome: ${v('nome')}\nCognome: ${v('cognome')}\nTelefono: ${v('telefono')}\nEmail: ${v('email')}\nComune: ${v('comune')}\nCAP: ${v('cap')}\nTipo di tetto: ${v('tetto')}\nConsumo: ${consumo}\nServizio: ${v('servizio')}\n\n(Pagina: ${v('pagina')})`);
      } finally { pbtn.disabled = false; }
    });
  }

  /* Comparsa progressiva degli elementi .rv (sezione Incentivi): solo con JS, senza JS tutto resta visibile. */
  (function () {
    var els = document.querySelectorAll('.rv');
    if (!els.length) return;
    if (!('IntersectionObserver' in window) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
    document.documentElement.classList.add('js-reveal');
    var io = new IntersectionObserver(function (en) {
      en.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
    els.forEach(function (el) { io.observe(el); });
  })();

  /* ============ SIMULATORE RISPARMIO: aggiorna le stime e precompila il modulo di richiesta ============ */
  (function () {
    var root = document.querySelector('[data-sim-root]');
    if (!root) return;
    var rng = root.querySelector('[data-sim-range]'), out = root.querySelector('[data-sim-out]'), citta = root.querySelector('[data-sim-citta]');
    var fmt = function (n) { return Math.round(n).toLocaleString('it-IT'); };
    var arr = function (n) { return Math.round(n / 10) * 10; };
    var tetto = function () { var r = root.querySelector('input[name="sim-tetto"]:checked'); return r ? r.value : ''; };
    function aggiorna() {
      var v = +rng.value;
      out.textContent = fmt(v) + ' € / anno';
      rng.setAttribute('aria-valuetext', fmt(v) + ' euro all’anno');
      root.querySelectorAll('[data-pct]').forEach(function (c) {
        var p = c.getAttribute('data-pct').split('-').map(Number);
        c.querySelector('[data-eur]').textContent = 'da ' + fmt(arr(v * p[0] / 100)) + ' a ' + fmt(arr(v * p[1] / 100)) + ' € l’anno';
      });
    }
    rng.addEventListener('input', aggiorna); aggiorna();
    var cta = root.querySelector('[data-sim-cta]');
    cta.addEventListener('click', function () {
      var u = new URL('preventivo.html', location.href), c = citta.value.trim();
      if (c) u.searchParams.set('comune', c);
      u.searchParams.set('tetto', tetto() === 'Piano' ? 'Piano' : 'Inclinato');
      u.searchParams.set('consumo', String(+rng.value)); u.searchParams.set('unita', '€/anno');
      u.searchParams.set('servizio', 'Fotovoltaico domestico');
      u.searchParams.set('note', 'Richiesta dal simulatore di risparmio (stime indicative).');
      cta.setAttribute('href', 'preventivo.html' + u.search);
    });
  })();
})();
