/* Renders diagrams from data attributes into inline SVG (prints cleanly).
   Parse tree:  <figure class="ptree" data-tree='S[ + S[a] S[a] ]'>  — node[children]; "quoted labels" may contain spaces.
                add data-box to draw every node as a box (classification charts).
   Flow chain:  <figure class="flow" data-flow='["lex.l","flex","lex.yy.c"]'> — even items = boxes, odd items = arrow labels. */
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

  document.querySelectorAll('figure.ptree').forEach(tree);
  document.querySelectorAll('figure.flow').forEach(flow);
})();
