/* GlowYourEnergy: alleen wat echt nodig is. Menu, zwevende knoppen en formulier. */
(function () {
  var d = document, html = d.documentElement;
  var knop = d.querySelector('.menu-toggle'), menu = d.getElementById('mobile-nav');

  function zet(open) {
    knop.setAttribute('aria-expanded', open);
    knop.querySelector('.label').textContent = open ? 'Sluiten' : 'Menu';
    menu.classList.toggle('is-open', open);
    menu.inert = !open;
    html.classList.toggle('nav-open', open);
  }
  knop.addEventListener('click', function () { zet(!menu.classList.contains('is-open')); });
  menu.addEventListener('click', function (e) { if (e.target.closest('a')) zet(false); });
  d.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && menu.classList.contains('is-open')) { zet(false); knop.focus(); }
  });
  matchMedia('(min-width: 1120px)').addEventListener('change', function () { zet(false); });

  /* Zwevende knoppen verschijnen pas voorbij het eerste scherm.
     De browser meldt dit zelf, er loopt dus niets mee tijdens het scrollen. */
  var top = d.querySelector('.fab--top'), balk = d.querySelector('.book-bar'), kop = d.querySelector('.site-header');
  var baken = d.createElement('div');
  baken.style.cssText = 'position:absolute;top:0;left:0;width:1px;height:700px;pointer-events:none;visibility:hidden';
  d.body.appendChild(baken);
  new IntersectionObserver(function (r) {
    var voorbij = !r[0].isIntersecting;
    top.classList.toggle('is-visible', voorbij);
    top.inert = !voorbij;
    balk.classList.toggle('is-visible', voorbij);
    balk.inert = !voorbij;
    kop.classList.toggle('is-stuck', voorbij);
  }).observe(baken);
  top.addEventListener('click', function () { scrollTo(0, 0); });

  /* Contactformulier */
  var form = d.querySelector('form[data-validate]');
  if (!form) return;
  var status = form.querySelector('.form-status'), app = form.querySelector('.form-app');
  var regels = {
    naam: [function (e) { return e.value.trim().length > 1; }, 'Vul je naam in.'],
    email: [function (e) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(e.value.trim()); }, 'Vul een geldig mailadres in.'],
    bericht: [function (e) { return e.value.trim().length > 9; }, 'Schrijf kort waar je voor komt (minimaal 10 tekens).'],
    privacy: [function (e) { return e.checked; }, 'Geef aan dat je akkoord gaat met de privacyverklaring.']
  };
  function check(veld) {
    var r = regels[veld.name];
    if (!r) return true;
    var goed = r[0](veld);
    veld.closest('.field, .check').querySelector('.err').textContent = goed ? '' : r[1];
    if (goed) veld.removeAttribute('aria-invalid'); else veld.setAttribute('aria-invalid', 'true');
    return goed;
  }
  function meld(tekst) { status.hidden = false; status.textContent = tekst; }
  function klaarzetten() {
    var f = new FormData(form);
    var tekst = 'Naam: ' + f.get('naam') + '\nMail: ' + f.get('email') +
      (f.get('telefoon') ? '\nTelefoon: ' + f.get('telefoon') : '') +
      '\nOnderwerp: ' + f.get('sessie') + '\n\n' + f.get('bericht');
    app.querySelector('a').href = 'https://wa.me/' + form.dataset.app + '?text=' + encodeURIComponent(tekst);
    app.hidden = false;
    location.href = 'mailto:' + form.dataset.mail + '?subject=' + encodeURIComponent('Aanvraag via de website') + '&body=' + encodeURIComponent(tekst);
  }
  form.addEventListener('input', function (e) { if (e.target.hasAttribute('aria-invalid')) check(e.target); });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var fout = Array.from(form.elements).filter(function (v) { return v.name && !check(v); });
    if (fout.length) { fout[0].focus(); return meld('Er ontbreekt nog iets. Kijk je even naar de gemarkeerde velden?'); }
    if (form.elements._gotcha.value) return;
    if (!form.dataset.dienst) {
      meld('Je mailprogramma opent met je bericht. Druk daar op verzenden. Gebeurt er niets? Gebruik dan de knop hieronder.');
      return klaarzetten();
    }
    meld('Je bericht wordt verstuurd.');
    fetch(form.dataset.dienst, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
      .then(function (r) { if (!r.ok) throw 0; location.href = '/bedankt/'; })
      .catch(function () { meld('Versturen lukte niet. Stuur je bericht via je mailprogramma of WhatsApp.'); klaarzetten(); });
  });
})();
