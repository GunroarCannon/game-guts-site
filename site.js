// Interactive pieces for the Game Guts site. No libraries.
(function () {
  'use strict';

  // chapter menu on small screens
  var menu = document.querySelector('header.top .menu');
  if (menu) menu.addEventListener('click', function () { document.body.classList.toggle('navopen'); });

  // screenshot togglers: one picture at a time, buttons to switch
  document.querySelectorAll('.toggler').forEach(function (t) {
    var btns = t.querySelectorAll('.tg-b'), panes = t.querySelectorAll('.tg-p');
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        var i = +b.dataset.i;
        btns.forEach(function (x, k) { x.classList.toggle('on', k === i); });
        panes.forEach(function (x, k) { x.classList.toggle('on', k === i); });
      });
    });
  });

  // tier lists: drag items between rows, reset to the book's order
  document.querySelectorAll('.tier').forEach(function (tier) {
    var original = tier.innerHTML, dragged = null;
    function wire() {
      tier.querySelectorAll('.it').forEach(function (it) {
        it.draggable = true;
        it.addEventListener('dragstart', function () { dragged = it; it.classList.add('dragging'); });
        it.addEventListener('dragend', function () { it.classList.remove('dragging'); dragged = null; });
      });
      tier.querySelectorAll('.items').forEach(function (box) {
        box.addEventListener('dragover', function (e) { e.preventDefault(); box.classList.add('over'); });
        box.addEventListener('dragleave', function () { box.classList.remove('over'); });
        box.addEventListener('drop', function (e) {
          e.preventDefault(); box.classList.remove('over');
          if (dragged) box.appendChild(dragged);
        });
      });
    }
    wire();
    var tools = document.createElement('div');
    tools.className = 'tier-tools';
    tools.innerHTML = 'Drag the pictures to make your own list.<button type="button">Put them back</button>';
    tools.querySelector('button').addEventListener('click', function () { tier.innerHTML = original; wire(); });
    tier.parentNode.insertBefore(tools, tier.nextSibling);
  });

  // lesson finder
  var STAR = function (on) {
    var pts = [];
    for (var k = 0; k < 10; k++) {
      var r = k % 2 === 0 ? 10 : 4.4, a = (-90 + 36 * k) * Math.PI / 180;
      pts.push((12 + r * Math.cos(a)).toFixed(2) + ',' + (12.4 + r * Math.sin(a)).toFixed(2));
    }
    return '<svg width="15" height="15" viewBox="0 0 24 24" style="vertical-align:-2px"><polygon points="' + pts.join(' ') +
      '" fill="none" stroke="' + (on ? '#2b2634' : '#cbc4d2') + '" stroke-width="' + (on ? 1.75 : 1.1) + '" stroke-linejoin="round"/></svg>';
  };
  var SKULL = function (on) {
    return '<img src="img/d/doodles__skull1__red.png" alt="" style="opacity:' + (on ? 1 : 0.18) + '">';
  };
  var TAGNAMES = { general: 'general', godot: 'godot', web: 'web / three.js', fp: 'fowl play', oub: 'once upon a brawl', mc: 'madcrawl', sgp: 'stampede gp' };
  document.querySelectorAll('.finder').forEach(function (f) {
    var data = JSON.parse(f.dataset.lessons);
    data.forEach(function (l, i) { l.order = i; });
    var q = f.querySelector('.fsearch'), dif = f.querySelector('.fdiff'), pay = f.querySelector('.fpay'),
      sort = f.querySelector('.fsort'), list = f.querySelector('.flist'), count = f.querySelector('.fcount');
    function render() {
      f.querySelector('.fdiffv').textContent = dif.value;
      f.querySelector('.fpayv').textContent = pay.value;
      var want = Array.prototype.map.call(f.querySelectorAll('.ftags input:checked'), function (c) { return c.value; });
      var text = q.value.trim().toLowerCase();
      var rows = data.filter(function (l) {
        return l.diff <= +dif.value && l.pay >= +pay.value &&
          (!text || l.title.toLowerCase().indexOf(text) >= 0) &&
          want.every(function (t) { return l.tags.indexOf(t) >= 0; });
      });
      var s = sort.value;
      rows.sort(function (a, b) {
        if (s === 'worth') return (b.pay - b.diff) - (a.pay - a.diff) || a.order - b.order;
        if (s === 'easy') return a.diff - b.diff || b.pay - a.pay || a.order - b.order;
        if (s === 'pay') return b.pay - a.pay || a.diff - b.diff || a.order - b.order;
        return a.order - b.order;
      });
      count.textContent = rows.length + ' of ' + data.length + ' lessons';
      list.innerHTML = rows.map(function (l) {
        var sk = '', st = '';
        for (var i = 0; i < 5; i++) { sk += SKULL(i < l.diff); st += STAR(i < l.pay); }
        var tags = l.tags.map(function (t) { return '<span class="tag ' + t + '">' + (TAGNAMES[t] || t) + '</span>'; }).join('');
        return '<li><a class="t" href="' + l.href + '">' + l.title.replace(/</g, '&lt;') + '</a><span class="meter">hard: ' + sk +
          '</span><span class="meter">payoff: ' + st + '</span><span class="tagline"><span class="slash">// </span>' + tags + '</span></li>';
      }).join('');
    }
    [q, dif, pay, sort].forEach(function (el) { el.addEventListener('input', render); });
    f.querySelectorAll('.ftags input').forEach(function (c) { c.addEventListener('change', render); });
    render();
  });

  // dungeon generator: random rooms, a minimum spanning tree, a few extra loops, and the critical path
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
  function cross(a, b, c, d) {
    function o(p, q, r) { return (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x); }
    return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
  }
  function segNear(p, a, b) {
    var dx = b.x - a.x, dy = b.y - a.y, t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy)));
    return Math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy));
  }
  function generate(seed, n, loopMax) {
    var rnd = mulberry32(seed), rooms = [], tries = 0;
    while (rooms.length < n && tries < 4000) {
      tries++;
      var r = { x: 8 + rnd() * 96, y: 8 + rnd() * 96, r: 4 + rnd() * 3.5 };
      if (rooms.every(function (q) { return dist(r, q) > r.r + q.r + 8; })) rooms.push(r);
    }
    n = rooms.length;
    var start = 0, exit = 0;
    rooms.forEach(function (r, i) {
      if (r.x + r.y < rooms[start].x + rooms[start].y) start = i;
      if (r.x + r.y > rooms[exit].x + rooms[exit].y) exit = i;
    });
    var inT = {}, edges = [], used = 1; inT[start] = true;
    while (used < n) {
      var best = null;
      for (var i in inT) for (var j = 0; j < n; j++) if (!inT[j]) {
        var d = dist(rooms[i], rooms[j]);
        if (!best || d < best[0]) best = [d, +i, j];
      }
      edges.push([best[1], best[2]]); inT[best[2]] = true; used++;
    }
    var has = function (a, b) { return edges.some(function (e) { return (e[0] === a && e[1] === b) || (e[0] === b && e[1] === a); }); };
    var cands = [];
    for (var a = 0; a < n; a++) for (var b = a + 1; b < n; b++) if (!has(a, b)) cands.push([dist(rooms[a], rooms[b]), a, b]);
    cands.sort(function (p, q) { return p[0] - q[0]; });
    var extra = [];
    cands.forEach(function (c) {
      if (c[0] > loopMax || extra.length >= 4) return;
      var A = rooms[c[1]], B = rooms[c[2]];
      var all = edges.concat(extra);
      if (all.some(function (e) { return new Set([e[0], e[1], c[1], c[2]]).size === 4 && cross(A, B, rooms[e[0]], rooms[e[1]]); })) return;
      if (rooms.some(function (R, k) { return k !== c[1] && k !== c[2] && segNear(R, A, B) < R.r + 2.5; })) return;
      extra.push([c[1], c[2]]);
    });
    var adj = rooms.map(function () { return []; });
    edges.concat(extra).forEach(function (e) { adj[e[0]].push(e[1]); adj[e[1]].push(e[0]); });
    var prev = {}, queue = [start]; prev[start] = -1;
    while (queue.length) {
      var u = queue.shift();
      adj[u].forEach(function (v) { if (!(v in prev)) { prev[v] = u; queue.push(v); } });
    }
    var path = [], at = exit;
    while (at !== -1 && at !== undefined) { path.push(at); at = prev[at]; }
    return { rooms: rooms, edges: edges, extra: extra, path: path, start: start, exit: exit };
  }
  function draw(cv, g) {
    var ctx = cv.getContext('2d'), W = cv.width, s = W / 112;
    ctx.clearRect(0, 0, W, cv.height);
    var onPath = {};
    for (var i = 0; i + 1 < g.path.length; i++) { onPath[g.path[i] + '-' + g.path[i + 1]] = 1; onPath[g.path[i + 1] + '-' + g.path[i]] = 1; }
    function seg(e, dashed) {
      var A = g.rooms[e[0]], B = g.rooms[e[1]], d = dist(A, B), ux = (B.x - A.x) / d, uy = (B.y - A.y) / d;
      var on = onPath[e[0] + '-' + e[1]];
      ctx.beginPath();
      ctx.moveTo((A.x + ux * (A.r + 1.2)) * s, (A.y + uy * (A.r + 1.2)) * s);
      ctx.lineTo((B.x - ux * (B.r + 1.2)) * s, (B.y - uy * (B.r + 1.2)) * s);
      ctx.lineCap = 'round';
      ctx.setLineDash(on || !dashed ? [] : [2.5 * s, 2 * s]);
      ctx.strokeStyle = on ? '#e2483a' : (dashed ? '#346ec9' : '#2b2634');
      ctx.lineWidth = (on ? 1.1 : 0.55) * s;
      ctx.stroke();
    }
    g.edges.forEach(function (e) { seg(e, false); });
    g.extra.forEach(function (e) { seg(e, true); });
    ctx.setLineDash([]);
    g.rooms.forEach(function (r, k) {
      ctx.beginPath(); ctx.arc(r.x * s, r.y * s, r.r * s, 0, Math.PI * 2);
      ctx.fillStyle = k === g.start ? '#bfe3c4' : (k === g.exit ? '#f6b9b1' : '#f3e2bd');
      ctx.fill();
    });
    ctx.fillStyle = '#2b2634'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '600 ' + Math.round(2.6 * s) + 'px Fredoka, sans-serif';
    var S = g.rooms[g.start], E = g.rooms[g.exit];
    ctx.fillText('START', S.x * s, S.y * s); ctx.fillText('EXIT', E.x * s, E.y * s);
  }
  function mount(host) {
    host.className = 'dungeon';
    host.innerHTML = '<div class="dh">Roll your own floor</div><canvas width="1240" height="1240"></canvas>' +
      '<div class="dc"><button type="button" class="roll">Roll again</button>' +
      '<label>Rooms <input class="rooms" type="range" min="6" max="22" value="12"> <b class="rv">12</b></label>' +
      '<label>Extra loops under <input class="loop" type="range" min="0" max="60" value="36"> <b class="lv">36</b> m</label>' +
      '<label>Seed <input class="seed" type="number" value="11" style="width:6em"></label></div><div class="stats"></div>' +
      '<p class="stats">Black lines are the minimum spanning tree, dashed blue lines are the extra loops, and the red line is the critical path a breadth-first search finds from START to EXIT.</p>';
    var cv = host.querySelector('canvas'), rooms = host.querySelector('.rooms'), loop = host.querySelector('.loop'), seed = host.querySelector('.seed');
    function go() {
      host.querySelector('.rv').textContent = rooms.value; host.querySelector('.lv').textContent = loop.value;
      var g = generate(+seed.value || 1, +rooms.value, +loop.value);
      draw(cv, g);
      host.querySelector('.stats').textContent = g.rooms.length + ' rooms, ' + g.edges.length + ' tree corridors, ' + g.extra.length +
        ' extra loops, critical path ' + (g.path.length - 1) + ' corridors long.';
    }
    host.querySelector('.roll').addEventListener('click', function () { seed.value = Math.floor(Math.random() * 99999); go(); });
    [rooms, loop, seed].forEach(function (el) { el.addEventListener('input', go); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); else go();
    go();
  }
  document.querySelectorAll('.dungeon-widget').forEach(mount);
})();

