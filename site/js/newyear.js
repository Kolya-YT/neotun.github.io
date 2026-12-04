'use strict';
/* ============================================================================
   NeoTUN — NeoTUN New Year 2027
   Snowfall, countdown, festive tree art and live event statistics.
   Data source: /api/v1/christmas/public (real event data only).
   ============================================================================ */

(function () {
  const REDUCED = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const EVENT_API = 'https://app.neotun.ru/api/v1/christmas/public';
  const EVENT_THEME_ID = 'ny-event-theme';
  const EVENT_THEME_HREF = '/css/newyear.css?v=20261205-unique-ornaments';

  const NEW_YEAR_2027 = Date.parse('2027-01-01T00:00:00+03:00');
  let countdownTimer = null;
  let snowCleanup = null;
  let eventLoadInProgress = false;
  document.documentElement.classList.add('ny-event-pending');

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }
  function onReady(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn, { once: true });
    else fn();
  }
  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
  }
  function formatNumber(n) {
    try { return new Intl.NumberFormat('ru-RU').format(n); }
    catch (e) { return String(n); }
  }

  /* ── Snowfall ───────────────────────────────────────────────────────────── */
  function initSnow() {
    if (REDUCED || !document.body || snowCleanup) return;

    const canvas = document.createElement('canvas');
    canvas.id = 'ny-snow';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.appendChild(canvas);

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let width = 0;
    let height = 0;
    let dpr = 1;
    let flakes = [];
    let raf = null;
    let last = 0;
    let running = true;

    const rand = (a, b) => a + Math.random() * (b - a);

    function buildFlakes() {
      const count = Math.max(26, Math.min(78, Math.round(width / 17)));
      flakes = Array.from({ length: count }, () => ({
        x: rand(0, width),
        y: rand(0, height),
        r: rand(0.7, 2.15),
        vy: rand(14, 40),
        vx: rand(-8, 8),
        phase: rand(0, Math.PI * 2),
        alpha: rand(0.22, 0.72)
      }));
    }

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      canvas.style.width = width + 'px';
      canvas.style.height = height + 'px';
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      buildFlakes();
    }

    function frame(now) {
      if (!running) return;
      if (!last) last = now;
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;

      ctx.clearRect(0, 0, width, height);
      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.phase += dt * 0.35;
        f.x += (f.vx + Math.sin(f.phase) * 8) * dt;
        f.y += f.vy * dt;
        if (f.y > height + 5) {
          f.y = -5;
          f.x = rand(0, width);
        }
        if (f.x < -6) f.x = width + 6;
        else if (f.x > width + 6) f.x = -6;

        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(224,247,255,' + f.alpha.toFixed(3) + ')';
        ctx.fill();
      }
      raf = window.requestAnimationFrame(frame);
    }

    resize();
    raf = window.requestAnimationFrame(frame);

    let resizeTimer = null;
    function handleResize() {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(resize, 160);
    }
    function handleVisibility() {
      if (document.hidden) {
        running = false;
        if (raf) window.cancelAnimationFrame(raf);
      } else if (!running) {
        running = true;
        last = 0;
        raf = window.requestAnimationFrame(frame);
      }
    }
    window.addEventListener('resize', handleResize, { passive: true });
    document.addEventListener('visibilitychange', handleVisibility);
    snowCleanup = function () {
      running = false;
      if (raf) window.cancelAnimationFrame(raf);
      clearTimeout(resizeTimer);
      window.removeEventListener('resize', handleResize);
      document.removeEventListener('visibilitychange', handleVisibility);
      canvas.remove();
      snowCleanup = null;
    };
  }

  function stopSnow() {
    if (snowCleanup) snowCleanup();
  }

  /* ── Tree artwork ───────────────────────────────────────────────────────── */
  // Canonical tree geometry shared with the Telegram Mini App (viewBox 400×500),
  // so every placement lands exactly where the participant put it.
  const LIGHTS = [
    [200, 104, '#ffe9b8'], [178, 138, '#9fe9ff'], [222, 138, '#ffe9b8'],
    [156, 190, '#9fe9ff'], [200, 182, '#ffe9b8'], [244, 190, '#9fe9ff'],
    [128, 232, '#ffe9b8'], [200, 226, '#ff9ec4'], [272, 232, '#9fe9ff'],
    [118, 278, '#9fe9ff'], [170, 272, '#ffe9b8'], [230, 272, '#9fe9ff'],
    [282, 278, '#ffe9b8'], [86, 330, '#ffe9b8'], [148, 324, '#9fe9ff'],
    [200, 322, '#ff9ec4'], [252, 324, '#9fe9ff'], [314, 330, '#ffe9b8'],
    [62, 362, '#9fe9ff'], [132, 358, '#ffe9b8'], [200, 356, '#9fe9ff'],
    [268, 358, '#ffe9b8'], [338, 362, '#9fe9ff']
  ];

  const ORNAMENTS = [
    [168, 200, 6.2, '#ff9ec4'], [232, 208, 6.8, '#f4d58d'],
    [140, 290, 6.2, '#9fe9ff'], [260, 292, 6.8, '#ff9ec4'],
    [200, 300, 7.2, '#f4d58d'], [168, 342, 6.2, '#9fe9ff'],
    [232, 344, 6.2, '#f4d58d']
  ];

  const LEVEL_THRESHOLDS = [1, 10, 25, 45, 70];
  function levelForTotal(total) {
    let level = 1;
    LEVEL_THRESHOLDS.forEach(function (threshold, index) {
      if (Number(total) >= threshold) level = index + 1;
    });
    return Math.max(1, Math.min(5, level));
  }

  function treeSvg(suffix, level) {
    const stageLevel = Math.max(1, Math.min(5, Number(level) || 1));
    const tier = 'nyTier' + suffix;
    const edge = 'nyEdge' + suffix;
    const star = 'nyStar' + suffix;
    const halo = 'nyHalo' + suffix;

    const lights = LIGHTS.map(function (l, i) {
      const delay = (-0.35 * (i % 9) - 0.15).toFixed(2);
      return '<g class="ny-light" style="animation-delay:' + delay + 's;color:' + l[2] + '">' +
        '<circle cx="' + l[0] + '" cy="' + l[1] + '" r="6.5" fill="currentColor" opacity=".14"/>' +
        '<circle cx="' + l[0] + '" cy="' + l[1] + '" r="2.7" fill="currentColor"/>' +
        '</g>';
    }).join('');

    const ornaments = ORNAMENTS.map(function (o) {
      return '<g>' +
        '<circle cx="' + o[0] + '" cy="' + o[1] + '" r="' + o[2] + '" fill="' + o[3] + '" opacity=".92"/>' +
        '<circle cx="' + (o[0] - o[2] * 0.32) + '" cy="' + (o[1] - o[2] * 0.34) + '" r="' + (o[2] * 0.28) + '" fill="#ffffff" opacity=".55"/>' +
        '<circle cx="' + o[0] + '" cy="' + o[1] + '" r="' + (o[2] + 4) + '" fill="none" stroke="' + o[3] + '" stroke-opacity=".18" stroke-width="1"/>' +
        '</g>';
    }).join('');

    return '' +
      '<svg class="ny-tree ny-tree-level-' + stageLevel + '" data-level="' + stageLevel + '" viewBox="0 0 400 500" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Новогодняя ёлка NeoTUN 2027">' +
        '<defs>' +
          '<linearGradient id="' + tier + '" x1="80" y1="58" x2="320" y2="428" gradientUnits="userSpaceOnUse">' +
            '<stop stop-color="#115266"/>' +
            '<stop offset=".42" stop-color="#0a2f4e"/>' +
            '<stop offset="1" stop-color="#061a33"/>' +
          '</linearGradient>' +
          '<linearGradient id="' + edge + '" x1="100" y1="90" x2="300" y2="400" gradientUnits="userSpaceOnUse">' +
            '<stop stop-color="#c8f6ff" stop-opacity=".8"/>' +
            '<stop offset=".5" stop-color="#7fd8ff" stop-opacity=".32"/>' +
            '<stop offset="1" stop-color="#f4d58d" stop-opacity=".15"/>' +
          '</linearGradient>' +
          '<radialGradient id="' + star + '" cx="0" cy="0" r="1" gradientTransform="translate(200 48) rotate(90) scale(72)">' +
            '<stop stop-color="#ffe9b8" stop-opacity=".95"/>' +
            '<stop offset=".4" stop-color="#f4d58d" stop-opacity=".34"/>' +
            '<stop offset="1" stop-color="#f4d58d" stop-opacity="0"/>' +
          '</radialGradient>' +
          '<radialGradient id="' + halo + '" cx="0" cy="0" r="1" gradientTransform="translate(200 264) rotate(90) scale(195 185)">' +
            '<stop stop-color="#7fd8ff" stop-opacity=".2"/>' +
            '<stop offset=".58" stop-color="#4a7dff" stop-opacity=".055"/>' +
            '<stop offset="1" stop-color="#4a7dff" stop-opacity="0"/>' +
          '</radialGradient>' +
        '</defs>' +
        '<ellipse cx="200" cy="264" rx="195" ry="185" fill="url(#' + halo + ')"/>' +
        '<ellipse cx="200" cy="458" rx="142" ry="26" fill="#0b2c4a" fill-opacity=".55" stroke="#7fd8ff" stroke-opacity=".16"/>' +
        '<circle cx="200" cy="48" r="72" fill="url(#' + star + ')"/>' +
        '<g class="ny-star">' +
          '<path d="M200 24l7 14 15 2-11 10 3 15-14-8-14 8 3-15-11-10 15-2z" fill="#ffe9b8"/>' +
          '<path d="M200 33l5 10 11 1.5-8 7 2.2 11-10.2-5.8L189.8 63l2.2-11-8-7 11-1.5z" fill="#fff8e6" opacity=".72"/>' +
        '</g>' +
        '<rect x="175" y="370" width="50" height="58" rx="6" fill="#081a2e"/>' +
        '<rect x="175" y="370" width="50" height="58" rx="6" stroke="#7fd8ff" stroke-opacity=".16"/>' +
        '<path class="ny-tree-tier" d="M200 58 L292 160 L250 160 L330 255 L275 255 L360 370 L40 370 L125 255 L70 255 L150 160 L108 160 Z" fill="url(#' + tier + ')" stroke="url(#' + edge + ')"/>' +
        '<path class="ny-tree-snow" d="M108 160 Q200 150 292 160"/>' +
        '<path class="ny-tree-snow" d="M70 255 Q200 240 330 255"/>' +
        '<path class="ny-tree-snow" d="M40 370 Q200 352 360 370"/>' +
        '<path class="ny-garland" d="M200 92 C168 120 232 132 192 160 C156 186 244 198 202 226 C162 252 252 268 208 294 C170 318 258 332 214 356 C188 370 224 384 206 398"/>' +
        lights +
        ornaments +
        '<g class="ny-level-extra ny-level-2" opacity="' + (stageLevel >= 2 ? '1' : '0') + '"><circle cx="112" cy="212" r="9" fill="#9fe9ff"/><circle cx="288" cy="212" r="9" fill="#ffe9b8"/><circle cx="92" cy="300" r="7" fill="#ff9ec4"/><circle cx="308" cy="300" r="7" fill="#9fe9ff"/></g>' +
        '<g class="ny-level-extra ny-level-3" opacity="' + (stageLevel >= 3 ? '1' : '0') + '"><path d="M150 118 Q270 170 142 224 Q270 278 145 336" fill="none" stroke="#ffe9b8" stroke-width="3" stroke-linecap="round" stroke-dasharray="3 8"/><circle cx="200" cy="246" r="12" fill="#ffe9b8" opacity=".85"/><circle cx="200" cy="246" r="19" fill="none" stroke="#ffe9b8" stroke-opacity=".5"/></g>' +
        '<g class="ny-level-extra ny-level-4" opacity="' + (stageLevel >= 4 ? '1' : '0') + '"><path d="M82 176l4 10 10 4-10 4-4 10-4-10-10-4 10-4z M318 176l4 10 10 4-10 4-4 10-4-10-10-4 10-4z M72 342l3 8 8 3-8 3-3 8-3-8-8-3 8-3z M328 342l3 8 8 3-8 3-3 8-3-8-8-3 8-3z" fill="#fff1c4"/><circle cx="200" cy="120" r="48" fill="none" stroke="#9fe9ff" stroke-opacity=".5" stroke-dasharray="2 9"/></g>' +
        '<g class="ny-level-extra ny-level-5" opacity="' + (stageLevel >= 5 ? '1' : '0') + '"><circle cx="200" cy="260" r="170" fill="none" stroke="#ffe9b8" stroke-opacity=".28" stroke-width="2" stroke-dasharray="1 10"/><circle cx="200" cy="48" r="88" fill="none" stroke="#ffe9b8" stroke-opacity=".55" stroke-width="2"/><path d="M200 6l5 13 13 5-13 5-5 13-5-13-13-5 13-5z M24 250l4 10 10 4-10 4-4 10-4-10-10-4 10-4z M376 250l4 10 10 4-10 4-4 10-4-10-10-4 10-4z" fill="#ffe9b8"/></g>' +
        '<g>' +
          '<rect x="108" y="408" width="44" height="32" rx="5" fill="#0d3557" stroke="#f4d58d" stroke-opacity=".5"/>' +
          '<path d="M130 408v32M108 424h44" stroke="#f4d58d" stroke-opacity=".62" stroke-width="2"/>' +
          '<rect x="252" y="412" width="36" height="28" rx="5" fill="#123a5e" stroke="#7fd8ff" stroke-opacity=".45"/>' +
          '<path d="M270 412v28M252 426h36" stroke="#7fd8ff" stroke-opacity=".55" stroke-width="2"/>' +
        '</g>' +
      '</svg>';
  }

  function renderTreeLevel(level) {
    const stageLevel = Math.max(1, Math.min(5, Number(level) || 1));
    $$('.ny-tree-art').forEach(function (el, index) {
      el.innerHTML = treeSvg(index + 1, stageLevel);
      el.dataset.level = String(stageLevel);
    });
  }

  function initTrees() {
    renderTreeLevel(1);
  }

  function initTreeTilt() {
    if (REDUCED || !window.matchMedia || !window.matchMedia('(pointer:fine)').matches) return;
    $$('.ny-tree-stage').forEach(function (stage) {
      const art = $('.ny-tree-art', stage);
      if (!art) return;
      stage.addEventListener('pointermove', function (event) {
        const rect = stage.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const px = (event.clientX - rect.left) / rect.width - 0.5;
        const py = (event.clientY - rect.top) / rect.height - 0.5;
        art.style.transform = 'perspective(900px) rotateY(' + (px * 6).toFixed(2) + 'deg) rotateX(' + (-py * 6).toFixed(2) + 'deg)';
      }, { passive: true });
      stage.addEventListener('pointerleave', function () {
        art.style.transform = '';
      });
    });
  }

  /* ── Countdown ──────────────────────────────────────────────────────────── */
  function initCountdown() {
    const root = $('[data-ny-countdown]');
    if (!root) return;
    const label = $('[data-ny-countdown-label]');
    const days = $('[data-ny-unit="days"]', root);
    const hours = $('[data-ny-unit="hours"]', root);
    const minutes = $('[data-ny-unit="minutes"]', root);
    const seconds = $('[data-ny-unit="seconds"]', root);

    function pad(n) { return String(n).padStart(2, '0'); }

    function tick() {
      let diff = NEW_YEAR_2027 - Date.now();
      if (diff <= 0) {
        if (days) days.textContent = '00';
        if (hours) hours.textContent = '00';
        if (minutes) minutes.textContent = '00';
        if (seconds) seconds.textContent = '00';
        root.classList.add('is-done');
        if (label) label.textContent = 'С Новым годом 2027!';
        return false;
      }
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      const s = Math.floor((diff % 60000) / 1000);
      if (days) days.textContent = pad(d);
      if (hours) hours.textContent = pad(h);
      if (minutes) minutes.textContent = pad(m);
      if (seconds) seconds.textContent = pad(s);
      return true;
    }

    if (countdownTimer) clearInterval(countdownTimer);
    if (tick()) {
      countdownTimer = setInterval(function () {
        if (!tick()) { clearInterval(countdownTimer); countdownTimer = null; }
      }, 1000);
    } else countdownTimer = null;
  }

  function stopCountdown() {
    if (countdownTimer) clearInterval(countdownTimer);
    countdownTimer = null;
  }

  function setEventEnabled(enabled) {
    enabled = !!enabled;
    document.documentElement.classList.remove('ny-event-pending');
    document.body.classList.toggle('ny-event-enabled', enabled);
    document.body.classList.toggle('ny-event-disabled', !enabled);
    const themeColor = $('meta[name="theme-color"]');
    if (themeColor) themeColor.content = enabled ? '#030a16' : '#050510';

    // Load the festive stylesheet only while the bot event is enabled.
    let themeLink = document.getElementById(EVENT_THEME_ID);
    if (enabled && !themeLink) {
      themeLink = document.createElement('link');
      themeLink.id = EVENT_THEME_ID;
      themeLink.rel = 'stylesheet';
      themeLink.href = EVENT_THEME_HREF;
      document.head.appendChild(themeLink);
    } else if (!enabled && themeLink) {
      themeLink.remove();
    }

    const hero = $('.hero');
    if (hero) hero.classList.toggle('hero-ny', enabled);
    const badge = $('.hero-badge');
    if (badge) badge.innerHTML = enabled
      ? '<span class="hero-badge-dot"></span>🎄 NeoTUN New Year 2027 · зимний сезон открыт'
      : '<span class="hero-badge-dot"></span>Сервис защищённого доступа · работает прямо сейчас';
    const title = $('.hero h1');
    if (title) title.innerHTML = enabled
      ? 'NeoTUN <span class="highlight">New Year 2027</span>'
      : 'NeoTUN — защищённый доступ<br>через <span class="highlight">совместимые приложения</span>';
    const subtitle = $('.hero-sub');
    if (subtitle) subtitle.textContent = enabled
      ? 'Защищённый доступ через совместимые приложения — в атмосфере зимы и северного сияния. Получите подписку, выберите приложение и подключитесь за минуту.'
      : 'NeoTUN — самостоятельный сервис с собственным названием и сайтом neotun.ru. Он работает с совместимыми открытыми клиентами. Получите подписку, выберите приложение и подключитесь за несколько шагов.';
    const scroll = $('.hero-scroll');
    if (scroll) scroll.href = enabled ? '#newyear' : '#how';

    if (enabled) {
      initCountdown();
      initSnow();
    } else {
      stopCountdown();
      stopSnow();
    }
  }

  /* ── Live tree data ─────────────────────────────────────────────────────── */
  const EVENT_API_PREVIEW = EVENT_API + '?preview=1';
  const TOY_ICONS = {
    ball: '🔴',
    gift: '🎁',
    snowflake: '❄️',
    star: '⭐'
  };

  function escapeXml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&apos;');
  }

  function ornamentMarkup(toys) {
    const groups = (toys || []).slice(0, 500).map(function (toy) {
      // Same coordinate space and clamps as the Mini App tree (viewBox 400×500),
      // so the public tree matches the Mini App exactly.
      const rawX = toy.x != null ? Number(toy.x) : Number(toy.pos_x) / 100;
      const rawY = toy.y != null ? Number(toy.y) : Number(toy.pos_y) / 100;
      const x = Math.max(30, Math.min(370, (Number.isFinite(rawX) ? rawX : 0.5) * 400));
      const y = Math.max(30, Math.min(470, (Number.isFinite(rawY) ? rawY : 0.5) * 500));
      const scale = Math.max(0.6, Math.min(1.6, Number(toy.scale) || 1));
      const rotation = Math.max(-45, Math.min(45, Number(toy.rotation) || 0));
      const ornament = toy.ornament || {};
      const icon = toy.icon || ornament.icon || toy.ornament_icon || toy.ornament_emoji || TOY_ICONS[toy.toy_type] || TOY_ICONS.ball;
      const author = toy.author || toy.user_label || toy.username || '';
      const ornamentName = toy.ornament_name || ornament.name || toy.name || '';
      const rarity = toy.ornament_rarity || ornament.rarity || toy.rarity || '';
      const title = [ornamentName, author, toy.wish].filter(Boolean).join(' · ') || 'Украшение на ёлке';
      const wish = String(toy.wish || '');
      const rarityClass = rarity ? ' ny-ornament--' + String(rarity).toLowerCase().replace(/[^a-z0-9_-]/g, '') : '';
      return '<g class="ny-ornament' + rarityClass + '" role="button" tabindex="0" data-author="' + escapeXml(author) +
        '" data-wish="' + escapeXml(wish) + '" data-icon="' + escapeXml(icon) +
        '" aria-label="' + escapeXml(title || 'Открыть пожелание') + '" transform="translate(' + x.toFixed(2) + ' ' + y.toFixed(2) + ') ' +
        'rotate(' + rotation.toFixed(1) + ') scale(' + scale.toFixed(3) + ')">' +
          '<title>' + escapeXml(title) + '</title>' +
          '<text text-anchor="middle" dominant-baseline="central" font-size="22">' + escapeXml(icon) + '</text>' +
        '</g>';
    }).join('');

    return '<svg class="ny-ornaments-svg" viewBox="0 0 400 500" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
      groups + '</svg>';
  }

  function showOrnamentMessage(author, wish, icon) {
    let modal = document.getElementById('ny-ornament-message-modal');
    if (!modal) {
      modal = document.createElement('div');
      modal.id = 'ny-ornament-message-modal';
      modal.className = 'ny-ornament-message-modal';
      modal.setAttribute('role', 'dialog');
      modal.setAttribute('aria-modal', 'true');
      modal.setAttribute('aria-labelledby', 'ny-ornament-message-title');
      modal.innerHTML = '<div class="ny-ornament-message-card">' +
        '<button type="button" class="ny-ornament-message-close" aria-label="Закрыть">×</button>' +
        '<div class="ny-ornament-message-icon" aria-hidden="true"></div>' +
        '<div class="ny-ornament-message-kicker">ПОСЛАНИЕ НА ЁЛКЕ</div>' +
        '<h3 id="ny-ornament-message-title">Новогоднее пожелание</h3>' +
        '<div class="ny-ornament-message-author"></div>' +
        '<p class="ny-ornament-message-text"></p></div>';
      modal.addEventListener('click', function (event) {
        if (event.target === modal || event.target.closest('.ny-ornament-message-close')) {
          modal.classList.remove('is-open');
          modal.setAttribute('aria-hidden', 'true');
        }
      });
      document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && modal.classList.contains('is-open')) {
          modal.classList.remove('is-open');
          modal.setAttribute('aria-hidden', 'true');
        }
      });
      document.body.appendChild(modal);
    }
    modal.querySelector('.ny-ornament-message-icon').textContent = icon || '🎄';
    modal.querySelector('.ny-ornament-message-author').textContent = author || 'Участник NeoTUN';
    modal.querySelector('.ny-ornament-message-text').textContent = wish || 'Пусть новый год принесёт счастье и удачу! ✨';
    modal.classList.add('is-open');
    modal.setAttribute('aria-hidden', 'false');
  }

  function renderOrnaments(toys) {
    ['ny-tree-ornaments', 'ny-hero-ornaments'].forEach(function (id) {
      const layer = document.getElementById(id);
      if (!layer) return;
      layer.innerHTML = ornamentMarkup(toys);
      layer.querySelectorAll('.ny-ornament').forEach(function (ornament) {
        function openMessage() {
          showOrnamentMessage(
            ornament.getAttribute('data-author'),
            ornament.getAttribute('data-wish'),
            ornament.getAttribute('data-icon')
          );
        }
        ornament.addEventListener('click', openMessage);
        ornament.addEventListener('keydown', function (event) {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            openMessage();
          }
        });
      });
    });
  }

  function renderUniqueOrnaments(items) {
    const section = document.getElementById('ny-unique-ornaments');
    const grid = document.getElementById('ny-unique-ornaments-grid');
    const count = document.getElementById('ny-unique-ornaments-count');
    if (!section || !grid) return;

    const unique = new Map();
    (Array.isArray(items) ? items : []).forEach(function (item) {
      const key = String(item && (item.key || item.ornament_key) || '').trim();
      if (!key || unique.has(key)) return;
      unique.set(key, {
        key: key,
        name: String(item.name || item.ornament_name || 'Уникальное украшение'),
        icon: String(item.icon || item.ornament_icon || '🎁'),
        rarity: String(item.rarity || item.ornament_rarity || 'common').toLowerCase()
      });
    });

    const ornaments = Array.from(unique.values());
    if (count) count.textContent = formatNumber(ornaments.length);
    section.hidden = ornaments.length === 0;
    grid.innerHTML = ornaments.map(function (item) {
      const rarity = item.rarity.replace(/[^a-z0-9_-]/g, '') || 'common';
      return '<div class="ny-unique-ornament ny-unique-ornament--' + escapeXml(rarity) + '">' +
        '<span class="ny-unique-ornament-icon" aria-hidden="true">' + escapeXml(item.icon) + '</span>' +
        '<span class="ny-unique-ornament-name">' + escapeXml(item.name) + '</span>' +
        '<span class="ny-unique-ornament-rarity">' + escapeXml(item.rarity) + '</span>' +
      '</div>';
    }).join('');
  }

  async function fetchUniqueOrnaments(controller) {
    const urls = [EVENT_API + '?include_unique=1', EVENT_API_PREVIEW + '&include_unique=1'];
    for (let i = 0; i < urls.length; i++) {
      try {
        const response = await fetch(urls[i], {
          method: 'GET',
          mode: 'cors',
          cache: 'no-store',
          headers: { Accept: 'application/json' },
          signal: controller.signal
        });
        if (!response.ok) continue;
        const data = await response.json();
        if (data && data.enabled === true && Array.isArray(data.unique_ornaments)) {
          return data.unique_ornaments;
        }
      } catch (e) {
        if (e && e.name === 'AbortError') throw e;
      }
    }
    return [];
  }

  function setEventOffline(message) {
    const card = $('.ny-event-card');
    if (card) card.classList.add('is-off');
    setText('ny-stat-toys', '—');
    setText('ny-stat-participants', '—');
    setText('ny-stat-level', '—');
    setText('ny-progress-label', 'Событие ещё не запущено');
    setText('ny-progress-value', '—');
    setText('ny-tree-status', 'Скоро');
    setText('ny-event-note', message || 'Статистика появится, когда ёлка откроется для всех. Следите за анонсами в Telegram.');
    const fill = document.getElementById('ny-progress-fill');
    if (fill) fill.style.width = '0%';
    renderOrnaments([]);
  }

  async function fetchEventPayload(controller) {
    // Public launch first; while the event is still admin-only the API hides it,
    // so fall back to the real preview feed (same data the Mini App shows).
    const urls = [EVENT_API, EVENT_API_PREVIEW];
    for (let i = 0; i < urls.length; i++) {
      try {
        const response = await fetch(urls[i], {
          method: 'GET',
          mode: 'cors',
          cache: 'no-store',
          headers: { Accept: 'application/json' },
          signal: controller.signal
        });
        if (!response.ok) continue;
        const data = await response.json();
        if (data && data.enabled === true) return data;
      } catch (e) {
        if (e && e.name === 'AbortError') throw e;
      }
    }
    return null;
  }

  async function loadEvent() {
    const card = $('.ny-event-card');
    if (!window.fetch || eventLoadInProgress) return;
    eventLoadInProgress = true;

    const controller = new AbortController();
    const timeout = setTimeout(function () { controller.abort(); }, 9000);

    try {
      const data = await fetchEventPayload(controller);

      if (!data || data.enabled !== true) {
        setEventEnabled(false);
        setEventOffline();
        return;
      }

      setEventEnabled(true);
      const progress = data.progress || {};
      const total = Number(progress.total_toys || 0);
      const participants = data.participants == null ? null : Number(data.participants);
      const level = levelForTotal(total);
      const maxLevel = Number(progress.max_level || 5);
      const percent = Math.max(0, Math.min(100, Number(progress.percent || 0)));
      const placements = Array.isArray(data.placements) ? data.placements : (data.recent_toys || []);
      if (card) card.classList.remove('is-off');
      setText('ny-stat-toys', formatNumber(total));
      setText('ny-stat-participants', participants == null ? '—' : formatNumber(participants));
      setText('ny-stat-level', level + ' / ' + maxLevel);
      renderTreeLevel(level);
      setText('ny-progress-value', percent + '%');
      const fill = document.getElementById('ny-progress-fill');
      if (fill) fill.style.width = percent + '%';

      if (level >= maxLevel) {
        setText('ny-progress-label', 'Максимальный уровень достигнут');
      } else {
        const next = Number(progress.next_level_target || 0);
        setText('ny-progress-label', next > total
          ? 'До следующего уровня: ' + formatNumber(next - total)
          : 'Прогресс украшения');
      }

      setText('ny-tree-status', total
        ? formatNumber(total) + ' украшений'
        : 'Ёлка ждёт первых игрушек');
      setText('ny-event-note', data.preview
        ? 'Предпросмотр события: ёлка ещё не открыта для всех, но украшения на ней реальные. Нарядить ёлку можно в Telegram Mini App.'
        : 'Статистика обновляется автоматически. Нарядить ёлку можно в Telegram Mini App.');
      renderOrnaments(placements);
      const uniqueOrnaments = await fetchUniqueOrnaments(controller);
      renderUniqueOrnaments(uniqueOrnaments);
    } catch (e) {
      setEventEnabled(false);
      setEventOffline('Новогоднее событие сейчас недоступно. Основная часть сайта продолжает работать.');
      setText('ny-tree-status', 'Событие недоступно');
    } finally {
      clearTimeout(timeout);
      eventLoadInProgress = false;
    }
  }

  onReady(function () {
    initTrees();
    initTreeTilt();
    loadEvent();
    // Keep the website synchronized with bot event-mode changes.
    window.setInterval(loadEvent, 60000);
  });
})();
