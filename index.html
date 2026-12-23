<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SGG游戏情报站</title>
  <style>
    :root {
      --bg: #f6f5f0;
      --surface: #ffffff;
      --surface-subtle: #f0eee8;
      --surface-hover: #eae7df;
      --ink: #141413;
      --ink-secondary: #3e3d3a;
      --muted: #71706b;
      --line: #e4e1d9;
      --line-soft: #eeece6;
      --accent: #0f5c4d;
      --accent-soft: #e7f1ee;
      --accent-border: #c3dcd5;
      --shadow-xs: 0 1px 2px rgba(20, 20, 19, 0.03);
      --shadow-md: 0 10px 26px -10px rgba(20, 20, 19, 0.14);
      --radius-lg: 16px;
      --radius-md: 12px;
      --radius-sm: 8px;
    }

    /* 五大板块低饱和矿物语义色 */
    [data-cat="shooter_mobile"] { --c: #1e4d7b; --c-soft: #edf3f8; --c-border: #c4d7e8; }
    [data-cat="acg_core"]       { --c: #0f5c4d; --c-soft: #edf4f2; --c-border: #c7dfd8; }
    [data-cat="breaking_radar"] { --c: #b8422b; --c-soft: #fbf1ee; --c-border: #ecd1c9; }
    [data-cat="mena_market"]    { --c: #9a631a; --c-soft: #faf3e8; --c-border: #ead5b5; }
    [data-cat="global_market"]  { --c: #5b528c; --c-soft: #f2f1f7; --c-border: #d6d2e7; }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
      padding: 28px 22px 76px;
    }

    .container { max-width: 1320px; margin: 0 auto; }

    /* Masthead Header */
    .topbar {
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      flex-wrap: wrap;
      gap: 18px;
      padding-bottom: 18px;
      margin-bottom: 20px;
      border-bottom: 1px solid var(--line);
    }

    .brand-block { display: flex; flex-direction: column; gap: 6px; }

    .eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.04em;
      color: var(--accent);
    }

    .live-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 0 3px rgba(15, 92, 77, 0.14);
    }

    .topbar h1 {
      font-size: 27px;
      font-weight: 800;
      letter-spacing: -0.025em;
      line-height: 1.2;
      color: var(--ink);
    }

    .subtitle {
      font-size: 13px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }

    .view-switch {
      display: inline-flex;
      background: var(--surface-subtle);
      border: 1px solid var(--line);
      padding: 3px;
      border-radius: 10px;
      gap: 2px;
    }

    .view-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 6px 15px;
      border-radius: 7px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .view-btn:hover { color: var(--ink); }
    .view-btn.active {
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 1px 2px rgba(20, 20, 19, 0.08);
    }

    /* KPI Strip */
    .kpi-row {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 14px;
    }

    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius-md);
      padding: 14px 18px;
      box-shadow: var(--shadow-xs);
      display: flex;
      flex-direction: column;
      gap: 2px;
    }

    .kpi-label { font-size: 12px; color: var(--muted); font-weight: 500; }

    .kpi-value {
      font-size: 26px;
      font-weight: 800;
      letter-spacing: -0.025em;
      font-variant-numeric: tabular-nums;
      color: var(--ink);
      line-height: 1.2;
    }

    .kpi-value.accent { color: var(--accent); }
    .kpi-value.navy { color: #1e4d7b; }

    /* AI Watchlist Strip */
    .watchlist-bar {
      display: none;
      background: #eeece5;
      border: 1px solid var(--line);
      border-radius: var(--radius-md);
      padding: 10px 14px;
      margin-bottom: 18px;
      gap: 9px;
      align-items: center;
      flex-wrap: wrap;
    }

    .watchlist-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-weight: 700;
      color: var(--ink);
      white-space: nowrap;
      margin-right: 4px;
    }

    .watchlist-label::before {
      content: "";
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--accent);
    }

    .watchlist-chips { display: flex; flex-wrap: wrap; gap: 6px; }

    .watch-chip {
      display: inline-flex;
      align-items: baseline;
      gap: 5px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.14s ease;
    }

    .watch-chip:hover { border-color: var(--accent); background: var(--accent-soft); }
    .watch-chip strong { color: var(--ink); font-weight: 600; }
    .watch-chip span { color: var(--muted); font-size: 11px; }

    /* Controls Panel */
    .controls-panel {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius-lg);
      padding: 16px 20px;
      margin-bottom: 18px;
      box-shadow: var(--shadow-xs);
    }

    .date-section {
      padding-bottom: 14px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--line-soft);
    }

    .date-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      font-size: 12px;
      color: var(--muted);
    }

    .btn-ghost {
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--ink-secondary);
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.14s ease;
    }

    .btn-ghost:hover {
      border-color: #bab6aa;
      background: var(--surface-subtle);
      color: var(--ink);
    }

    .btn-ghost.active-toggle {
      background: #fbf1ee;
      border-color: #e4b4a7;
      color: #b8422b;
      font-weight: 700;
    }

    .date-strip {
      display: flex;
      gap: 7px;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: thin;
    }

    .date-strip::-webkit-scrollbar { height: 4px; }
    .date-strip::-webkit-scrollbar-thumb { background: #d4d0c6; border-radius: 999px; }

    .date-card {
      min-width: 68px;
      text-align: center;
      border: 1px solid transparent;
      background: var(--surface-subtle);
      border-radius: 10px;
      padding: 7px 8px;
      cursor: pointer;
      transition: all 0.14s ease;
      flex-shrink: 0;
      font-variant-numeric: tabular-nums;
    }

    .date-card:hover { background: var(--surface-hover); border-color: var(--line); }

    .date-card.active {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      box-shadow: 0 4px 10px -2px rgba(15, 92, 77, 0.35);
    }

    .date-card .weekday { font-size: 10.5px; color: var(--muted); }
    .date-card .day { font-size: 13.5px; font-weight: 700; margin: 1px 0; }
    .date-card .count {
      display: inline-block;
      font-size: 10.5px;
      font-weight: 600;
      color: var(--accent);
      background: rgba(15, 92, 77, 0.09);
      padding: 0 6px;
      border-radius: 999px;
      margin-top: 2px;
    }
    .date-card.empty .count { color: #a19e95; background: transparent; font-weight: 400; }
    .date-card.active .weekday { color: rgba(255, 255, 255, 0.78); }
    .date-card.active .count { background: rgba(255, 255, 255, 0.18); color: #fff; }

    /* Tabs & Search */
    .filter-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--line-soft);
    }

    .cat-tabs { display: flex; flex-wrap: wrap; gap: 6px; }

    .cat-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--ink-secondary);
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.14s ease;
    }

    .cat-pill:hover { border-color: #c2beb3; color: var(--ink); }

    .cat-dot {
      width: 6.5px;
      height: 6.5px;
      border-radius: 50%;
      background: var(--c, var(--muted));
      flex-shrink: 0;
    }

    .cat-pill .tab-num {
      font-size: 11px;
      font-weight: 600;
      color: var(--muted);
      background: var(--surface-subtle);
      padding: 0 6px;
      border-radius: 999px;
      font-variant-numeric: tabular-nums;
    }

    .cat-pill.active {
      background: var(--ink);
      border-color: var(--ink);
      color: #fff;
      font-weight: 600;
    }

    .cat-pill.active .cat-dot { box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.35); }
    .cat-pill.active .tab-num { background: rgba(255, 255, 255, 0.18); color: #fff; }

    .search-box { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; }

    .search-wrap { position: relative; display: flex; align-items: center; }

    .search-icon {
      position: absolute;
      left: 11px;
      width: 14px;
      height: 14px;
      color: #939087;
      pointer-events: none;
    }

    .search-wrap input {
      border: 1px solid var(--line);
      background: var(--bg);
      border-radius: 999px;
      padding: 6px 14px 6px 32px;
      font-size: 13px;
      color: var(--ink);
      width: 215px;
      outline: none;
      transition: all 0.15s ease;
    }

    .search-wrap input::placeholder { color: #9a978e; }
    .search-wrap input:focus {
      background: var(--surface);
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(15, 92, 77, 0.11);
    }

    /* Two-row Game Tag Filters */
    .game-filter-wrap {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding-top: 12px;
    }

    .game-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }

    .game-row-label {
      font-size: 11.5px;
      font-weight: 700;
      color: var(--muted);
      min-width: 56px;
    }

    .game-pill {
      border: 1px solid transparent;
      background: var(--surface-subtle);
      color: var(--ink-secondary);
      padding: 3px 10px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.14s ease;
    }

    .game-pill:hover { background: var(--surface-hover); color: var(--ink); }

    .game-pill.active {
      background: var(--accent-soft);
      border-color: var(--accent-border);
      color: var(--accent);
      font-weight: 600;
    }

    .game-pill.shooter.active {
      background: #edf3f8;
      border-color: #c4d7e8;
      color: #1e4d7b;
    }

    /* Status Bar */
    .status-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
      margin: 6px 2px 16px;
    }

    /* Sections */
    .section { margin-bottom: 34px; }

    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--line);
    }

    .section-title-wrap {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }

    .section-bar {
      width: 4px;
      height: 18px;
      border-radius: 99px;
      background: var(--c, var(--ink));
      flex-shrink: 0;
    }

    .section-title {
      font-size: 17px;
      font-weight: 800;
      letter-spacing: -0.015em;
      color: var(--ink);
    }

    .section-desc { font-size: 12px; color: var(--muted); }

    .section-count {
      font-size: 11.5px;
      font-weight: 700;
      color: var(--c, var(--ink));
      background: var(--c-soft, var(--surface-subtle));
      border: 1px solid var(--c-border, var(--line));
      padding: 2px 10px;
      border-radius: 999px;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    /* Cards */
    .grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-top: 2px solid var(--c, var(--accent));
      border-radius: var(--radius-md);
      padding: 16px 18px 14px;
      display: flex;
      flex-direction: column;
      box-shadow: var(--shadow-xs);
      transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
    }

    .card:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-md);
      border-color: #d0ccc2;
      border-top-color: var(--c, var(--accent));
    }

    .card-meta-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
      margin-bottom: 10px;
    }

    .game-identity { display: flex; flex-direction: column; min-width: 0; }

    .game-cn {
      font-size: 12.5px;
      font-weight: 700;
      color: var(--c, var(--ink));
      line-height: 1.3;
    }

    .game-en {
      font-size: 11px;
      color: var(--muted);
      line-height: 1.25;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .meta-badges {
      display: flex;
      align-items: center;
      gap: 5px;
      flex-shrink: 0;
    }

    .badge-priority {
      font-size: 10.5px;
      font-weight: 700;
      color: #b8422b;
      background: #fbf1ee;
      border: 1px solid #ecd1c9;
      padding: 1px 7px;
      border-radius: 999px;
      white-space: nowrap;
    }

    .badge-region {
      font-size: 10.5px;
      font-weight: 500;
      color: var(--muted);
      background: var(--surface-subtle);
      padding: 2px 8px;
      border-radius: 999px;
      white-space: nowrap;
    }

    .badge-update {
      font-size: 10.5px;
      font-weight: 700;
      color: var(--accent);
      background: var(--accent-soft);
      border: 1px solid var(--accent-border);
      padding: 1px 7px;
      border-radius: 999px;
      white-space: nowrap;
    }

    .card-title {
      font-size: 15.5px;
      font-weight: 700;
      line-height: 1.48;
      color: var(--ink);
      margin-bottom: 9px;
      letter-spacing: -0.01em;
    }

    .card-body {
      display: flex;
      flex-direction: column;
      gap: 11px;
      flex: 1;
      margin-bottom: 14px;
    }

    .card-fact {
      font-size: 13.5px;
      color: var(--ink-secondary);
      line-height: 1.66;
    }

    .insight-box {
      background: var(--c-soft, var(--surface-subtle));
      border-left: 2.5px solid var(--c, var(--accent));
      border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
      padding: 9px 12px;
      font-size: 12.8px;
      line-height: 1.62;
      color: #292826;
    }

    .insight-label {
      font-weight: 700;
      color: var(--c, var(--accent));
      margin-right: 4px;
    }

    .card-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      padding-top: 10px;
      border-top: 1px solid var(--line-soft);
    }

    .source-list { display: flex; flex-wrap: wrap; gap: 6px; }

    .source-link {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      background: var(--bg);
      border: 1px solid var(--line);
      color: var(--ink-secondary);
      text-decoration: none;
      font-size: 11.5px;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 999px;
      transition: all 0.14s ease;
    }

    .source-link:hover { background: var(--ink); border-color: var(--ink); color: #fff; }

    .card-date {
      font-size: 11px;
      color: #939087;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    .empty-strip {
      background: var(--surface);
      border: 1px dashed var(--line);
      border-radius: var(--radius-md);
      padding: 18px 20px;
      font-size: 13px;
      color: var(--muted);
    }

    .empty-main {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius-lg);
      padding: 52px 24px;
      text-align: center;
      color: var(--muted);
      font-size: 14px;
    }

    @media (max-width: 1080px) {
      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }

    @media (max-width: 680px) {
      body { padding: 18px 14px 52px; }
      .grid { grid-template-columns: 1fr; }
      .search-wrap input { width: 100%; }
      .search-box { width: 100%; }
      .search-wrap { flex: 1; }
      .topbar h1 { font-size: 22px; }
    }
  </style>
