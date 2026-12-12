/* Renders diagrams from data attributes into inline SVG (prints cleanly).
   Parse tree:  <figure class="ptree" data-tree='S[ + S[a] S[a] ]'>  — node[children]; "quoted labels" may contain spaces.
                add data-box to draw every node as a box (classification charts).
   Flow chain:  <figure class="flow" data-flow='["lex.l","flex","lex.yy.c"]'> — even items = boxes, odd items = arrow labels.
   Flow graph:  <figure class="cfg" data-cfg='[["B1",["i = 0"],[2]], ["B2",["if i < 9 goto B2"],[2,3]], ...]'>
                [name, lines, successor block numbers (1-based)]. Back edges run on the left (red), forward skips on the right. */
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    if (tag === 'text') e.setAttribute('text-anchor', 'middle');
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function parse(src) {
    var toks = src.match(/"[^"]*"|\[|\]|[^\s\[\]]+/g) || [], i = 0;
    function node() {
      var label = toks[i++].replace(/^"|"$/g, ''), n = { label: label, kids: [] };
      if (toks[i] === '[') { i++; while (toks[i] !== ']') n.kids.push(node()); i++; }
      return n;
    }
    return node();
  }
  function textW(s, box) { return Math.max(box ? 60 : 18, s.length * (box ? 7.6 : 8.6) + (box ? 18 : 6)); }

  function tree(fig) {
    var box = fig.hasAttribute('data-box'), root = parse(fig.getAttribute('data-tree'));
    var gap = box ? 14 : 10, rowH = box ? 64 : 46, depth = 0;
    (function size(n, d) {                          // subtree width = max(own label, children side by side)
      n.d = d; depth = Math.max(depth, d); n.w = textW(n.label, box);
      var span = n.kids.reduce(function (s, k) { return s + size(k, d + 1) + gap; }, 0) - gap;
      return (n.sw = Math.max(n.w, span));
    })(root, 0);
    (function place(n, left) {                      // children centred in the subtree, parent centred over children
      if (!n.kids.length) { n.x = left + n.sw / 2; return; }
      var span = n.kids.reduce(function (s, k) { return s + k.sw + gap; }, 0) - gap, x = left + (n.sw - span) / 2;
      n.kids.forEach(function (k) { place(k, x); x += k.sw + gap; });
      n.x = (n.kids[0].x + n.kids[n.kids.length - 1].x) / 2;
    })(root, 0);
    var W = root.sw + 8, H = (depth + 1) * rowH, pad = 16;
    var svg = el('svg', { viewBox: (-4) + ' ' + (-pad) + ' ' + (W + 8) + ' ' + (H + pad / 2), width: Math.min(W + 8, 760), role: 'img' });
    svg.setAttribute('aria-label', 'Tree: ' + fig.getAttribute('data-tree'));
    var lines = el('g', { class: 'edges' }), nodes = el('g');
    (function draw(n) {
      var y = n.d * rowH, leaf = !n.kids.length;
      n.kids.forEach(function (k) {
        lines.appendChild(el('line', { x1: n.x, y1: y + (box ? 14 : 8), x2: k.x, y2: k.d * rowH - (box ? 14 : 12) }));
        draw(k);
      });
      if (box) nodes.appendChild(el('rect', { x: n.x - n.w / 2, y: y - 14, width: n.w, height: 28, rx: 5, class: leaf ? 'leafbox' : 'nodebox' }));
      nodes.appendChild(el('text', { x: n.x, y: y + 5, class: box ? 'boxlabel' : (leaf ? 'term' : 'nt') }, n.label));
    })(root);
    svg.appendChild(lines); svg.appendChild(nodes);
    fig.insertBefore(svg, fig.firstChild);
  }

  function flow(fig) {
    var items = JSON.parse(fig.getAttribute('data-flow')), x = 0, h = 40, parts = [];
    items.forEach(function (s, i) {
      var w = i % 2 ? Math.max(56, s.length * 7 + 20) : textW(s, true) + 6;
      parts.push({ s: s, x: x, w: w, box: i % 2 === 0 }); x += w;
    });
    var svg = el('svg', { viewBox: '-2 -6 ' + (x + 4) + ' ' + (h + 12), width: Math.min(x + 4, 760), role: 'img' });
    svg.setAttribute('aria-label', 'Flow: ' + items.join(' , '));
    parts.forEach(function (p) {
      if (p.box) {
        svg.appendChild(el('rect', { x: p.x, y: 6, width: p.w, height: h - 12, rx: 5, class: 'nodebox' }));
        svg.appendChild(el('text', { x: p.x + p.w / 2, y: h / 2 + 5, class: 'boxlabel' }, p.s));
      } else {
        svg.appendChild(el('line', { x1: p.x + 3, y1: h / 2, x2: p.x + p.w - 5, y2: h / 2, class: 'arrow' }));
        svg.appendChild(el('path', { d: 'M' + (p.x + p.w - 3) + ',' + h / 2 + 'l-7,-4v8z', class: 'head' }));
        svg.appendChild(el('text', { x: p.x + p.w / 2, y: h / 2 - 6, class: 'arrowlabel' }, p.s));
      }
    });
    fig.insertBefore(svg, fig.firstChild);
  }

  function cfg(fig) {
    var bs = JSON.parse(fig.getAttribute('data-cfg')), lane = 20, gap = 30, y = 4, w = 0, back = [], skip = [];
    bs.forEach(function (b, i) {
      b[1].forEach(function (l) { w = Math.max(w, l.length * 7.7 + 56); });
      b.y = y; b.h = b[1].length * 19 + 12; y += b.h + gap;
      b[2].forEach(function (t) { t--; if (t <= i) back.push([i, t]); else if (t > i + 1) skip.push([i, t]); });
    });
    function bySpan(a, b) { return Math.abs(a[0] - a[1]) - Math.abs(b[0] - b[1]); }
    back.sort(bySpan); skip.sort(bySpan);           // short jumps get the inner lane, so lanes nest
    var L = back.length * lane + 12, W = L + w + skip.length * lane + 12;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + (y - gap + 6), width: Math.min(W, 760), role: 'img' });
    svg.setAttribute('aria-label', 'Flow graph: ' + bs.map(function (b) {
      return b[0] + ' to ' + (b[2].map(function (t) { return bs[t - 1][0]; }).join(', ') || 'exit');
    }).join('; '));
    bs.forEach(function (b, i) {
      svg.appendChild(el('rect', { x: L, y: b.y, width: w, height: b.h, rx: 5, class: 'nodebox' }));
      svg.appendChild(el('text', { x: L + 20, y: b.y + 19, class: 'bname' }, b[0]));
      b[1].forEach(function (l, j) { svg.appendChild(el('text', { x: L + 42, y: b.y + 19 + j * 19, 'text-anchor': 'start', class: 'code' }, l)); });
      if (b[2].indexOf(i + 2) >= 0) {
        svg.appendChild(el('line', { x1: L + w / 2, y1: b.y + b.h, x2: L + w / 2, y2: b.y + b.h + gap - 6, class: 'arrow' }));
        svg.appendChild(el('path', { d: 'M' + (L + w / 2) + ',' + (b.y + b.h + gap) + 'l-4,-8h8z', class: 'head' }));
      }
    });
    function route(list, left) {
      list.forEach(function (e, k) {
        var x = left ? L : L + w, out = (left ? -1 : 1) * (k + 1) * lane, a = bs[e[0]], y1 = a.y + a.h - 7, y2 = bs[e[1]].y + 8;
        svg.appendChild(el('path', { d: 'M' + x + ',' + y1 + 'h' + out + 'V' + y2 + 'h' + -out, class: left ? 'jump back' : 'jump' }));
        svg.appendChild(el('path', { d: 'M' + x + ',' + y2 + (left ? 'l-8,-4v8z' : 'l8,-4v8z'), class: left ? 'head back' : 'head' }));
      });
    }
    route(back, true); route(skip, false);
    fig.insertBefore(svg, fig.firstChild);
  }

  document.querySelectorAll('figure.cfg').forEach(cfg);
  document.querySelectorAll('figure.ptree').forEach(tree);
  document.querySelectorAll('figure.flow').forEach(flow);
})();