// fixed timestep demo
(function () {
  document.querySelectorAll('.tick-widget').forEach(function (host) {
    host.className = 'dungeon';
    host.innerHTML = '<div class="dh">Ticks per frame</div><canvas width="1240" height="420"></canvas>' +
      '<div class="dc"><label>Tick rate <input class="hz" type="range" min="5" max="120" value="60"> <b class="hv">60</b> Hz</label>' +
      '<label>Step cap <input class="cap" type="range" min="1" max="10" value="5"> <b class="cv">5</b></label>' +
      '<button type="button" class="stall">Stall one frame</button></div><div class="stats"></div>';
    var cv = host.querySelector('canvas'), ctx = cv.getContext('2d'), hz = host.querySelector('.hz'), cap = host.querySelector('.cap');
    var frames = [], owed = 0, last = performance.now(), stall = false;
    host.querySelector('.stall').addEventListener('click', function () { stall = true; });
    function loop(now) {
      var dt = Math.min((now - last) / 1000, 0.5); last = now;
      if (stall) { dt += 0.25; stall = false; }
      var step = 1 / +hz.value; owed += dt;
      var n = 0;
      while (owed >= step && n < +cap.value) { owed -= step; n++; }
      if (n === +cap.value) owed = Math.min(owed, step);
      frames.push({ dt: dt, n: n }); if (frames.length > 60) frames.shift();
      host.querySelector('.hv').textContent = hz.value; host.querySelector('.cv').textContent = cap.value;
      ctx.clearRect(0, 0, cv.width, cv.height);
      var w = cv.width / 60;
      frames.forEach(function (f, i) {
        ctx.fillStyle = '#346ec9';
        var h = Math.min(f.dt * 1000, 120) * 1.6;
        ctx.fillRect(i * w + 2, 200 - h, w - 4, h);
        for (var k = 0; k < f.n; k++) { ctx.fillStyle = '#e2483a'; ctx.fillRect(i * w + 4, 220 + k * 18, w - 8, 14); }
      });
      ctx.fillStyle = '#2b2634'; ctx.font = '26px "Patrick Hand", sans-serif'; ctx.textAlign = 'left';
      ctx.fillText('frame time (blue)', 10, 30); ctx.fillText('ticks run that frame (red)', 10, 410);
      var avg = frames.reduce(function (s, f) { return s + f.n; }, 0) / frames.length;
      host.querySelector('.stats').textContent = 'Average ' + avg.toFixed(2) + ' ticks per frame. A stalled frame owes a lot of time; the cap stops it from running so many ticks that the next frame stalls too.';
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
  });
})();
