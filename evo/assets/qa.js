/* Question banks: "Show all / Hide all" buttons and a running count of opened answers.
   <div class="qa-tools"><button data-qa="open">Show all answers</button><button data-qa="close">Hide all</button><span id="qa-count"></span></div> */
(function () {
  var qs = document.querySelectorAll('details.qa'), count = document.getElementById('qa-count');
  function update() {
    if (!count) return;
    var seen = document.querySelectorAll('details.qa[data-seen]').length;
    count.textContent = seen + ' / ' + qs.length + ' answers checked';
  }
  qs.forEach(function (d) { d.addEventListener('toggle', function () { if (d.open) d.setAttribute('data-seen', ''); update(); }); });
  document.querySelectorAll('[data-qa]').forEach(function (b) {
    b.addEventListener('click', function () { var open = b.getAttribute('data-qa') === 'open'; qs.forEach(function (d) { d.open = open; }); });
  });
  window.addEventListener('beforeprint', function () { qs.forEach(function (d) { d.open = true; }); });
  update();
})();