</head>
<body>
  <div class="container">
    <header class="topbar">
      <div class="brand-block">
        <div class="eyebrow"><span class="live-dot"></span>射击手游 · 头部二游 · 前沿重磅 · 中东出海 · 行业大盘</div>
        <h1>SGG游戏情报站</h1>
        <div class="subtitle" id="subtitle">正在加载最新情报...</div>
      </div>
      <div class="view-switch">
        <button class="view-btn active" data-view="daily">每日视图</button>
        <button class="view-btn" data-view="weekly">周报汇总</button>
        <button class="view-btn" data-view="monthly">月报汇总</button>
      </div>
    </header>

    <section class="kpi-row" id="kpiRow"></section>

    <div class="watchlist-bar" id="watchlistBar">
      <span class="watchlist-label">AI 自动追踪</span>
      <div class="watchlist-chips" id="watchlistChips"></div>
    </div>

    <section class="controls-panel">
      <div class="date-section" id="datePanel">
        <div class="date-header">
          <span>按日期筛选（再次点击当前日期可取消单日筛选）</span>
          <button class="btn-ghost" id="allDatesBtn">查看全部日期</button>
        </div>
        <div class="date-strip" id="dateStrip"></div>
      </div>

      <div class="filter-top">
        <div class="cat-tabs" id="catTabs"></div>
        <div class="search-box">
          <button class="btn-ghost" id="highOnlyBtn">仅看重要</button>
          <div class="search-wrap">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
            <input type="text" id="searchInput" placeholder="搜索游戏、联动、榜单或关键词..." />
          </div>
          <button class="btn-ghost" id="resetBtn">重置</button>
        </div>
      </div>
      <div class="game-filter-wrap" id="gameFilter"></div>
    </section>

    <div class="status-bar">
      <span id="statusText">当前显示 0 条已核实情报</span>
      <span>白话商业简报 · 同事件 14 天内自动去重 · 卡片底部均附原始出处</span>
    </div>

    <main id="contentArea"></main>
  </div>

  <script>
    const SHOOTER_TAGS = [
      { label: "PUBG Mobile", aliases: ["pubg mobile", "绝地求生手游", "ببجي"] },
      { label: "Free Fire", aliases: ["free fire", "فري فاير"] },
      { label: "使命召唤手游", aliases: ["使命召唤手游", "call of duty mobile", "call of duty: mobile", "codm"] },
      { label: "三角洲行动", aliases: ["三角洲行动", "delta force"] },
      { label: "暗区突围", aliases: ["暗区突围", "arena breakout"] },
      { label: "无畏契约手游", aliases: ["无畏契约手游", "valorant mobile"] },
      { label: "和平精英", aliases: ["和平精英", "game for peace"] }
    ];

    const ACG_TAGS = [
      { label: "原神", aliases: ["原神", "genshin"] },
      { label: "崩坏：星穹铁道", aliases: ["星穹铁道", "honkai: star rail", "honkai star rail"] },
      { label: "绝区零", aliases: ["绝区零", "zenless"] },
      { label: "鸣潮", aliases: ["鸣潮", "wuthering waves"] },
      { label: "胜利女神：妮姬", aliases: ["妮姬", "nikke"] },
      { label: "恋与深空", aliases: ["恋与深空", "love and deepspace"] },
      { label: "无限大", aliases: ["无限大", "ananta"] },
      { label: "异环", aliases: ["异环", "neverness to everness"] },
      { label: "明日方舟：终末地", aliases: ["终末地", "endfield"] }
    ];

    const ALL_GAME_TAGS = [...SHOOTER_TAGS, ...ACG_TAGS];

    const SECTIONS = [
      { key: "shooter_mobile", label: "射击手游", title: "射击手游赛道", desc: "头部大版本 / 流水活跃 / 电竞联动 / 中东本地动态" },
      { key: "acg_core",       label: "头部二游", title: "头部二次元与重点新游", desc: "9 款核心产品大版本流水、重磅联动与定档节点" },
      { key: "breaking_radar", label: "前沿重磅", title: "前沿重磅事件", desc: "现象级爆款 / 头部大厂战略级动态" },
      { key: "mena_market",    label: "中东出海", title: "中东与出海动作", desc: "沙特与阿联酋展会政策、阿语本地化与网红营销" },
      { key: "global_market",  label: "行业大盘", title: "行业商业大盘", desc: "榜单收入异动 / 商业化复盘 / 大盘趋势" }
    ];

    let allItems = [];
    let latestDate = null;
    let state = {
      view: "daily",
      date: null,
      category: "all",
      game: "全部",
      highOnly: false,
      keyword: ""
    };

    // 兼容历史数据里的旧分类键
    function normalizeCategory(cat) {
      if (cat === "game_update" || cat === "upcoming_acg") return "acg_core";
      if (SECTIONS.some(s => s.key === cat)) return cat;
      return "global_market";
    }

    function escapeHtml(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function renderInlineMd(text) {
      const safe = escapeHtml(text || "");
      return safe
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
    }

    function splitBilingualName(raw) {
      const str = String(raw || "行业动态").trim();
      const m = str.match(/^(.+?)\s*[（(]([^）)]+)[）)]$/);
      if (m) return { cn: m[1].trim(), en: m[2].trim() };
      return { cn: str, en: "" };
    }

    function renderSummaryBlocks(text) {
      const raw = String(text || "").trim();
      const m = raw.match(/💡\s*(?:\*\*)?洞察(?:\*\*)?\s*[：:]\s*/);
      if (!m) return `<p class="card-fact">${renderInlineMd(raw)}</p>`;
      const idx = m.index;
      const fact = raw.slice(0, idx).trim();
      const insight = raw.slice(idx + m[0].length).trim();
      return `
        ${fact ? `<p class="card-fact">${renderInlineMd(fact)}</p>` : ""}
        <div class="insight-box">
          <span class="insight-label">💡 商业意义</span>${renderInlineMd(insight)}
        </div>
      `;
    }

    function getItemSources(it) {
      if (Array.isArray(it.sources) && it.sources.length > 0) {
        return it.sources.filter(s => s && s.url);
      }
      if (it.url) return [{ name: it.source_name || "查看原文", url: it.url }];
      return [];
    }

    function getWeekday(dateStr) {
      const days = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
      const d = new Date(dateStr + "T00:00:00");
      return isNaN(d) ? "" : days[d.getDay()];
    }

    function getAnchorDate() {
      const today = new Date();
      if (!latestDate) return today;
      const ld = new Date(latestDate + "T00:00:00");
      return ld > today ? ld : today;
    }

    function matchesSelectedGame(item, selectedLabel) {
      if (selectedLabel === "全部") return true;
      const blob = `${item.game || ""} ${item.title || ""} ${item.summary || ""}`.toLowerCase();
      const tagObj = ALL_GAME_TAGS.find(t => t.label === selectedLabel);
      if (tagObj) {
        return tagObj.aliases.some(a => blob.includes(a.toLowerCase()));
      }
      return blob.includes(selectedLabel.toLowerCase());
    }

    function filterItems(ignoreCategory = false) {
      const anchor = getAnchorDate();
      return allItems.filter(it => {
        if (state.view === "daily" && state.date && it.date !== state.date) return false;
        if (state.view === "weekly" && it.date) {
          const diff = (anchor - new Date(it.date + "T00:00:00")) / 86400000;
          if (diff > 7) return false;
        }
        if (state.view === "monthly" && it.date) {
          const diff = (anchor - new Date(it.date + "T00:00:00")) / 86400000;
          if (diff > 30) return false;
        }
        const cat = normalizeCategory(it.category);
        if (!ignoreCategory && state.category !== "all" && cat !== state.category) return false;
        if (state.highOnly && it.priority !== "high") return false;
        if (!matchesSelectedGame(it, state.game)) return false;
        if (state.keyword) {
          const kw = state.keyword.toLowerCase();
          const srcsText = getItemSources(it).map(s => s.name).join(" ");
          const blob = `${it.game || ""} ${it.title || ""} ${it.summary || ""} ${it.region || ""} ${srcsText}`.toLowerCase();
          if (!blob.includes(kw)) return false;
        }
        return true;
      });
    }

    function renderKpis(filteredCount) {
      const latestCount = latestDate ? allItems.filter(i => i.date === latestDate).length : 0;
      const shooterCount = allItems.filter(i => normalizeCategory(i.category) === "shooter_mobile").length;
      document.getElementById("kpiRow").innerHTML = `
        <div class="kpi-card">
          <div class="kpi-label">库内累计情报</div>
          <div class="kpi-value">${allItems.length}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">最新新增（${latestDate ? latestDate.slice(5).replace("-", ".") : "-"}）</div>
          <div class="kpi-value accent">${latestCount}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">射击手游累计</div>
          <div class="kpi-value navy">${shooterCount}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">当前视图显示</div>
          <div class="kpi-value">${filteredCount}</div>
        </div>
      `;
    }

    function renderCatTabs() {
      const pool = filterItems(true);
      const counts = { all: pool.length };
      SECTIONS.forEach(s => {
        counts[s.key] = pool.filter(it => normalizeCategory(it.category) === s.key).length;
      });

      const html = [
        `<button class="cat-pill ${state.category === "all" ? "active" : ""}" data-cat="all">
          全部板块 <span class="tab-num">${counts.all}</span>
        </button>`
      ].concat(SECTIONS.map(s => `
        <button class="cat-pill ${state.category === s.key ? "active" : ""}" data-cat="${s.key}">
          <span class="cat-dot"></span>${s.label} <span class="tab-num">${counts[s.key] || 0}</span>
        </button>
      `)).join("");

      document.getElementById("catTabs").innerHTML = html;
    }

    function renderGameFilter() {
      const box = document.getElementById("gameFilter");
      const shooterRow = SHOOTER_TAGS.map(g =>
        `<button class="game-pill shooter ${state.game === g.label ? "active" : ""}" data-game="${escapeHtml(g.label)}">${escapeHtml(g.label)}</button>`
      ).join("");
      const acgRow = ACG_TAGS.map(g =>
        `<button class="game-pill ${state.game === g.label ? "active" : ""}" data-game="${escapeHtml(g.label)}">${escapeHtml(g.label)}</button>`
      ).join("");

      box.innerHTML = `
        <div class="game-row">
          <span class="game-row-label">射击手游</span>
          <button class="game-pill ${state.game === "全部" ? "active" : ""}" data-game="全部">全部游戏</button>
          ${shooterRow}
        </div>
        <div class="game-row">
          <span class="game-row-label">头部二游</span>
          ${acgRow}
        </div>
      `;
    }

    function renderDateStrip() {
      const strip = document.getElementById("dateStrip");
      const counts = {};
      allItems.forEach(it => {
        if (it.date) counts[it.date] = (counts[it.date] || 0) + 1;
      });

      const dates = Object.keys(counts).sort().reverse();
      const baseDate = dates.length ? new Date(dates[0] + "T00:00:00") : new Date();
      const stripDates = [];
      for (let i = 0; i < 16; i++) {
        const d = new Date(baseDate);
        d.setDate(d.getDate() - i);
        const y = d.getFullYear();
        const m = String(d.getMonth() + 1).padStart(2, "0");
        const day = String(d.getDate()).padStart(2, "0");
        stripDates.push(`${y}-${m}-${day}`);
      }

      strip.innerHTML = stripDates.map(d => {
        const c = counts[d] || 0;
        const shortD = d.slice(5).replace("-", ".");
        const isActive = state.date === d;
        return `
          <div class="date-card ${isActive ? "active" : ""} ${c === 0 ? "empty" : ""}" data-date="${d}">
            <div class="weekday">${getWeekday(d)}</div>
            <div class="day">${shortD}</div>
            <div class="count">${c > 0 ? c + "条" : "·"}</div>
          </div>
        `;
      }).join("");
    }

    function renderContent() {
      renderCatTabs();
      const items = filterItems(false);
      renderKpis(items.length);

      let scopeLabel = "全部日期";
      if (state.view === "daily" && state.date) scopeLabel = state.date;
      else if (state.view === "weekly") scopeLabel = "近 7 天";
      else if (state.view === "monthly") scopeLabel = "近 30 天";

      document.getElementById("statusText").textContent =
        `当前显示 ${items.length} 条情报 · 范围：${scopeLabel}${state.highOnly ? " · 仅看重要" : ""}`;

      const area = document.getElementById("contentArea");
      if (!items.length) {
        area.innerHTML = `
          <div class="empty-main">
            当前筛选下暂无情报记录（可切换「查看全部日期」或重置筛选条件）。
          </div>
        `;
        return;
      }

      const targetSections = state.category === "all"
        ? SECTIONS
        : SECTIONS.filter(s => s.key === state.category);

      area.innerHTML = targetSections.map(sec => {
        const secItems = items
          .filter(it => normalizeCategory(it.category) === sec.key)
          .sort((a, b) => (b.priority === "high" ? 1 : 0) - (a.priority === "high" ? 1 : 0));

        if (state.category === "all" && secItems.length === 0) return "";

        const cardsHtml = secItems.length
          ? `<div class="grid">${secItems.map(it => {
              const nameParts = splitBilingualName(it.game);
              const sources = getItemSources(it);
              const linksHtml = sources.map(s => `
                <a class="source-link" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">
                  ${escapeHtml(s.name || "原文")} ↗
                </a>
              `).join("");
              const priorityBadge = it.priority === "high"
                ? `<span class="badge-priority">重要</span>`
                : "";
              const updateBadge = it.is_update
                ? `<span class="badge-update">↗ 新进展</span>`
                : "";

              return `
                <article class="card" data-cat="${escapeHtml(sec.key)}">
                  <div class="card-meta-top">
                    <div class="game-identity">
                      <span class="game-cn">${escapeHtml(nameParts.cn)}</span>
                      ${nameParts.en ? `<span class="game-en">${escapeHtml(nameParts.en)}</span>` : ""}
                    </div>
                    <div class="meta-badges">
                      ${priorityBadge}
                      ${updateBadge}
                      <span class="badge-region">${escapeHtml(it.region || "全球")}</span>
                    </div>
                  </div>
                  <h3 class="card-title">${escapeHtml(it.title || "")}</h3>
                  <div class="card-body">
                    ${renderSummaryBlocks(it.summary)}
                  </div>
                  <div class="card-footer">
                    <div class="source-list">${linksHtml}</div>
                    <span class="card-date">${escapeHtml(it.date || "")}</span>
                  </div>
                </article>
              `;
            }).join("")}</div>`
          : `<div class="empty-strip">该板块在当前筛选下暂无条目。</div>`;

        return `
          <section class="section" data-cat="${escapeHtml(sec.key)}">
            <div class="section-header">
              <div class="section-title-wrap">
                <span class="section-bar"></span>
                <h2 class="section-title">${sec.title}</h2>
                <span class="section-desc">${sec.desc}</span>
              </div>
              <span class="section-count">${secItems.length} 条</span>
            </div>
            ${cardsHtml}
          </section>
        `;
      }).join("");
    }

    function bindEvents() {
      document.querySelectorAll(".view-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          document.querySelectorAll(".view-btn").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          state.view = btn.dataset.view;
          document.getElementById("datePanel").style.display = state.view === "daily" ? "block" : "none";
          renderContent();
        });
      });

      document.getElementById("dateStrip").addEventListener("click", e => {
        const card = e.target.closest(".date-card");
        if (!card) return;
        const d = card.dataset.date;
        state.date = state.date === d ? null : d;
        renderDateStrip();
        renderContent();
      });

      document.getElementById("allDatesBtn").addEventListener("click", () => {
        state.date = null;
        renderDateStrip();
        renderContent();
      });

      document.getElementById("catTabs").addEventListener("click", e => {
        const btn = e.target.closest(".cat-pill");
        if (!btn) return;
        state.category = btn.dataset.cat;
        renderContent();
      });

      document.getElementById("gameFilter").addEventListener("click", e => {
        const btn = e.target.closest(".game-pill");
        if (!btn) return;
        state.game = btn.dataset.game;
        if (state.game !== "全部") {
          state.date = null;
          renderDateStrip();
        }
        renderGameFilter();
        renderContent();
      });

      document.getElementById("highOnlyBtn").addEventListener("click", e => {
        state.highOnly = !state.highOnly;
        e.target.classList.toggle("active-toggle", state.highOnly);
        renderContent();
      });

      document.getElementById("searchInput").addEventListener("input", e => {
        state.keyword = e.target.value.trim();
        renderContent();
      });

      document.getElementById("watchlistChips").addEventListener("click", e => {
        const chip = e.target.closest(".watch-chip");
        if (!chip) return;
        const kw = chip.dataset.kw;
        state.date = null;
        state.keyword = kw;
        document.getElementById("searchInput").value = kw;
        renderDateStrip();
        renderContent();
      });

      document.getElementById("resetBtn").addEventListener("click", () => {
        state.date = latestDate;
        state.category = "all";
        state.game = "全部";
        state.highOnly = false;
        state.keyword = "";
        document.getElementById("searchInput").value = "";
        document.getElementById("highOnlyBtn").classList.remove("active-toggle");
        renderDateStrip();
        renderGameFilter();
        renderContent();
      });
    }

    async function init() {
      try {
        const resp = await fetch("briefings.json?t=" + Date.now());
        const data = await resp.json();
        allItems = Array.isArray(data.items) ? data.items : [];

        const dates = allItems.map(i => i.date).filter(Boolean).sort().reverse();
        latestDate = dates[0] || null;
        state.date = latestDate;

        document.getElementById("subtitle").textContent =
          `最后更新：${data.updated_at || "-"} · 聚焦射击手游与头部二游 · 14 天跨天去重`;

        if (Array.isArray(data.watchlist) && data.watchlist.length > 0) {
          const bar = document.getElementById("watchlistBar");
          bar.style.display = "flex";
          document.getElementById("watchlistChips").innerHTML = data.watchlist.map(w => {
            const p = splitBilingualName(w);
            return `
              <button class="watch-chip" type="button" data-kw="${escapeHtml(p.cn)}">
                <strong>${escapeHtml(p.cn)}</strong>
                ${p.en ? `<span>${escapeHtml(p.en)}</span>` : ""}
              </button>
            `;
          }).join("");
        }

        renderDateStrip();
        renderGameFilter();
        bindEvents();
        renderContent();
      } catch (err) {
        document.getElementById("subtitle").textContent = "数据加载失败，请稍后刷新重试。";
        console.error(err);
      }
    }

    init();
  </script>
</body>
</html>
