/* Renders small function plots into inline SVG (prints cleanly). Used for membership functions and activation functions.
   <figure class="plot" data-plot='{"x":[0,10],"y":[0,1],"xl":"x","yl":"µ(x)",
        "s":[{"pts":[[2,0],[5,1],[8,0]],"c":"a","l":"A","fill":1},
             {"f":"1/(1+Math.exp(-x))","c":"b","l":"sigmoid","dash":1}]}'>
     <figcaption>…</figcaption></figure>
   s = series: "pts" (piecewise-linear points) or "f" (expression in x). c = colour a|b|c|d. l = legend label.
   Optional: "xt"/"yt" tick values (default 5 even ticks), "w"/"h" size in px, "mark":[[x,y,"label"],…] dots. */
(function () {
  var NS = 'http://www.w3.org/2000/svg', COL = { a: '#8a3b12', b: '#0d5c63', c: '#6a4c93', d: '#3d8b4f' };
  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function ticks(r) { var t = [], i; for (i = 0; i <= 4; i++) t.push(+(r[0] + (r[1] - r[0]) * i / 4).toFixed(2)); return t; }
  function plot(fig) {
    var p = JSON.parse(fig.getAttribute('data-plot')), W = p.w || 440, H = p.h || 210, L = 42, R = 14, T = 12, B = 34;
    var sx = function (x) { return L + (x - p.x[0]) / (p.x[1] - p.x[0]) * (W - L - R); };
    var sy = function (y) { return T + (p.y[1] - y) / (p.y[1] - p.y[0]) * (H - T - B); };
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, role: 'img' });
    (p.xt || ticks(p.x)).forEach(function (t) {
      svg.appendChild(el('line', { 'class': 'grid', x1: sx(t), x2: sx(t), y1: T, y2: H - B }));
      svg.appendChild(el('text', { 'class': 'tick', x: sx(t), y: H - B + 15, 'text-anchor': 'middle' }, t));
    });
    (p.yt || ticks(p.y)).forEach(function (t) {
      svg.appendChild(el('line', { 'class': 'grid', x1: L, x2: W - R, y1: sy(t), y2: sy(t) }));
      svg.appendChild(el('text', { 'class': 'tick', x: L - 6, y: sy(t) + 4, 'text-anchor': 'end' }, t));
    });
    var y0 = Math.min(Math.max(0, p.y[0]), p.y[1]), x0 = Math.min(Math.max(0, p.x[0]), p.x[1]);
    svg.appendChild(el('line', { 'class': 'axis', x1: L, x2: W - R, y1: sy(y0), y2: sy(y0) }));
    svg.appendChild(el('line', { 'class': 'axis', x1: sx(x0), x2: sx(x0), y1: T, y2: H - B }));
    if (p.xl) svg.appendChild(el('text', { x: W - R, y: H - 4, 'text-anchor': 'end', 'font-style': 'italic' }, p.xl));
    if (p.yl) svg.appendChild(el('text', { x: 4, y: T + 4, 'font-style': 'italic' }, p.yl));
    var legend = [];
    (p.s || []).forEach(function (s) {
      var pts = s.pts, col = COL[s.c || 'a'];
      if (s.f) {
        var f = new Function('x', 'return ' + s.f), n = 160, i;   // ponytail: trusted local notes only, no sandbox
        pts = [];
        for (i = 0; i <= n; i++) { var x = p.x[0] + (p.x[1] - p.x[0]) * i / n; pts.push([x, Math.min(p.y[1], Math.max(p.y[0], f(x)))]); }
      }
      var d = pts.map(function (q, i) { return (i ? 'L' : 'M') + sx(q[0]).toFixed(1) + ',' + sy(q[1]).toFixed(1); }).join('');
      if (s.fill) svg.appendChild(el('path', { 'class': 'area', fill: col,
        d: d + 'L' + sx(pts[pts.length - 1][0]).toFixed(1) + ',' + sy(y0) + 'L' + sx(pts[0][0]).toFixed(1) + ',' + sy(y0) + 'Z' }));
      svg.appendChild(el('path', { 'class': 'curve', stroke: col, d: d, 'stroke-dasharray': s.dash ? '6 4' : 'none' }));
      if (s.l) legend.push('<i style="background:' + col + '"></i>' + s.l);
    });
    (p.mark || []).forEach(function (m) {
      svg.appendChild(el('circle', { cx: sx(m[0]), cy: sy(m[1]), r: 3.5, fill: '#1d1d1f' }));
      if (m[2]) svg.appendChild(el('text', { x: sx(m[0]) + 6, y: sy(m[1]) - 6, 'font-size': 11 }, m[2]));
    });
    fig.insertBefore(svg, fig.firstChild);
    if (legend.length) { var lg = document.createElement('div'); lg.className = 'legend'; lg.innerHTML = legend.join(''); svg.after(lg); }
  }
  document.querySelectorAll('figure.plot[data-plot]').forEach(plot);
})();
