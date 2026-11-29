(function () {
  "use strict";

  const AUTH_TOKEN = window.__WIREBUS_TOKEN__ || "";
  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = {
    items: [],
    filtered: [],
    activeCategory: "all",
    search: "",
    activeItem: null,
    lastResult: null,
    favorites: new Set(JSON.parse(localStorage.getItem("wirebus_favs") || "[]")),
    history: [],
    portsData: null,
  };

  const els = {
    search: document.getElementById("global-search"),
    themeToggle: document.getElementById("theme-toggle"),
    navTabs: Array.from(document.querySelectorAll(".nav-tab")),
    views: {
      catalog: document.getElementById("view-catalog"),
      studio: document.getElementById("view-studio"),
      comms: document.getElementById("view-comms"),
      history: document.getElementById("view-history"),
    },
    filters: document.getElementById("category-filters"),
    catalogGrid: document.getElementById("catalog-grid"),
    catalogCount: document.getElementById("catalog-count"),
    studioList: document.getElementById("studio-list"),
    sidebarCount: document.getElementById("sidebar-count"),
    activeLogo: document.getElementById("active-logo"),
    activeTitle: document.getElementById("active-title"),
    activeMeta: document.getElementById("active-meta"),
    cliCommand: document.getElementById("cli-command"),
    btnRunActive: document.getElementById("btn-run-active"),
    btnFavActive: document.getElementById("btn-fav-active"),
    btnCopyCli: document.getElementById("btn-copy-cli"),
    btnDownloadJson: document.getElementById("btn-download-json"),
    btnRunAll: document.getElementById("btn-run-all"),
    runBanner: document.getElementById("run-status-banner"),
    kpiGrid: document.getElementById("kpi-grid"),
    chartContainer: document.getElementById("chart-container"),
    kvBody: document.getElementById("kv-table-body"),
    rawPre: document.getElementById("raw-json-pre"),
    outTabs: Array.from(document.querySelectorAll(".out-tab")),
    outPanels: {
      visual: document.getElementById("out-visual"),
      table: document.getElementById("out-table"),
      json: document.getElementById("out-json"),
    },
    pubForm: document.getElementById("publish-form"),
    pubTarget: document.getElementById("pub-target"),
    pubProtocol: document.getElementById("pub-protocol"),
    pubBaud: document.getElementById("pub-baud"),
    pubEndpoint: document.getElementById("pub-endpoint"),
    pubCliPreview: document.getElementById("pub-cli-preview"),
    pubResultPre: document.getElementById("pub-result-pre"),
    btnRefreshPorts: document.getElementById("btn-refresh-ports"),
    livePortsBox: document.getElementById("live-ports-box"),
    portCatalogBox: document.getElementById("port-catalog-box"),
    routeForm: document.getElementById("route-form"),
    rtSource: document.getElementById("rt-source"),
    rtDest: document.getElementById("rt-dest"),
    rtConnType: document.getElementById("rt-conn-type"),
    rtProtocol: document.getElementById("rt-protocol"),
    rtPort: document.getElementById("rt-port"),
    rtId: document.getElementById("rt-id"),
    btnSaveRoute: document.getElementById("btn-save-route"),
    rtCliPreview: document.getElementById("rt-cli-preview"),
    rtResultPre: document.getElementById("rt-result-pre"),
    savedRoutesBody: document.getElementById("saved-routes-body"),
    historyBody: document.getElementById("history-body"),
    btnClearHistory: document.getElementById("btn-clear-history"),
    statModules: document.getElementById("stat-modules"),
    statExamples: document.getElementById("stat-examples"),
    statDrivers: document.getElementById("stat-drivers"),
  };

  async function apiFetch(path, options) {
    const opts = options || {};
    const headers = Object.assign({ Authorization: "Bearer " + AUTH_TOKEN }, opts.headers || {});
    const resp = await fetch(path, Object.assign({}, opts, { headers }));
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.error || "HTTP " + String(resp.status));
    }
    return data;
  }

  function saveFavorites() {
    localStorage.setItem("wirebus_favs", JSON.stringify(Array.from(state.favorites)));
  }

  function switchView(viewName) {
    els.navTabs.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    Object.keys(els.views).forEach((k) => {
      els.views[k].classList.toggle("active", k === viewName);
    });
    if (viewName === "comms" && !state.portsData) {
      loadPortsAndProtocols();
    }
  }

  function switchOutputTab(tabName) {
    els.outTabs.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.out === tabName);
    });
    Object.keys(els.outPanels).forEach((k) => {
      els.outPanels[k].classList.toggle("active", k === tabName);
    });
  }

  function buildFilterChips() {
    const categories = [
      { id: "all", label: "All Items" },
      { id: "favorites", label: "★ Pinned" },
      { id: "module", label: "31 Modules" },
      { id: "example", label: "11 Examples" },
      { id: "driver", label: "5 Vendor Drivers" },
      { id: "renewables", label: "Renewables & Storage" },
      { id: "grid_comms", label: "Grid, SCADA & Protocols" },
      { id: "home_ev", label: "Home, EV & Buildings" },
      { id: "ai_markets", label: "AI, Markets & Resilience" },
    ];
    els.filters.replaceChildren();
    categories.forEach((cat) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-chip" + (state.activeCategory === cat.id ? " active" : "");
      btn.textContent = cat.label;
      btn.addEventListener("click", () => {
        state.activeCategory = cat.id;
        buildFilterChips();
        applyFilters();
      });
      els.filters.appendChild(btn);
    });
  }

  function applyFilters() {
    const q = state.search.trim().toLowerCase();
    state.filtered = state.items.filter((item) => {
      if (state.activeCategory === "favorites" && !state.favorites.has(item.key)) return false;
      if (["module", "example", "driver"].includes(state.activeCategory) && item.kind !== state.activeCategory) return false;
      if (["renewables", "grid_comms", "home_ev", "ai_markets"].includes(state.activeCategory) && item.domain !== state.activeCategory) return false;
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        item.id.toLowerCase().includes(q) ||
        item.subtitle.toLowerCase().includes(q) ||
        (item.upstream_repo || "").toLowerCase().includes(q)
      );
    });
    renderCatalog();
    renderSidebarList();
  }

  function renderCatalog() {
    els.catalogCount.textContent = "Showing " + String(state.filtered.length) + " of " + String(state.items.length) + " runnable WireBus components";
    els.catalogGrid.replaceChildren();
    state.filtered.forEach((item) => {
      const card = document.createElement("article");
      card.className = "card";

      const top = document.createElement("div");
      top.className = "card-top";

      const img = document.createElement("img");
      img.className = "card-logo";
      img.src = item.logo_url;
      img.alt = item.title;
      top.appendChild(img);

      const tw = document.createElement("div");
      tw.className = "card-title-wrap";
      const t = document.createElement("div");
      t.className = "card-title";
      t.textContent = item.title;
      const s = document.createElement("div");
      s.className = "card-sub";
      s.textContent = item.subtitle;
      tw.appendChild(t);
      tw.appendChild(s);
      top.appendChild(tw);
      card.appendChild(top);

      const tags = document.createElement("div");
      tags.className = "card-tags";
      const kindTag = document.createElement("span");
      kindTag.className = "tag " + item.kind;
      kindTag.textContent = item.kind.toUpperCase();
      tags.appendChild(kindTag);

      if (item.logo_source === "inherited_upstream" && item.upstream_repo) {
        const upTag = document.createElement("span");
        upTag.className = "tag inherited";
        upTag.textContent = "Logo: " + item.upstream_repo;
        tags.appendChild(upTag);
      } else {
        const custTag = document.createElement("span");
        custTag.className = "tag";
        custTag.textContent = item.id;
        tags.appendChild(custTag);
      }
      card.appendChild(tags);

      const actions = document.createElement("div");
      actions.className = "card-actions";
      const runBtn = document.createElement("button");
      runBtn.type = "button";
      runBtn.className = "btn-primary-sm";
      runBtn.textContent = "▶ Run in Studio";
      runBtn.addEventListener("click", () => {
        selectItem(item);
        switchView("studio");
        runActiveItem();
      });

      const favBtn = document.createElement("button");
      favBtn.type = "button";
      favBtn.className = "btn-ghost-sm";
      favBtn.textContent = state.favorites.has(item.key) ? "★ Pinned" : "☆ Pin";
      favBtn.addEventListener("click", () => {
        if (state.favorites.has(item.key)) state.favorites.delete(item.key);
        else state.favorites.add(item.key);
        saveFavorites();
        applyFilters();
        updateActiveFavButton();
      });

      actions.appendChild(runBtn);
      actions.appendChild(favBtn);
      card.appendChild(actions);
      els.catalogGrid.appendChild(card);
    });
  }

  function renderSidebarList() {
    els.sidebarCount.textContent = String(state.filtered.length) + " items";
    els.studioList.replaceChildren();
    state.filtered.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "list-item" + (state.activeItem && state.activeItem.key === item.key ? " active" : "");
      const img = document.createElement("img");
      img.src = item.logo_url;
      img.alt = item.title;
      const span = document.createElement("span");
      span.textContent = (item.prefix ? "[" + item.prefix + "] " : "") + item.title;
      btn.appendChild(img);
      btn.appendChild(span);
      btn.addEventListener("click", () => {
        selectItem(item);
        runActiveItem();
      });
      els.studioList.appendChild(btn);
    });
  }

  function updateActiveFavButton() {
    if (!state.activeItem) return;
    els.btnFavActive.textContent = state.favorites.has(state.activeItem.key) ? "★ Pinned" : "☆ Pin";
  }

  function selectItem(item) {
    state.activeItem = item;
    els.activeLogo.src = item.logo_url;
    els.activeTitle.textContent = item.title;
    const repoNote = item.upstream_repo ? " · Inherited Logo: " + item.upstream_repo : "";
    els.activeMeta.textContent = item.kind.toUpperCase() + " · " + item.script + repoNote;
    els.cliCommand.textContent = item.cli_command;
    updateActiveFavButton();
    renderSidebarList();
  }

  function flattenScalars(obj, prefix, out) {
    if (!obj || typeof obj !== "object") return;
    Object.keys(obj).forEach((k) => {
      const val = obj[k];
      const keyName = prefix ? prefix + "." + k : k;
      if (typeof val === "number" && Number.isFinite(val)) {
        out.push({ key: keyName, value: val, raw: val });
      } else if (typeof val === "string" || typeof val === "boolean") {
        out.push({ key: keyName, value: null, raw: val });
      } else if (val && typeof val === "object" && !Array.isArray(val) && out.length < 48) {
        flattenScalars(val, keyName, out);
      }
    });
  }

  function renderVisualMetrics(data) {
    const flat = [];
    flattenScalars(data, "", flat);
    const numeric = flat.filter((f) => f.value !== null).slice(0, 8);

    // 1. KPI Cards
    els.kpiGrid.replaceChildren();
    numeric.slice(0, 6).forEach((m) => {
      const card = document.createElement("div");
      card.className = "kpi-card";
      const lbl = document.createElement("div");
      lbl.className = "kpi-label";
      lbl.textContent = m.key.replace(/_/g, " ");
      const val = document.createElement("div");
      val.className = "kpi-val";
      val.textContent = Math.abs(m.value) >= 1000 ? m.value.toLocaleString(undefined, { maximumFractionDigits: 1 }) : String(Number(m.value.toFixed(3)));
      card.appendChild(lbl);
      card.appendChild(val);
      els.kpiGrid.appendChild(card);
    });

    // 2. Pure DOM-safe SVG Bar Chart
    els.chartContainer.replaceChildren();
    if (numeric.length === 0) {
      const p = document.createElement("p");
      p.className = "muted";
      p.textContent = "This script emitted text/structured status output — switch to Structured Table or Raw JSON to inspect full details.";
      els.chartContainer.appendChild(p);
    } else {
      const maxAbs = Math.max.apply(null, numeric.map((n) => Math.abs(n.value)).concat([1]));
      const rowH = 34;
      const svgH = numeric.length * rowH + 24;
      const svg = document.createElementNS(SVG_NS, "svg");
      svg.setAttribute("viewBox", "0 0 720 " + String(svgH));
      svg.setAttribute("width", "100%");
      svg.setAttribute("height", String(svgH));

      numeric.forEach((m, idx) => {
        const y = 14 + idx * rowH;
        const barW = Math.max(8, Math.round((Math.abs(m.value) / maxAbs) * 370));

        const lbl = document.createElementNS(SVG_NS, "text");
        lbl.setAttribute("x", "6");
        lbl.setAttribute("y", String(y + 16));
        lbl.setAttribute("fill", "#94a3b8");
        lbl.setAttribute("font-size", "12");
        lbl.setAttribute("font-family", "ui-monospace, monospace");
        lbl.textContent = m.key.length > 28 ? m.key.slice(0, 27) + "…" : m.key;
        svg.appendChild(lbl);

        const bg = document.createElementNS(SVG_NS, "rect");
        bg.setAttribute("x", "240");
        bg.setAttribute("y", String(y + 3));
        bg.setAttribute("width", "370");
        bg.setAttribute("height", "18");
        bg.setAttribute("rx", "5");
        bg.setAttribute("fill", "#1e293b");
        svg.appendChild(bg);

        const bar = document.createElementNS(SVG_NS, "rect");
        bar.setAttribute("x", "240");
        bar.setAttribute("y", String(y + 3));
        bar.setAttribute("width", String(barW));
        bar.setAttribute("height", "18");
        bar.setAttribute("rx", "5");
        bar.setAttribute("fill", m.value < 0 ? "#fbbf24" : "#38bdf8");
        svg.appendChild(bar);

        const valTxt = document.createElementNS(SVG_NS, "text");
        valTxt.setAttribute("x", "622");
        valTxt.setAttribute("y", String(y + 16));
        valTxt.setAttribute("fill", "#4ce293");
        valTxt.setAttribute("font-size", "12");
        valTxt.setAttribute("font-weight", "700");
        valTxt.setAttribute("font-family", "ui-monospace, monospace");
        valTxt.textContent = String(Number(m.value.toFixed(2)));
        svg.appendChild(valTxt);
      });
      els.chartContainer.appendChild(svg);
    }

    // 3. Structured Key-Value Table
    els.kvBody.replaceChildren();
    flat.slice(0, 60).forEach((entry) => {
      const tr = document.createElement("tr");
      const tdK = document.createElement("td");
      tdK.textContent = entry.key;
      const tdV = document.createElement("td");
      tdV.textContent = String(entry.raw);
      tr.appendChild(tdK);
      tr.appendChild(tdV);
      els.kvBody.appendChild(tr);
    });
  }

  function recordHistory(item, ok, elapsedMs) {
    state.history.unshift({
      time: new Date().toLocaleTimeString(),
      item,
      ok,
      elapsedMs,
    });
    if (state.history.length > 50) state.history.pop();
    renderHistory();
  }

  function renderHistory() {
    els.historyBody.replaceChildren();
    state.history.forEach((h) => {
      const tr = document.createElement("tr");
      const cols = [h.time, h.item.title, h.item.kind.toUpperCase(), h.ok ? "PASS" : "FAIL", String(h.elapsedMs) + " ms"];
      cols.forEach((txt) => {
        const td = document.createElement("td");
        td.textContent = txt;
        tr.appendChild(td);
      });
      const tdAct = document.createElement("td");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-ghost-sm";
      btn.textContent = "Re-run";
      btn.addEventListener("click", () => {
        selectItem(h.item);
        switchView("studio");
        runActiveItem();
      });
      tdAct.appendChild(btn);
      tr.appendChild(tdAct);
      els.historyBody.appendChild(tr);
    });
  }

  async function runActiveItem() {
    if (!state.activeItem) return;
    const item = state.activeItem;
    els.runBanner.className = "run-banner";
    els.runBanner.textContent = "Executing " + item.title + " ...";
    try {
      const body = item.kind === "module" ? { module: item.id } : { target: item.id, kind: item.kind };
      const res = await apiFetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      state.lastResult = res;
      els.runBanner.className = "run-banner ok";
      els.runBanner.textContent = "Completed " + item.title + " in " + String(res.elapsed_ms) + " ms";
      els.rawPre.textContent = JSON.stringify(res.data, null, 2);
      renderVisualMetrics(res.data);
      recordHistory(item, true, res.elapsed_ms);
    } catch (err) {
      els.runBanner.className = "run-banner err";
      els.runBanner.textContent = "Error: " + String(err.message || err);
      recordHistory(item, false, 0);
    }
  }

  async function runAllBenchmark() {
    const mods = state.items.filter((i) => i.kind === "module");
    switchView("history");
    els.btnRunAll.disabled = true;
    els.btnRunAll.textContent = "Running 0/" + String(mods.length) + "...";
    let done = 0;
    for (const m of mods) {
      try {
        const res = await apiFetch("/api/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ module: m.id }),
        });
        recordHistory(m, true, res.elapsed_ms);
      } catch (_e) {
        recordHistory(m, false, 0);
      }
      done += 1;
      els.btnRunAll.textContent = "Running " + String(done) + "/" + String(mods.length) + "...";
    }
    els.btnRunAll.disabled = false;
    els.btnRunAll.textContent = "▶ Benchmark All " + String(mods.length) + " Modules";
  }

  function updatePublishCliPreview() {
    const tgt = els.pubTarget.value || "27";
    const proto = els.pubProtocol.value || "mqtt";
    const ep = els.pubEndpoint.value.trim() || "dry-run";
    const baud = els.pubBaud.value || "9600";
    els.pubCliPreview.textContent =
      "python3 scripts/wirebus_connect.py send " + tgt + " --protocol " + proto + " --endpoint " + ep + " --baud " + baud;
  }

  async function loadPortsAndProtocols() {
    try {
      const data = await apiFetch("/api/ports");
      state.portsData = data;

      // Populate protocol dropdown
      els.pubProtocol.replaceChildren();
      (data.protocols || []).forEach((p) => {
        const opt = document.createElement("option");
        opt.value = p;
        opt.textContent = p;
        els.pubProtocol.appendChild(opt);
      });

      // Live host interfaces
      els.livePortsBox.replaceChildren();
      const skip = new Set(["catalog", "cli_tools"]);
      Object.keys(data.live_ports || {}).forEach((k) => {
        if (skip.has(k)) return;
        const vals = data.live_ports[k];
        const box = document.createElement("div");
        box.className = "port-chip";
        const st = document.createElement("strong");
        st.textContent = k.replace(/_/g, " ");
        const sp = document.createElement("span");
        sp.textContent = Array.isArray(vals) && vals.length ? vals.join(", ") : "none detected";
        box.appendChild(st);
        box.appendChild(sp);
        els.livePortsBox.appendChild(box);
      });

      // Full 15-port HAL catalog
      els.portCatalogBox.replaceChildren();
      const cat = (data.live_ports && data.live_ports.catalog) || {};
      Object.keys(cat).forEach((grp) => {
        (cat[grp] || []).forEach((entry) => {
          const item = document.createElement("div");
          item.className = "port-cat-item";
          const st = document.createElement("strong");
          st.textContent = entry.port;
          const desc = document.createElement("span");
          desc.className = "muted";
          desc.textContent = "Protocols: " + (entry.protocols || []).slice(0, 6).join(", ");
          item.appendChild(st);
          item.appendChild(desc);
          els.portCatalogBox.appendChild(item);
        });
      });
      updatePublishCliPreview();
      await loadSavedRoutes();
    } catch (err) {
      els.pubResultPre.textContent = "Could not load ports: " + String(err.message || err);
    }
  }

  function updateRouteCliPreview() {
    const src = els.rtSource.value || "01";
    const dst = els.rtDest.value || "27";
    const proto = els.rtProtocol.value || "mqtt";
    const ctype = els.rtConnType.value || "rj45-ethernet";
    const port = els.rtPort.value.trim() || "loopback://tcp";
    els.rtCliPreview.textContent =
      "python3 scripts/wirebus_connect.py link " + src + " " + dst + " --protocol " + proto + " --connection-type " + ctype + " --port " + port;
  }

  async function loadSavedRoutes() {
    try {
      const data = await apiFetch("/api/routes");
      els.rtProtocol.replaceChildren();
      (data.protocols || []).forEach((p) => {
        const opt = document.createElement("option");
        opt.value = p;
        opt.textContent = p;
        els.rtProtocol.appendChild(opt);
      });
      els.rtConnType.replaceChildren();
      (data.connection_types || []).forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        els.rtConnType.appendChild(opt);
      });
      els.savedRoutesBody.replaceChildren();
      (data.routes || []).forEach((r) => {
        const tr = document.createElement("tr");
        [r.id, r.source, r.destination, r.protocol, r.connection_type, r.port_uri].forEach((val) => {
          const td = document.createElement("td");
          td.textContent = String(val || "");
          tr.appendChild(td);
        });
        const tdAct = document.createElement("td");
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn-primary-sm";
        btn.textContent = "▶ Run";
        btn.addEventListener("click", async () => {
          els.rtResultPre.textContent = "Executing saved route " + r.id + " ...";
          try {
            const res = await apiFetch("/api/route-run", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ route_id: r.id }),
            });
            els.rtResultPre.textContent = JSON.stringify(res, null, 2);
          } catch (err) {
            els.rtResultPre.textContent = "Route error: " + String(err.message || err);
          }
        });
        tdAct.appendChild(btn);
        tr.appendChild(tdAct);
        els.savedRoutesBody.appendChild(tr);
      });
      updateRouteCliPreview();
    } catch (err) {
      els.rtResultPre.textContent = "Failed to load saved routes: " + String(err.message || err);
    }
  }

  async function init() {
    // Theme persistence
    const savedTheme = localStorage.getItem("wirebus_theme") || "dark";
    document.documentElement.setAttribute("data-theme", savedTheme);
    els.themeToggle.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("wirebus_theme", next);
    });

    els.navTabs.forEach((b) => b.addEventListener("click", () => switchView(b.dataset.view)));
    els.outTabs.forEach((b) => b.addEventListener("click", () => switchOutputTab(b.dataset.out)));
    els.search.addEventListener("input", (e) => {
      state.search = e.target.value;
      applyFilters();
    });

    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        els.search.focus();
      } else if (e.key === "Escape" && document.activeElement === els.search) {
        els.search.value = "";
        state.search = "";
        applyFilters();
      }
    });

    els.btnRunActive.addEventListener("click", runActiveItem);
    els.btnRunAll.addEventListener("click", runAllBenchmark);
    els.btnFavActive.addEventListener("click", () => {
      if (!state.activeItem) return;
      if (state.favorites.has(state.activeItem.key)) state.favorites.delete(state.activeItem.key);
      else state.favorites.add(state.activeItem.key);
      saveFavorites();
      updateActiveFavButton();
      applyFilters();
    });
    els.btnCopyCli.addEventListener("click", () => {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(els.cliCommand.textContent || "");
        els.btnCopyCli.textContent = "Copied!";
        setTimeout(() => { els.btnCopyCli.textContent = "Copy CLI"; }, 1200);
      }
    });
    els.btnDownloadJson.addEventListener("click", () => {
      if (!state.lastResult) return;
      const blob = new Blob([JSON.stringify(state.lastResult, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = (state.activeItem ? state.activeItem.id : "wirebus") + ".json";
      a.click();
      URL.revokeObjectURL(url);
    });
    els.btnClearHistory.addEventListener("click", () => {
      state.history = [];
      renderHistory();
    });
    els.btnRefreshPorts.addEventListener("click", loadPortsAndProtocols);

    [els.pubTarget, els.pubProtocol, els.pubBaud, els.pubEndpoint].forEach((el) => {
      el.addEventListener("input", updatePublishCliPreview);
      el.addEventListener("change", updatePublishCliPreview);
    });

    els.pubForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      els.pubResultPre.textContent = "Encoding & transmitting...";
      try {
        const res = await apiFetch("/api/publish", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            target: els.pubTarget.value,
            protocol: els.pubProtocol.value,
            endpoint: els.pubEndpoint.value.trim() || "dry-run",
            baudrate: Number(els.pubBaud.value || 9600),
          }),
        });
        els.pubResultPre.textContent = JSON.stringify(res, null, 2);
      } catch (err) {
        els.pubResultPre.textContent = "Transmission error: " + String(err.message || err);
      }
    });

    // Load full catalog
    const catalog = await apiFetch("/api/catalog");
    state.items = catalog.items || [];
    els.statModules.textContent = String(catalog.counts.modules) + " Modules";
    els.statExamples.textContent = String(catalog.counts.examples) + " Examples";
    els.statDrivers.textContent = String(catalog.counts.drivers) + " Vendor Drivers";

    // Populate publish & route target selectors
    [els.pubTarget, els.rtSource, els.rtDest].forEach((sel) => {
      sel.replaceChildren();
      state.items.forEach((it) => {
        const opt = document.createElement("option");
        opt.value = it.bus_target;
        opt.textContent = "[" + it.kind.toUpperCase() + "] " + it.title;
        sel.appendChild(opt);
      });
    });
    if (els.rtDest.options.length > 26) {
      els.rtDest.selectedIndex = 26;
    }

    [els.rtSource, els.rtDest, els.rtConnType, els.rtProtocol, els.rtPort].forEach((el) => {
      el.addEventListener("input", updateRouteCliPreview);
      el.addEventListener("change", updateRouteCliPreview);
    });

    els.routeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      els.rtResultPre.textContent = "Routing live frames between modules/scripts...";
      try {
        const res = await apiFetch("/api/route-run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            source: els.rtSource.value,
            destination: els.rtDest.value,
            protocol: els.rtProtocol.value,
            connection_type: els.rtConnType.value,
            port_uri: els.rtPort.value.trim() || "loopback://tcp",
          }),
        });
        els.rtResultPre.textContent = JSON.stringify(res, null, 2);
      } catch (err) {
        els.rtResultPre.textContent = "Route error: " + String(err.message || err);
      }
    });

    els.btnSaveRoute.addEventListener("click", async () => {
      const rid = els.rtId.value.trim() || (els.rtSource.value + "-to-" + els.rtDest.value + "-" + els.rtProtocol.value);
      try {
        await apiFetch("/api/routes", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            id: rid,
            source: els.rtSource.value,
            destination: els.rtDest.value,
            protocol: els.rtProtocol.value,
            connection_type: els.rtConnType.value,
            port_uri: els.rtPort.value.trim() || "loopback://tcp",
          }),
        });
        els.rtId.value = "";
        await loadSavedRoutes();
      } catch (err) {
        els.rtResultPre.textContent = "Save failed: " + String(err.message || err);
      }
    });

    buildFilterChips();
    applyFilters();
    if (state.items.length > 0) {
      selectItem(state.items[0]);
    }
  }

  init().catch((err) => {
    if (els.catalogCount) els.catalogCount.textContent = "Failed to initialize Studio: " + String(err.message || err);
  });
})();
