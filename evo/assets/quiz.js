/* Click-to-check MCQs.
   <div class="mcq" data-ans="c"><p>Question</p><ol type="a"><li>..</li>…</ol><div class="why">explanation</div></div>
   Click an option: it turns green (right) or red (wrong), the right one is shown, and the explanation appears. */
(function () {
  document.querySelectorAll('.mcq').forEach(function (q) {
    var ans = q.getAttribute('data-ans').charCodeAt(0) - 97, opts = q.querySelectorAll('ol > li');
    opts.forEach(function (li, i) {
      li.tabIndex = 0;
      function pick() {
        if (q.classList.contains('done')) return;
        q.classList.add('done');
        li.classList.add(i === ans ? 'right' : 'wrong');
        opts[ans].classList.add('right');
        var s = document.getElementById('score');
        if (s && i === ans) s.textContent = +s.textContent + 1;
      }
      li.addEventListener('click', pick);
      li.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
    });
  });
  var t = document.getElementById('total');
  if (t) t.textContent = document.querySelectorAll('.mcq').length;
})();
