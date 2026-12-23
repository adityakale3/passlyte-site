/* Passlyte site behaviour. Everything here is an enhancement: the page is
   fully readable with this file blocked, which is why the reveal class is
   gated on .js rather than hiding content in the stylesheet. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Sticky nav gets its rule only once it has something above it. */
  var nav = document.getElementById('nav');
  if (nav) {
    var onScroll = function () { nav.classList.toggle('stuck', window.scrollY > 8); };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* Mobile drawer. The previous builds simply deleted the nav below 900px. */
  var btn = document.getElementById('navBtn');
  var drawer = document.getElementById('drawer');
  if (btn && drawer) {
    btn.addEventListener('click', function () {
      var open = drawer.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      document.body.style.overflow = open ? 'hidden' : '';
    });
    drawer.addEventListener('click', function (ev) {
      if (ev.target.tagName === 'A') {
        drawer.classList.remove('open');
        btn.setAttribute('aria-expanded', 'false');
        document.body.style.overflow = '';
      }
    });
    window.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && drawer.classList.contains('open')) { btn.click(); }
    });
  }

  /* Reveal on scroll. Content is visible by default; this only adds the
     transition, and it is skipped entirely under reduced motion. */
  var rv = [].slice.call(document.querySelectorAll('.rv'));
  if (rv.length) {
    if (reduce || !('IntersectionObserver' in window)) {
      rv.forEach(function (el) { el.classList.add('in'); });
    } else {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
        });
      }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
      rv.forEach(function (el) { io.observe(el); });
    }
  }

  /* The demo pass. At the goal the next tap redeems and the card starts
     again, because that is what the product actually does -- the reward is
     taken, not banked. */
  var tap = document.getElementById('tap');
  var card = document.getElementById('passCard');
  if (tap && card) {
    var dots = [].slice.call(card.querySelectorAll('.stamp'));
    var countEl = card.querySelector('#passCount');
    var rewardEl = card.querySelector('#passReward');
    var GOAL = dots.length;
    var TICK = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#111314" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>';
    var n = dots.filter(function (d) { return d.classList.contains('on'); }).length;

    var paint = function (popIndex) {
      dots.forEach(function (d, i) {
        var on = i < n;
        d.classList.toggle('on', on);
        d.innerHTML = on ? TICK : '';
        if (on && i === popIndex && !reduce) {
          d.classList.remove('pop');
          void d.offsetWidth;
          d.classList.add('pop');
        }
      });
      countEl.textContent = n + '/' + GOAL;
      rewardEl.textContent = n >= GOAL ? 'Free coffee — ready now'
        : (GOAL - n) + ' to a free coffee';
    };

    tap.addEventListener('click', function () {
      if (n >= GOAL) { n = 0; paint(); return; }
      n++; paint(n - 1);
    });
    paint();
  }

  /* ---------------------------------------------------------------------
     Scroll demos.
     Each .scroller is a tall section with a sticky .stage inside it. We map
     how far the section has scrolled onto 0..1, split that into steps, and
     write the result to the DOM. Nothing here moves the scroll position --
     the page scrolls at its own speed and the demo reads it.

     It stays off under reduced motion and below 860px, where the CSS unpins
     the stage and shows every step at once. The end state is painted in both
     cases, so no one ever sees an empty frame.
  --------------------------------------------------------------------- */
  var scrollers = [].slice.call(document.querySelectorAll('.scroller'));
  if (scrollers.length) {
    var SEQ_MIN = 860;
    var clamp01 = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };

    var paintDemo = function (sc, step, sub) {
      var screen = sc.querySelector('.screen');
      var items = sc.querySelectorAll('.sx li');
      var panels = sc.querySelectorAll('.panel');
      var i;
      if (screen) { screen.setAttribute('data-step', String(step)); }
      for (i = 0; i < items.length; i++) {
        items[i].classList.toggle('on', i === step);
      }
      /* The near-you demo has one panel that is always up. */
      if (panels.length > 1) {
        for (i = 0; i < panels.length; i++) {
          panels[i].classList.toggle('on', i === step);
        }
      } else if (panels.length === 1) {
        panels[0].classList.add('on');
      }
      var dotWrap = panels[step] && panels[step].querySelector('[data-dots]');
      if (dotWrap) {
        var dots = dotWrap.children;
        var goal = dots.length;
        /* Step 1 fills as you scroll through it; step 2 is already full. */
        var filled = step < 1 ? 0 : step > 1 ? goal : Math.round(sub * goal);
        for (i = 0; i < goal; i++) { dots[i].classList.toggle('on', i < filled); }
        var panel = panels[step];
        var cnt = panel.querySelector('[data-count]');
        var rw = panel.querySelector('[data-reward]');
        if (cnt) { cnt.textContent = filled + '/' + goal; }
        if (rw) {
          rw.textContent = filled >= goal ? 'Free coffee \u2014 ready now'
            : filled === 0 ? 'Scan to start'
            : (goal - filled) + ' to a free coffee';
        }
      }
    };

    var endState = function (sc) {
      var last = sc.querySelectorAll('.sx li').length - 1;
      paintDemo(sc, last < 0 ? 0 : last, 1);
      /* Unpinned, every panel is on screen at once, so a panel we are not
         "on" must not sit there reading 0/10 next to a finished one. */
      var wraps = sc.querySelectorAll('[data-dots]');
      for (var i = 0; i < wraps.length; i++) {
        var dots = wraps[i].children, g = dots.length, j;
        for (j = 0; j < g; j++) { dots[j].classList.add('on'); }
        var panel = wraps[i].closest('.panel');
        if (!panel) { continue; }
        var cnt = panel.querySelector('[data-count]');
        var rw = panel.querySelector('[data-reward]');
        if (cnt) { cnt.textContent = g + '/' + g; }
        if (rw) { rw.textContent = 'Free coffee \u2014 ready now'; }
      }
    };

    /* null, not false: on a narrow first load `want` is already false, and
       `want === seqOn` would return before anything painted the end state --
       which left the demo cards reading 0/10 on every phone. */
    var seqOn = null;
    var tick = function () {
      for (var k = 0; k < scrollers.length; k++) {
        var sc = scrollers[k];
        var r = sc.getBoundingClientRect();
        var total = r.height - window.innerHeight;
        if (total <= 0) { endState(sc); continue; }
        var p = clamp01(-r.top / total);
        var n = sc.querySelectorAll('.sx li').length || 1;
        var raw = p * n;
        var step = Math.min(Math.floor(raw), n - 1);
        paintDemo(sc, step, clamp01(raw - step));
      }
    };

    var queued = false;
    var onMove = function () {
      if (queued) { return; }
      queued = true;
      window.requestAnimationFrame(function () { queued = false; tick(); });
    };

    var sync = function () {
      var want = !reduce && window.innerWidth >= SEQ_MIN;
      if (want === seqOn) { if (want) { tick(); } return; }
      seqOn = want;
      if (want) {
        window.addEventListener('scroll', onMove, { passive: true });
        tick();
      } else {
        window.removeEventListener('scroll', onMove);
        scrollers.forEach(endState);
      }
    };
    sync();
    window.addEventListener('resize', sync, { passive: true });
  }

  /* Figures count up once, when they first come into view. The final value
     lives in the markup, so a blocked script or reduced motion still shows
     the real number rather than a zero. */
  var tallies = [].slice.call(document.querySelectorAll('[data-tally]'));
  if (tallies.length && !reduce && 'IntersectionObserver' in window) {
    var fmt = function (n) { return n.toLocaleString('en-IN'); };
    var io2 = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) { return; }
        var el = en.target;
        io2.unobserve(el);
        var end = parseFloat(el.getAttribute('data-tally'));
        if (!isFinite(end)) { return; }
        var t0 = null, DUR = 900;
        var run = function (ts) {
          if (t0 === null) { t0 = ts; }
          var k = Math.min((ts - t0) / DUR, 1);
          var eased = 1 - Math.pow(1 - k, 3);
          el.textContent = fmt(Math.round(end * eased));
          if (k < 1) { window.requestAnimationFrame(run); }
        };
        window.requestAnimationFrame(run);
      });
    }, { threshold: 0.4 });
    tallies.forEach(function (el) { io2.observe(el); });
  }
})();
