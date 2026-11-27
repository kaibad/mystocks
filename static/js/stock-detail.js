(function () {
  const dataEl = document.getElementById("chart-data");
  if (!dataEl) return;

  const payload = JSON.parse(dataEl.textContent);
  const num = v => (v === null ? null : parseFloat(v));
  const prices = payload.prices.map(p => ({
    date: p.date,
    open: num(p.open), high: num(p.high), low: num(p.low),
    close: num(p.close), ltp: num(p.ltp),
    volume: p.volume,
    change: num(p.change), changePct: num(p.change_pct),
  }));
  const byDate = Object.fromEntries(prices.map(p => [p.date, p]));
  const fmt = n => n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const set = (id, text) => { document.getElementById(id).textContent = text; };

  function candleSvg(p) {
    const W = 260, H = 280, top = 34, bottom = 40;
    let lo = Math.min(p.low, p.ltp), hi = Math.max(p.high, p.ltp);
    if (hi === lo) { hi += 1; lo -= 1; }
    const y = v => top + (hi - v) / (hi - lo) * (H - top - bottom);

    const color = p.close >= p.open ? "#059669" : "#dc2626";
    const cx = 90, half = 22;
    const bodyTop = y(Math.max(p.open, p.close));
    const bodyH = Math.max(y(Math.min(p.open, p.close)) - bodyTop, 2);

    // Labels for open, close and LTP, pushed apart so they never overlap
    const labels = [
      { name: "Open", v: p.open, color: "#475569" },
      { name: "Close", v: p.close, color: color },
      { name: "LTP", v: p.ltp, color: "#2563eb" },
    ].map(l => ({ ...l, py: y(l.v), ty: y(l.v) }))
     .sort((a, b) => a.py - b.py);
    for (let i = 1; i < labels.length; i++) {
      if (labels[i].ty - labels[i - 1].ty < 16) labels[i].ty = labels[i - 1].ty + 16;
    }
    const labelSvg = labels.map(l => `
      <line x1="${cx + half}" y1="${l.py}" x2="${cx + half + 12}" y2="${l.ty}" stroke="${l.color}" stroke-width="1"/>
      <text x="${cx + half + 16}" y="${l.ty + 4}" font-size="12" font-weight="600" fill="${l.color}">${l.name} ${fmt(l.v)}</text>`
    ).join("");

    const ltpY = y(p.ltp);
    return `<svg viewBox="0 0 ${W} ${H}" class="w-full">
      <text x="${cx}" y="16" text-anchor="middle" font-size="12" fill="#64748b">High ${fmt(p.high)}</text>
      <line x1="${cx}" y1="${y(p.high)}" x2="${cx}" y2="${y(p.low)}" stroke="${color}" stroke-width="2"/>
      <rect x="${cx - half}" y="${bodyTop}" width="${half * 2}" height="${bodyH}" fill="${color}" rx="2"/>
      <line x1="${cx - half - 6}" y1="${ltpY}" x2="${cx + half + 6}" y2="${ltpY}" stroke="#2563eb" stroke-width="1.5" stroke-dasharray="4 3"/>
      ${labelSvg}
      <text x="${cx}" y="${H - 10}" text-anchor="middle" font-size="12" fill="#64748b">Low ${fmt(p.low)}</text>
    </svg>`;
  }

  function show(date) {
    const p = byDate[date];
    if (!p) return;
    const label = date === payload.today ? "Today" : (date === prices[0].date ? "Latest" : "Selected day");
    set("day-label", label);
    set("day-date", date);
    document.getElementById("candle").innerHTML = candleSvg(p);
    set("s-open", fmt(p.open));
    set("s-high", fmt(p.high));
    set("s-low", fmt(p.low));
    set("s-close", fmt(p.close));
    set("s-ltp", fmt(p.ltp));
    set("s-volume", p.volume === null ? "-" : p.volume.toLocaleString("en-US"));

    const change = document.getElementById("s-change");
    change.classList.remove("text-emerald-600", "text-red-600");
    if (p.change === null) {
      change.textContent = "-";
    } else {
      change.textContent = `${fmt(p.change)} (${fmt(p.changePct)}%)`;
      change.classList.add(p.change >= 0 ? "text-emerald-600" : "text-red-600");
    }

    document.querySelectorAll("tr[data-date]").forEach(r =>
      r.classList.toggle("bg-emerald-50", r.dataset.date === date)
    );
  }

  document.querySelectorAll("tr[data-date]").forEach(r =>
    r.addEventListener("click", e => {
      if (e.target.closest("a")) return;  // the Edit link keeps its own job
      show(r.dataset.date);
      document.getElementById("day-panel").scrollIntoView({ behavior: "smooth", block: "nearest" });
    })
  );

  if (!byDate[payload.today]) {
    document.getElementById("today-note").classList.remove("hidden");
  }
  const start = byDate[payload.selected] ? payload.selected
              : byDate[payload.today] ? payload.today
              : prices[0].date;
  show(start);
})();