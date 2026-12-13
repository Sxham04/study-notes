/* Reusable MCQ drill engine for every page in this workspace.
   Banks call addQuestions(unit, [...]) where each item is
   {t:"topic", q:"stem", a:["CORRECT", "wrong", "wrong", "wrong"], why:"explanation"}.
   The correct option is always written first; the engine shuffles option order.
   Mount with: <div class="quiz" data-units="1,2" data-count="25"></div>
   Questions you miss are remembered in this browser and served first next time.
   Printable list instead of a drill: <div class="quiz" data-units="1" data-mode="sheet"></div> */
(function () {
  const BANK = (window.QBANK = window.QBANK || []);
  window.addQuestions = (unit, items) =>
    items.forEach((x, i) => BANK.push(Object.assign({ id: "u" + unit + "-" + i, unit }, x)));

  const KEY = "cw-mcq-misses";
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
  const save = (m) => { try { localStorage.setItem(KEY, JSON.stringify(m)); } catch (e) {} };
  const shuffle = (a) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // Same order on every load, so "(c)" means the same thing on paper and on screen.
  const hash = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return Math.imul(h ^ (h >>> 15), 2654435761) >>> 0; };

  function sheet(el, pool) {
    let n = 0;
    el.innerHTML = [...new Set(pool.map((q) => q.t))].map((t) => {
      const start = n + 1;
      return `<h3>${esc(t)}</h3><ol class="mcq" start="${start}">` + pool.filter((q) => q.t === t).map((q) => {
        n++;
        const opts = q.a.map((text, i) => ({ text, ok: i === 0, k: hash(q.id + text) })).sort((x, y) => x.k - y.k);
        const right = opts.findIndex((o) => o.ok);
        return `<li>${esc(q.q)}<ol type="a">${opts.map((o) => `<li>${esc(o.text)}</li>`).join("")}</ol>` +
          `<details><summary>Answer</summary><b>(${String.fromCharCode(97 + right)}) ${esc(opts[right].text)}.</b> ${esc(q.why)}</details></li>`;
      }).join("") + "</ol>";
    }).join("");
  }

  function mount(el) {
    const units = (el.dataset.units || "1,2").split(",").map(Number);
    const count = +el.dataset.count || 25;
    const pool = BANK.filter((q) => units.includes(q.unit));

    if (el.dataset.mode === "sheet") return sheet(el, pool);

    function run(set) {
      const misses = load();
      let answered = 0, right = 0;
      const wrongTopics = [], wrongIds = [];
      el.innerHTML = `<div class="qbar"><span>Question bank: ${pool.length}</span><span>This set: ${set.length}</span><span class="score">Score: 0 / 0</span></div>`;
      const bar = el.querySelector(".score");
      set.forEach((q, n) => {
        const card = document.createElement("div");
        card.className = "qcard";
        const opts = shuffle(q.a.map((text, i) => ({ text, ok: i === 0 })));
        card.innerHTML = `<div class="num">Q${n + 1} · Unit ${q.unit} · ${esc(q.t)}</div><div class="stem">${esc(q.q)}</div>` +
          opts.map((o, i) => `<button class="opt" data-i="${i}">${String.fromCharCode(97 + i)}) ${esc(o.text)}</button>`).join("") +
          `<div class="why">${esc(q.why)}</div>`;
        card.querySelectorAll("button.opt").forEach((b) => b.addEventListener("click", () => {
          const pickOk = opts[b.dataset.i].ok;
          card.querySelectorAll("button.opt").forEach((x, i) => { x.disabled = true; if (opts[i].ok) x.classList.add("right"); });
          if (!pickOk) { b.classList.add("wrong"); misses[q.id] = (misses[q.id] || 0) + 1; wrongTopics.push(q.t); wrongIds.push(q.id); }
          else { right++; if (misses[q.id]) misses[q.id]--; }
          save(misses);
          card.classList.add("done");
          bar.textContent = `Score: ${right} / ${++answered}`;
          if (answered === set.length) finish();
        }));
        el.appendChild(card);
      });

      function finish() {
        const end = document.createElement("div");
        end.className = "qend";
        const pct = Math.round((100 * right) / set.length);
        const topics = [...new Set(wrongTopics)];
        end.innerHTML = `<b>Done: ${right} / ${set.length} (${pct}%)</b>` +
          (topics.length ? `<p>Revise in the notes: ${topics.map(esc).join(", ")}.</p>` : `<p>Clean sweep. Try a fresh set tomorrow to test retention.</p>`) +
          `<button class="btn" data-a="new">New set</button>` +
          (wrongIds.length ? `<button class="btn ghost" data-a="retry">Retry my ${wrongIds.length} mistakes</button>` : "");
        end.querySelector('[data-a="new"]').onclick = () => { run(pick()); el.scrollIntoView(); };
        const r = end.querySelector('[data-a="retry"]');
        if (r) r.onclick = () => { run(shuffle(pool.filter((q) => wrongIds.includes(q.id)))); el.scrollIntoView(); };
        el.appendChild(end);
      }
    }

    // Previously missed questions first, then random fill.
    function pick() {
      const misses = load();
      const ordered = shuffle(pool).sort((x, y) => (misses[y.id] || 0) - (misses[x.id] || 0));
      return shuffle(ordered.slice(0, Math.min(count, pool.length)));
    }
    run(pick());
  }

  document.addEventListener("DOMContentLoaded", () => document.querySelectorAll(".quiz").forEach(mount));
})();
