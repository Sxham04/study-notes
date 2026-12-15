/* Top navbar for every sheet. Add a page here and it appears in the bar everywhere.
   Pages load it with <script src="(../)*nav.js"></script> just before </body>. */
(function () {
  var SUBJECTS = [
    ['fuzzy', 'Fuzzy & NN', [
      ['index.html', 'Kit'], ['notes/unit-1-soft-computing.html', 'Unit 1'], ['notes/unit-2-fuzzy-logic.html', 'Unit 2'],
      ['notes/unit-3-neural-networks.html', 'Unit 3'], ['notes/unit-4-nn-architectures.html', 'Unit 4'],
      ['notes/unit-5-advanced-nn.html', 'Unit 5'], ['notes/numericals.html', 'Numericals'],
      ['notes/pyq-mid-questions.html', 'Mid PYQs'], ['notes/pyq-end-term-questions.html', 'End PYQs'],
      ['miniproject/viva-sheet.html', 'Viva']]],
    ['evo', 'Evolutionary', [
      ['index.html', 'Kit'], ['notes/unit-1-optimization-and-ea-basics.html', 'Unit 1'], ['notes/unit-1-qa.html', 'Q&A 1'],
      ['notes/unit-2-genetic-algorithms-and-gp.html', 'Unit 2'], ['notes/unit-2-qa.html', 'Q&A 2'],
      ['notes/unit-3-swarm-intelligence.html', 'Unit 3'], ['notes/unit-3-qa.html', 'Q&A 3'],
      ['notes/unit-4-multimodal-and-moea.html', 'Unit 4'], ['notes/unit-4-qa.html', 'Q&A 4'],
      ['notes/unit-5-advanced-ec.html', 'Unit 5'], ['notes/unit-5-qa.html', 'Q&A 5'],
      ['notes/pyq-end-term-questions.html', 'End PYQs'], ['notes/pyq-all-papers-by-topic.html', 'PYQs by topic'],
      ['notes/exam-programs.html', 'Programs']]],
    ['compiler', 'Compiler', [
      ['notes/unit-1-introduction-lexical-grammars.html', 'Unit 1'], ['notes/unit-2-parsing-techniques.html', 'Unit 2'],
      ['notes/unit-3-semantic-analysis-icg.html', 'Unit 3'], ['notes/unit-4-symbol-table-runtime.html', 'Unit 4'],
      ['notes/unit-5-code-optimization-error-handling.html', 'Unit 5'],
      ['notes/teacher-notes.html', 'Teacher Notes'],
      ['notes/pyq-questions.html', 'PYQs'], ['notes/practice-questions.html', 'Practice']]],
    ['composite', 'Composite', [
      ['notes/unit-1-introduction-fibers-matrices.html', 'Unit 1'], ['notes/unit-2-behaviour-treatment-matrix-composites.html', 'Unit 2'],
      ['notes/unit-3-manufacturing-mechanics.html', 'Unit 3'], ['notes/unit-4-laminates-tooling-prepreg.html', 'Unit 4'],
      ['notes/unit-5-testing-failure-thermal.html', 'Unit 5'], ['notes/ete-important-topics.html', 'End topics'],
      ['notes/ete-theory.html', 'End theory'], ['notes/ete-numericals.html', 'End numericals'],
      ['notes/pyq-important-topics.html', 'Mid topics'], ['notes/pyq-theory.html', 'Mid theory'],
      ['notes/pyq-numericals.html', 'Mid numericals']]],
    ['creative', 'Creative Writing', [
      ['index.html', 'Kit'], ['notes/unit-1-introduction.html', 'Unit 1'], ['notes/unit-2-to-be-a-writer.html', 'Unit 2'],
      ['notes/unit-3-short-stories.html', 'Unit 3'], ['notes/unit-4-drama-poetry.html', 'Unit 4'],
      ['notes/sample-mcqs.html', 'Sample MCQs'],
      ['lessons/0001-unit-1-mcq-drill.html', 'MCQ 1'], ['lessons/0002-unit-2-mcq-drill.html', 'MCQ 2'],
      ['lessons/0004-unit-3-mcq-drill.html', 'MCQ 3'], ['lessons/0005-unit-4-mcq-drill.html', 'MCQ 4'],
      ['notes/endterm-pyq-answers.html', 'End PYQs'], ['lessons/0003-mixed-mock-test.html', 'Mock'],
      ['lessons/0006-endterm-mock-test.html', 'End mock']]]
  ];

  var root = document.currentScript.src.replace(/[^\/]*$/, '');
  var here = decodeURI(location.href.split(/[?#]/)[0]);
  var rel = here.indexOf(decodeURI(root)) === 0 ? here.slice(decodeURI(root).length) : '';
  if (rel === '') rel = 'index.html';
  var subj = rel.split('/')[0];

  function link(href, text, on) {
    var a = document.createElement('a');
    a.href = root + href; a.textContent = text;
    if (on) a.setAttribute('aria-current', 'page');
    return a;
  }
  var nav = document.createElement('nav');
  nav.className = 'sitenav';
  nav.setAttribute('aria-label', 'All sheets');
  var top = document.createElement('div');
  top.appendChild(link('index.html', 'All subjects', rel === 'index.html')).className = 'home';
  var pages = null;
  SUBJECTS.forEach(function (s) {
    top.appendChild(link(s[0] + '/' + s[2][0][0], s[1], s[0] === subj));
    if (s[0] === subj) pages = s[2];
  });
  nav.appendChild(top);
  if (pages) {
    var row = document.createElement('div');
    row.className = 'pages';
    pages.forEach(function (p) { row.appendChild(link(subj + '/' + p[0], p[1], subj + '/' + p[0] === rel)); });
    nav.appendChild(row);
  }

  var css = document.createElement('style');
  css.textContent =
    '.sitenav{position:sticky;top:0;z-index:50;background:#1d1d1f;font:13px/1.3 system-ui,sans-serif;box-shadow:0 1px 3px rgba(0,0,0,.25)}' +
    '.sitenav div{display:flex;gap:2px;overflow-x:auto;padding:4px 10px;scrollbar-width:thin;max-width:1100px;margin:0 auto}' +
    '.sitenav .pages{background:#2c2c2e;max-width:none;padding-left:max(10px,calc((100% - 1100px)/2 + 10px))}' +
    '.sitenav a{color:#e8e8ea;text-decoration:none;padding:4px 9px;border-radius:4px;white-space:nowrap}' +
    '.sitenav a:hover{background:#3a3a3c;color:#fff}' +
    '.sitenav a[aria-current]{background:#f3f1ea;color:#1d1d1f;font-weight:600}' +
    '.sitenav a.home{font-weight:700;margin-right:6px}' +
    '[id]{scroll-margin-top:80px}' +
    '@media print{.sitenav{display:none}}';
  document.head.appendChild(css);
  document.body.insertBefore(nav, document.body.firstChild);
  window.addEventListener('beforeprint', function () { document.querySelectorAll('details').forEach(function (d) { d.open = true; }); });
})();
