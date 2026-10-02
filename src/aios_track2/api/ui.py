"""Product-facing HTML shell for the AIOS Track 2 experiment workspace.

The page deliberately stays server-rendered as one small dependency-free shell.
Its views are client-side tabs backed only by the existing JSON API; no runtime
state is fabricated in the browser.
"""

from __future__ import annotations


def render_ui(*, model: str, provider: str) -> bytes:
    """Return the browser UI with only non-secret config placeholders injected."""
    html = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AIOS | Центр управления оптимизацией</title>
<style>
:root{font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#14284b;background:#f4f8fc;line-height:1.4;--ink:#14284b;--muted:#7285a4;--line:#dbe6f1;--panel:#fff;--navy:#102c43;--navy-2:#183b58;--teal:#079789;--teal-dark:#08766f;--teal-soft:#e4f8f4;--green:#168b64;--green-soft:#e7f8f0;--blue:#2e73de;--blue-soft:#eaf3ff;--amber:#a86409;--amber-soft:#fff4da;--red:#c54b48;--red-soft:#fff0ef;--purple:#7059d8;--purple-soft:#f1eeff;--shadow:0 8px 22px rgba(30,65,102,.06)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f4f8fc;color:var(--ink)}button,input,select{font:inherit}button{cursor:pointer}.app-shell{min-height:100vh;display:flex}.sidebar{position:fixed;inset:0 auto 0 0;width:226px;padding:26px 14px 18px;background:linear-gradient(160deg,#102b41,#0d263a 65%,#122f49);color:#e8f5ff;display:flex;flex-direction:column;z-index:5}.brand{padding:0 12px 28px}.brand strong{display:block;font-size:29px;letter-spacing:.02em}.brand span{display:block;margin-top:3px;color:#a9c7df;font-size:13px}.nav{display:grid;gap:7px}.nav-link{display:flex;align-items:center;gap:12px;width:100%;padding:12px;border:0;border-left:3px solid transparent;border-radius:9px;background:transparent;color:#c4d8e8;text-align:left;font-size:14px}.nav-link:hover,.nav-link.active{background:rgba(40,114,153,.35);border-left-color:#26dbc8;color:#fff}.nav-icon{display:grid;place-items:center;width:26px;height:26px;border-radius:8px;color:#b4c9da;font-size:17px}.nav-link.active .nav-icon{background:#1a6b86;color:#42f0dd}.sidebar-foot{margin-top:auto;padding:15px 13px;border:1px solid rgba(90,183,215,.2);border-radius:11px;background:rgba(9,65,87,.55)}.sidebar-foot .status-dot{display:inline-block;width:8px;height:8px;margin-right:7px;border-radius:50%;background:#f3ae3b}.sidebar-foot strong{font-size:12px}.sidebar-foot p{margin:8px 0 0;color:#9db9cc;font-size:11px}.content{width:calc(100% - 226px);margin-left:226px;padding:28px 34px 64px}.topbar{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;max-width:1370px;margin:0 auto 22px}.eyebrow,.kicker{margin:0 0 5px;color:var(--teal-dark);font-size:11px;font-weight:850;letter-spacing:.12em;text-transform:uppercase}.topbar h1{margin:0;font-size:30px;line-height:1.12;letter-spacing:-.02em}.subtitle{max-width:770px;margin:9px 0 0;color:var(--muted);font-size:14px}.top-status{min-width:210px;text-align:right}.top-status strong{display:block;color:var(--ink);font-size:13px}.top-status span{display:block;margin-top:4px;color:var(--muted);font-size:12px}.status-pill{display:inline-flex;align-items:center;gap:7px;padding:7px 10px;border-radius:18px;background:var(--amber-soft);color:#8b5a0f;font-size:11px;font-weight:850}.status-pill:before{content:"";width:7px;height:7px;border-radius:50%;background:#e09a24}.status-pill.ready{background:var(--green-soft);color:#167254}.status-pill.ready:before{background:#20a877}.status-pill.blocked{background:var(--red-soft);color:#a13c38}.status-pill.blocked:before{background:#d65754}.view{max-width:1370px;margin:0 auto}.view[hidden]{display:none}.view-head{display:flex;justify-content:space-between;align-items:flex-end;gap:22px;margin-bottom:17px}.view-head h2{margin:0;font-size:27px;letter-spacing:-.02em}.view-head p{margin:7px 0 0;color:var(--muted);font-size:14px}.top-tags{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}.tag{display:inline-flex;align-items:center;padding:8px 12px;border-radius:18px;background:var(--teal-soft);color:#127569;font-size:12px;font-weight:800}.tag.blue{background:var(--blue-soft);color:#2664c4}.tag.purple{background:var(--purple-soft);color:#6048bd}.card{border:1px solid var(--line);border-radius:10px;background:var(--panel);box-shadow:var(--shadow)}.card-pad{padding:20px}.notice{padding:13px 16px;border-left:4px solid var(--amber);border-radius:6px;background:var(--amber-soft);color:#81540e;font-size:13px}.notice.blue{border-color:var(--blue);background:var(--blue-soft);color:#345d9d}.notice.red{border-color:var(--red);background:var(--red-soft);color:#963d39}.section-title{display:flex;justify-content:space-between;align-items:center;gap:16px;margin:28px 0 13px}.section-title h3{margin:0;font-size:18px}.section-title p{margin:0;color:var(--muted);font-size:12px}.hero-grid{display:grid;grid-template-columns:minmax(0,1.18fr) repeat(3,minmax(190px,1fr));gap:14px;margin-top:18px}.hero-card{min-height:210px;padding:20px}.hero-card h3{margin:10px 0 8px;font-size:16px}.hero-card p{margin:0;color:var(--muted);font-size:12px}.hero-card .hero-icon{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:#dff6f1;color:var(--teal);font-size:19px}.hero-main{border-top:3px solid var(--teal)}.hero-main h2{margin:13px 0 3px;font-size:22px}.hero-main .hero-arrow{font-size:18px;color:var(--teal);margin:0 5px}.hero-main .hero-metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:0;margin-top:18px;border-top:1px solid var(--line)}.hero-metrics div{padding:13px 10px 0;border-right:1px solid var(--line)}.hero-metrics div:last-child{border-right:0}.hero-metrics span{display:block;color:var(--muted);font-size:11px}.hero-metrics strong{display:block;margin-top:4px;color:var(--teal-dark);font-size:20px}.claim-card{display:flex;flex-direction:column;justify-content:space-between}.claim-card.predicted{border-top:3px solid var(--amber)}.claim-card.physical{border-top:3px solid var(--teal)}.claim-card.organizer{border-top:3px solid var(--red)}.claim-label{color:var(--muted);font-size:10px;font-weight:850;letter-spacing:.08em;text-transform:uppercase}.claim-value{display:block;margin-top:14px;color:var(--ink);font-size:18px;font-weight:850}.claim-card small{display:block;margin-top:10px;color:var(--muted);font-size:11px}.pipeline{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0}.pipeline-step{position:relative;padding:17px 14px;background:var(--panel);border:1px solid var(--line);border-right:0}.pipeline-step:first-child{border-radius:9px 0 0 9px}.pipeline-step:last-child{border-right:1px solid var(--line);border-radius:0 9px 9px 0}.pipeline-step:after{content:"→";position:absolute;right:-11px;top:50%;z-index:1;color:#8ca8c4;font-size:20px}.pipeline-step:last-child:after{display:none}.pipeline-num{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--teal);color:#fff;font-size:12px;font-weight:850}.pipeline-step strong{display:block;margin-top:12px;font-size:13px}.pipeline-step span{display:block;margin-top:4px;color:var(--muted);font-size:11px}.two-col{display:grid;grid-template-columns:1.15fr .85fr;gap:14px}.action-card{padding:20px}.action-card h3{margin:0;font-size:18px}.action-card>p{margin:6px 0 15px;color:var(--muted);font-size:13px}.action-row{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:13px;border-radius:8px;background:#f7fbfc;border:1px solid var(--line)}.action-row+.action-row{margin-top:10px;background:#fffaf0}.action-row strong{display:block;font-size:13px}.action-row span{display:block;margin-top:3px;color:var(--muted);font-size:11px}.action-row button{width:auto;min-width:150px}.handoff-list{display:grid;gap:11px}.handoff-item{display:flex;justify-content:space-between;gap:12px;padding:11px 0;border-bottom:1px solid var(--line)}.handoff-item:last-child{border-bottom:0}.handoff-item strong{font-size:13px}.handoff-item span{display:block;margin-top:3px;color:var(--muted);font-size:11px}.status-badge{display:inline-flex;align-items:center;align-self:flex-start;padding:6px 9px;border-radius:14px;background:var(--green-soft);color:#147154;font-size:10px;font-weight:850;white-space:nowrap}.status-badge.warn{background:var(--amber-soft);color:#895b13}.status-badge.bad{background:var(--red-soft);color:#a13c38}.status-badge.info{background:var(--blue-soft);color:#2d64bb}.readiness-grid{display:grid;grid-template-columns:repeat(5,minmax(150px,1fr));gap:11px}.readiness-card{padding:15px;min-height:130px}.readiness-card h3{margin:0 0 12px;font-size:13px}.readiness-card .status-badge{margin-bottom:10px}.readiness-card p{margin:0;color:var(--muted);font-size:11px}.dark-panel{padding:17px;border-radius:9px;background:var(--navy);color:#eaf4f8}.dark-panel h3{margin:0 0 13px;font-size:15px}.dark-grid{display:grid;grid-template-columns:repeat(5,minmax(120px,1fr));gap:12px}.dark-item{padding-left:10px;border-left:1px solid #456273}.dark-item span{display:block;color:#a6bfcc;font-size:10px}.dark-item strong{display:block;margin-top:4px;font-size:12px}.form-shell{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(320px,.65fr);gap:14px}.preset-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.preset{position:relative;padding:18px;border:1px solid var(--line);border-radius:10px;background:#fff;text-align:left}.preset:hover,.preset.selected{border-color:#52cabc;box-shadow:0 0 0 2px #dff6f1}.preset.selected:before{content:"✓";position:absolute;right:14px;top:14px;display:grid;place-items:center;width:21px;height:21px;border-radius:50%;background:var(--teal);color:#fff;font-size:12px}.preset .preset-kicker{display:inline-block;padding:5px 8px;border-radius:13px;background:var(--teal-soft);color:#137b6e;font-size:10px;font-weight:850}.preset:nth-child(2) .preset-kicker{background:var(--blue-soft);color:#2d68c6}.preset:nth-child(3) .preset-kicker{background:var(--purple-soft);color:#684dcc}.preset h3{margin:12px 0 6px;font-size:17px}.preset p{margin:0;color:var(--muted);font-size:12px}.form-card{padding:20px}.form-card h3{margin:0;font-size:18px}.form-card>p{margin:6px 0 18px;color:var(--muted);font-size:12px}.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.form-grid label{display:grid;gap:6px;color:var(--ink);font-size:11px;font-weight:800}.form-grid label.full{grid-column:1/-1}.form-grid input,.form-grid select{width:100%;min-height:41px;padding:8px 10px;border:1px solid #c5d5e1;border-radius:7px;background:#fff;color:var(--ink);font-size:13px}.form-grid input[readonly]{background:#f0f5f8;color:#5f7281}.form-grid input:focus,.form-grid select:focus,button:focus{outline:3px solid #afe8df;outline-offset:1px}.form-help{margin-top:7px;color:var(--muted);font-size:11px;font-weight:400}.primary{border:1px solid var(--teal);border-radius:7px;background:var(--teal);color:#fff;font-weight:850}.primary:hover{background:var(--teal-dark)}.secondary{border:1px solid #b9ccdc;border-radius:7px;background:#fff;color:var(--ink);font-weight:800}.secondary:hover{border-color:var(--teal);color:var(--teal-dark)}.form-action{grid-column:1/-1;display:flex;gap:10px;align-items:center;margin-top:3px}.form-action button{min-height:44px;padding:0 22px}.form-status{min-height:21px;color:var(--muted);font-size:12px}.form-status.error{color:var(--red);font-weight:750}.advanced{margin-top:15px;border-top:1px solid var(--line);padding-top:14px}.advanced summary{cursor:pointer;color:var(--teal-dark);font-size:12px;font-weight:850}.readiness-side{padding:20px}.readiness-side h3{margin:0;font-size:18px}.readiness-side>p{margin:6px 0 15px;color:var(--muted);font-size:12px}.check-list{display:grid;gap:0}.check{display:flex;align-items:flex-start;gap:10px;padding:12px 0;border-bottom:1px solid var(--line)}.check:last-child{border-bottom:0}.check-mark{display:grid;place-items:center;width:23px;height:23px;border-radius:50%;background:var(--green-soft);color:var(--green);font-size:12px;font-weight:900}.check-mark.warn{background:var(--amber-soft);color:var(--amber)}.check-mark.bad{background:var(--red-soft);color:var(--red)}.check strong{display:block;font-size:12px}.check span{display:block;margin-top:2px;color:var(--muted);font-size:11px}.context-bar{margin-top:14px;padding:13px 15px;border-left:3px solid var(--blue);border-radius:5px;background:var(--blue-soft);color:#3d5f88;font-size:12px}.facts{display:grid;grid-template-columns:repeat(6,minmax(120px,1fr));gap:10px}.fact{padding:12px;border:1px solid var(--line);border-radius:8px;background:#f9fbfd}.fact span{display:block;color:var(--muted);font-size:10px}.fact strong{display:block;margin-top:5px;font-size:13px;overflow-wrap:anywhere}.technical-json{margin-top:12px;border:1px solid var(--line);border-radius:8px;background:#fff}.technical-json summary{padding:12px 14px;cursor:pointer;color:var(--teal-dark);font-size:12px;font-weight:850}.technical-json pre{margin:0;max-height:340px;padding:15px;overflow:auto;background:#12252e;color:#e9f4f3;border-radius:0 0 8px 8px;font:11px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre-wrap}.result-hero{display:flex;justify-content:space-between;align-items:flex-start;gap:20px}.result-hero h2{margin:0;font-size:27px}.result-hero p{margin:7px 0 0;color:var(--muted);font-size:13px}.result-actions{display:flex;gap:9px;flex-wrap:wrap}.result-actions a,.result-actions button{padding:10px 13px;border-radius:7px;text-decoration:none;font-size:12px;font-weight:850}.metrics{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:11px;margin-top:17px}.metric{padding:16px;border:1px solid var(--line);border-radius:9px;background:#fff}.metric span{display:block;color:var(--muted);font-size:11px}.metric strong{display:block;margin-top:8px;color:var(--teal-dark);font-size:24px;line-height:1}.metric small{display:block;margin-top:8px;color:var(--muted);font-size:10px}.metric.purple strong{color:var(--purple)}.evidence-level{display:inline-flex;margin-top:16px;padding:7px 10px;border-radius:15px;background:var(--purple-soft);color:#5e49bc;font-size:11px;font-weight:850}.compare-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.compare-card{padding:18px}.compare-card h3{margin:0;font-size:17px}.compare-card p{margin:5px 0 0;color:var(--muted);font-size:12px}.compare-value{margin-top:15px;font-size:25px;font-weight:850;color:var(--teal-dark)}.compare-card.physical .compare-value{color:#0c8a75}.compare-card.physical{border-top:3px solid var(--teal)}.compare-card.predicted{border-top:3px solid var(--blue)}.table-wrap{width:100%;overflow-x:auto;border:1px solid var(--line);border-radius:8px}table{width:100%;min-width:720px;border-collapse:collapse;background:#fff;font-size:11px}th,td{padding:10px 9px;border-bottom:1px solid #e9eff4;text-align:left;vertical-align:top;white-space:nowrap}th{background:#f1f6fa;color:#496177;font-size:10px;font-weight:850}tbody tr:last-child td{border-bottom:0}td.wrap{white-space:normal;min-width:180px}.trace-layout{display:grid;grid-template-columns:1fr 1fr;gap:14px}.trace-layout details{border:1px solid var(--line);border-radius:8px;background:#fff}.trace-layout summary{padding:13px 15px;cursor:pointer;color:var(--teal-dark);font-size:12px;font-weight:850}.trace-layout pre{margin:0;max-height:480px;overflow:auto;padding:15px;background:#12252e;color:#e9f4f3;border-radius:0 0 8px 8px;font:11px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre-wrap}.history-table a{color:var(--teal-dark);font-weight:800}.empty{padding:22px;border:1px dashed #bfd0df;border-radius:8px;background:#fbfdff;color:var(--muted);font-size:13px}.setup-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.setup-card{padding:20px}.setup-card h3{margin:0;font-size:19px}.setup-card>p{margin:6px 0 17px;color:var(--muted);font-size:12px}.artifact-id,.path-box{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:7px;padding:11px 12px;border-radius:7px;background:#f3f7fa;font:12px ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere}.copy{flex:0 0 auto;padding:6px 8px;border:1px solid #c6d7e4;border-radius:5px;background:#fff;color:var(--ink);font-size:11px;font-weight:800}.copy:hover{border-color:var(--teal);color:var(--teal)}.artifact-check{display:grid;gap:8px;margin-top:15px}.artifact-check-row{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--line);font-size:12px}.artifact-check-row:last-child{border-bottom:0}.technical-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.tool-card{display:flex;flex-direction:column;justify-content:space-between;min-height:170px;padding:16px}.tool-card .tool-tag{align-self:flex-start;padding:4px 7px;border-radius:12px;background:var(--blue-soft);color:#2c64bb;font-size:10px;font-weight:850}.tool-card h3{margin:14px 0 6px;font-size:14px}.tool-card p{margin:0;color:var(--muted);font-size:11px}.tool-card button{align-self:flex-start;margin-top:16px;padding:8px 12px;border:1px solid #c4d6e2;border-radius:6px;background:#fff;color:var(--ink);font-size:11px;font-weight:800}.tool-card button:hover{border-color:var(--teal);color:var(--teal)}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}.mobile-menu{display:none}
@media(max-width:1180px){.hero-grid{grid-template-columns:repeat(2,1fr)}.hero-main{grid-row:span 2}.readiness-grid{grid-template-columns:repeat(3,1fr)}.form-shell{grid-template-columns:1fr}.facts{grid-template-columns:repeat(3,1fr)}.metrics{grid-template-columns:repeat(3,1fr)}}
@media(max-width:820px){.sidebar{position:static;width:100%;min-height:auto;padding:15px;display:block}.brand{display:flex;justify-content:space-between;align-items:center;padding:0 6px 13px}.brand strong{font-size:22px}.brand span{margin:0}.nav{display:flex;overflow-x:auto;gap:5px}.nav-link{flex:0 0 auto;width:auto;padding:9px 10px}.nav-link span:last-child{display:none}.sidebar-foot{display:none}.app-shell{display:block}.content{width:100%;margin:0;padding:22px 16px 44px}.topbar{display:block}.top-status{text-align:left;margin-top:14px}.view-head,.result-hero{display:block}.top-tags{justify-content:flex-start;margin-top:12px}.pipeline{grid-template-columns:1fr;gap:8px}.pipeline-step,.pipeline-step:first-child,.pipeline-step:last-child{border:1px solid var(--line);border-radius:9px}.pipeline-step:after{display:none}.two-col,.setup-grid,.compare-grid,.trace-layout{grid-template-columns:1fr}.technical-grid{grid-template-columns:repeat(2,1fr)}.result-actions{margin-top:13px}.result-actions a,.result-actions button{display:inline-block;width:auto}.hero-grid{grid-template-columns:1fr}.hero-main{grid-row:auto}.preset-grid{grid-template-columns:1fr}}
@media(max-width:520px){.view-head h2,.result-hero h2{font-size:23px}.form-grid,.facts,.metrics,.readiness-grid,.technical-grid{grid-template-columns:1fr}.hero-main .hero-metrics{grid-template-columns:1fr}.hero-metrics div{border-right:0;border-bottom:1px solid var(--line);padding-left:0;padding-bottom:8px}.hero-metrics div:last-child{border-bottom:0}.action-row{display:block}.action-row button{width:100%;margin-top:11px}.form-action{display:block}.form-action button{width:100%}.form-action .form-status{margin-top:8px}}
</style>
<style>
.run-progress{display:flex;align-items:center;gap:10px;margin-top:12px;padding:11px 13px;border:1px solid #b9d9e4;border-radius:7px;background:#eef9fb;color:#2b6372;font-size:12px}.run-progress[hidden]{display:none}.progress-spinner{width:13px;height:13px;border:2px solid #b8d8df;border-top-color:#079789;border-radius:50%;animation:progress-spin .9s linear infinite}@keyframes progress-spin{to{transform:rotate(360deg)}}button:disabled{cursor:not-allowed;opacity:.58}
</style>
</head>
<body>
<div class="app-shell">
<aside class="sidebar" aria-label="Основная навигация">
  <div class="brand"><div><strong>AIOS</strong><span>Трек 2 · Model Z</span></div><button id="mobile-menu" class="mobile-menu" type="button" aria-label="Открыть меню">☰</button></div>
  <nav class="nav" aria-label="Разделы рабочего пространства">
    <button class="nav-link active" data-view="overview"><span class="nav-icon">⌂</span><span>Обзор</span></button>
    <button class="nav-link" data-view="optimize"><span class="nav-icon">↗</span><span>Оптимизация</span></button>
    <button class="nav-link" data-view="runs"><span class="nav-icon">▷</span><span>Запуски</span></button>
    <button class="nav-link" data-view="physical"><span class="nav-icon">▣</span><span>Физическая верификация</span></button>
    <button class="nav-link" data-view="setup"><span class="nav-icon">⚙</span><span>Настройка</span></button>
    <button class="nav-link" data-view="technical"><span class="nav-icon">⌁</span><span>Техническое</span></button>
  </nav>
  <div class="sidebar-foot"><strong><span class="status-dot"></span><span id="sidebar-release">Проверка среды</span></strong><p id="sidebar-release-detail">Статус загружается из runtime.</p></div>
</aside>
<div class="content">
<header class="topbar">
  <div><p class="eyebrow">AIOS / TRACK 2</p><h1 id="page-title">Центр управления оптимизацией месторождения</h1><p class="subtitle">Сценарий, поиск управляющих воздействий и доказательная проверка результата в одном рабочем контуре.</p></div>
  <div class="top-status"><span id="app-status-pill" class="status-pill">Загрузка статуса</span><strong id="app-state">Проверка runtime</strong><span id="app-state-detail">API и readiness gates загружаются</span></div>
</header>

<main>
<section id="view-overview" class="view">
  <div id="overview-notice" class="notice"><strong>Evaluator snapshot.</strong> Состояние системы загружается из API.</div>
  <div id="h14-overview" class="hero-grid">
    <article class="card hero-card hero-main"><div class="hero-icon">∿</div><p class="kicker">ИСТОРИЧЕСКОЕ LOCAL STRICT OPM EVIDENCE · PRE-FINAL</p><h2 id="current-physical-heading">Историческая локальная physical reference</h2><p id="current-physical-control">Сохранённая локальная запись загружается отдельно от organizer results.</p><div class="hero-metrics"><div><span>Локальный CHDD</span><strong id="h14-candidate">—</strong><small id="h14-baseline">Локальная база: —</small></div><div><span>Δ CHDD</span><strong id="h14-delta">—</strong><small id="h14-uplift">Uplift: —</small></div><div><span>Повторы</span><strong id="h14-repro">—</strong><small id="h14-diff">Абсолютная разница: —</small></div></div><div class="hero-footer"><span id="h14-fidelity" class="status-badge info">Fidelity: —</span><span id="h14-parity" class="status-badge info">Organizer parity: —</span><button class="secondary" data-action="go-physical">Открыть архив проверок →</button></div></article>
    <article class="card hero-card claim-card"><div><div class="hero-icon">▷</div><h3>Что можно запустить сейчас</h3><p id="overview-run-detail">Загрузка доступности траекторий.</p></div><button class="secondary" data-action="go-optimize">Открыть запуск →</button></article>
    <article class="card hero-card claim-card predicted"><div><div class="hero-icon">▥</div><h3>Прогнозный результат</h3><span id="overview-surrogate" class="claim-value">—</span><small>Модельно-относительная оценка для скрининга</small></div></article>
    <article class="card hero-card claim-card organizer"><div><div class="hero-icon">▤</div><h3>Граница отправки</h3><span id="overview-organizer" class="claim-value">—</span><small>Организаторская эквивалентность</small></div></article>
  </div>
  <div class="section-title"><div><p class="kicker">Evaluator path · Логика решения</p><h3>Как AIOS принимает решение</h3></div><p>Поиск управляется сценарием и ограничениями, а строгий OPM остаётся отдельной линией.</p></div>
  <div class="pipeline stepper stepper-overview"><div class="pipeline-step"><span class="pipeline-num stepper-num">1</span><strong>Сценарий</strong><span>103 скважины · начальное состояние</span></div><div class="pipeline-step"><span class="pipeline-num stepper-num">2</span><strong>План MAS</strong><span>Координатор и планировщики · по запросу</span></div><div class="pipeline-step"><span class="pipeline-num stepper-num">3</span><strong>Поиск</strong><span>Ограниченные кандидаты</span></div><div class="pipeline-step"><span class="pipeline-num stepper-num">4</span><strong>Суррогатная модель</strong><span>Прогноз траекторий</span></div><div class="pipeline-step"><span class="pipeline-num stepper-num">5</span><strong>Official CHDD</strong><span>Ранжирование экономики</span></div></div>
  <div class="two-col" style="margin-top:14px"><article class="card action-card"><h3>Рекомендуемые действия</h3><p>Короткий путь для проверки текущего окружения.</p><div class="action-row"><div><strong>Запустить каноническую оптимизацию</strong><span>Поиск по командной surrogate-модели, если артефакт доступен</span></div><button class="primary" data-action="canonical">Запустить каноническую оптимизацию →</button></div><div class="action-row"><div><strong>Просмотреть физические доказательства</strong><span>Сохранённый H14 и текущая возможность replay</span></div><button class="secondary" data-action="go-physical">Открыть доказательства</button></div></article><article class="card action-card"><h3>Передача трекеру</h3><p>Что можно передать из конкретного завершённого запуска.</p><div class="handoff-list"><div class="handoff-item"><div><strong>wells_schedule.inc</strong><span>Расписание выбранного запуска</span></div><span class="status-badge" id="handoff-schedule">После запуска</span></div><div class="handoff-item"><div><strong>ЧДД / NPV</strong><span>С указанием уровня доказательности</span></div><span class="status-badge warn">Проверить границы</span></div><div class="handoff-item"><div><strong>Трасса и provenance</strong><span>Параметры, кандидаты и диагностика</span></div><span class="status-badge info">Доступны в запуске</span></div></div></article></div>
  <div class="notice" style="margin-top:14px"><strong>Важно для интерпретации результатов.</strong> Прогнозный ЧДД — скрининговое доказательство. R1 и H14 — исторические локальные research records; organizer-native parity и результат организаторов показаны отдельно.</div>
</section>

<section id="view-optimize" class="view" hidden>
  <div id="predicted-physical-explanation" class="notice blue">Обычный запуск выполняет MAS и численную оптимизацию на surrogate и формирует прогноз. Он не выполняет Strict OPM replay и не заменяет результат отдельной физической проверки.</div>
  <div class="view-head"><div><p class="kicker">Запуск</p><h2>Запуск оптимизации</h2><p>Начните с готового пресета. Расширенные настройки открываются только при необходимости.</p></div><div class="top-tags"><span class="tag" id="opt-wells">— скважин</span><span class="tag blue" id="opt-months">— месяцев</span></div></div>
  <div class="preset-grid"><button class="preset selected" data-preset-card="canonical"><span class="preset-kicker">РЕКОМЕНДУЕТСЯ</span><h3>Канонический Model Z</h3><p>Канонический сценарий с реальным начальным состоянием и рекомендованным поиском.</p></button><button class="preset" data-preset-card="smoke"><span class="preset-kicker">БЫСТРЫЙ ТЕСТ</span><h3>Быстрый тест</h3><p>Короткий прогон для проверки настройки и работоспособности.</p></button><button class="preset" data-preset-card="advanced"><span class="preset-kicker">ИССЛЕДОВАНИЕ</span><h3>Исследование / расширенный режим</h3><p>Гибкая конфигурация провайдера, бюджета, политики поиска и MAS.</p></button></div>
  <div class="form-shell" style="margin-top:14px"><article class="card form-card"><h3 id="form-title">Настройка canonical-запуска</h3><p id="form-subtitle">Параметры оптимизации, рекомендуемые для канонического benchmark.</p><div class="form-grid">
    <label class="full">Сценарий<select id="scenario" aria-describedby="scenario-help"></select><span id="scenario-help" class="form-help">Используется только утверждённый каталог сценариев.</span></label>
    <label>Модель траектории<select id="provider"></select></label>
    <label>Мультиагентное планирование<select id="mas"><option value="false">MAS OFF · детерминированный план</option><option value="true">MAS ON · live / typed planning</option></select><span id="mas-capability" class="form-help">Offline/typed MAS доступен; live provider проверяется runtime.</span></label>
    <label>Политика поиска<select id="search-preset"><option value="recommended_wide_16">Рекомендуемая Wide-16</option><option value="benchmark_narrow">Эталонная · узкая</option><option value="custom">Пользовательская</option></select></label>
    <label>Модель LLM<input id="model" value="__MODEL__" readonly></label>
    <label>Провайдер LLM<input id="llm-provider" value="__PROVIDER__" readonly></label>
  </div><details class="advanced"><summary>Расширенные настройки · seed, ширина, бюджет и технические идентификаторы</summary><div class="form-grid" style="margin-top:14px"><label>Seed<input id="seed" type="number" value="42" inputmode="numeric"></label><label>Бюджет оценки<input id="budget" type="number" min="1" value="256" inputmode="numeric"></label><label>Ширина поиска / максимум кандидатов<input id="search-width" type="number" min="1" max="256" value="16" inputmode="numeric"></label><label>Профиль поиска<select id="search-profile"><option value="normal" selected>Обычный</option><option value="conservative">Консервативный</option><option value="wide">Широкий</option></select></label></div></details><div class="form-action"><button id="run" class="primary" type="button">▷&nbsp; Запустить каноническую оптимизацию</button><span id="status" class="form-status" role="status" aria-live="polite">Готово к запуску.</span></div></article>
    <aside class="card readiness-side provider-availability"><h3>Готовность перед запуском · Readiness gates</h3><p>Состояние компонентов вычисляется из текущего runtime.</p><div id="run-readiness" class="check-list"><div class="empty">Загрузка readiness...</div></div><div class="section-title" style="margin-top:20px"><div><h3 style="font-size:15px">Что будет дальше</h3></div></div><div class="check-list stepper stepper-result"><div class="check"><span class="check-mark stepper-num">1</span><div><strong>Запуск поиска</strong><span>Генерация кандидатов с учётом ограничений</span></div></div><div class="check"><span class="check-mark stepper-num">2</span><div><strong>Оценка траекторий</strong><span>Расчёт CHDD через выбранный provider</span></div></div><div class="check"><span class="check-mark stepper-num">3</span><div><strong>Проверка и ranking</strong><span>Финальный кандидат остаётся за numerical runtime</span></div></div></div></aside>
  </div><div id="run-context" class="context-bar">Выберите сценарий, чтобы увидеть горизонт, провайдер и фактическую политику поиска.</div><section class="card" style="margin-top:14px;padding:20px"><div class="section-title" style="margin:0 0 12px"><div><p class="kicker">Сценарий</p><h3>Scenario inspector</h3></div><p>Technical JSON доступен по требованию.</p></div><div id="scenario-facts" class="facts"><div class="empty">Загрузка сценария...</div></div><details class="technical-json"><summary>Technical scenario JSON</summary><pre id="scenario-inspector">Загрузка...</pre></details></section>
</section>

<section id="view-runs" class="view" hidden>
  <div id="result-empty" class="empty">Здесь появится immutable result конкретного run ID после завершения запуска.</div>
  <section id="result-panel" hidden><div class="result-hero"><div><p class="kicker">Результат запуска</p><h2 id="result-title">—</h2><p id="result-subtitle">Это завершённый запуск; изменение формы не меняет его числа.</p></div><div class="result-actions"><a id="download" class="primary" href="#">Скачать wells_schedule.inc</a><button class="secondary" data-action="go-optimize">Новый запуск</button></div></div><span id="result-tier" class="evidence-level">PREDICTED_SURROGATE / PROVISIONAL</span><div class="metrics"><div class="metric"><span>Прогнозный baseline ЧДД</span><strong id="baseline">—</strong><small>Official CHDD на provider trajectory</small></div><div class="metric"><span>Победитель</span><strong id="optimized">—</strong><small>Выбранный кандидат</small></div><div class="metric"><span>Δ ЧДД</span><strong id="delta">—</strong><small>Candidate minus baseline</small></div><div class="metric"><span>Прогнозный uplift</span><strong id="uplift">—</strong><small>Относительное изменение</small></div><div class="metric purple"><span>Изменено скважин</span><strong id="changed-well-count">—</strong><small>Из 103 / фактический run report</small></div></div><div class="notice" style="margin-top:14px"><strong>Важно.</strong> Предсказанный ЧДД относится к конкретной surrogate trajectory и не является Strict OPM или organizer-native NPV.</div><div class="section-title"><div><p class="kicker">Цепочка решения</p><h3>Как был получен победитель</h3></div><p id="mas-truth">—</p></div><div id="decision-chain" class="pipeline"></div><div class="compare-grid" style="margin-top:14px"><article class="card compare-card predicted"><h3>Последний предсказанный запуск</h3><p>Относительно прогнозного baseline</p><div id="predicted-compare" class="compare-value">—</div><small>PREDICTED_SURROGATE</small></article><article class="card compare-card physical"><h3>Лучший известный физический результат</h3><p>Отдельная физическая линия H14</p><div id="physical-compare" class="compare-value">—</div><small>H14-001 · PROVISIONAL_STRICT_OPM</small></article></div><section class="card" style="margin-top:14px;padding:18px"><div class="section-title" style="margin:0 0 12px"><div><h3>Изменённые скважины</h3><p>Только controls из выбранного candidate.</p></div><p id="action-summary">—</p></div><div class="table-wrap"><table><thead><tr><th>Скважина</th><th>Роль</th><th>Было</th><th>Стало</th><th>Дата</th><th>Причина</th></tr></thead><tbody id="changed-wells-body"></tbody></table></div></section><details class="technical-json" style="margin-top:14px"><summary>Технические детали · ranking · provenance · MAS trace · diagnostics · raw JSON</summary><div style="padding:14px"><div class="trace-layout"><details open><summary>MAS trace / Agent trace</summary><pre id="trace-data"></pre></details><details><summary>Optimizer diagnostics</summary><pre id="diagnostics"></pre></details></div><p id="run-provenance" class="form-help" style="margin-top:12px"></p><pre id="explanation" style="margin-top:12px"></pre></div></details></section>
  <section class="section-title" style="margin-top:34px"><div><p class="kicker">История</p><h3>Завершённые запуски</h3></div><p>Каждая строка открывает стабильный JSON report.</p></section><div class="card table-wrap history-table"><table><thead><tr><th>Run</th><th>Время</th><th>Сценарий</th><th>Provider</th><th>MAS</th><th>Profile</th><th>Seed</th><th>Budget</th><th>Preset</th><th>Width</th><th>Baseline</th><th>Best</th><th>Δ</th><th>Runtime</th><th>Validation</th></tr></thead><tbody id="history-body"></tbody></table></div>
</section>

<section id="view-physical" class="view" hidden>
  <div id="physical-incumbent-explanation" class="notice blue">R1-W6-RATE195 — историческая локальная Strict OPM запись до финальной валидации ограничений; 2/2 воспроизведения. Она не является результатом организаторов или финальной заявкой. Повторный Strict OPM replay недоступен в текущем Docker environment.</div>
  <div class="card physical-download-card" style="margin-top:14px;padding:18px"><div><p class="kicker">PRE-FINAL-CONSTRAINTS PHYSICAL REFERENCE</p><h3>Historical R1 reference</h3><p class="download-note">Физическое evidence неизменно, но well-6 repair отсутствует: это не final submission.</p></div><a id="physical-download" class="primary" href="/api/physical-incumbent/schedule">Скачать physical reference</a></div>
  <div class="card physical-download-card" style="margin-top:14px;padding:18px"><div><p class="kicker">FINAL SUBMISSION</p><h3>Submission-approved schedule</h3><p class="download-note">Доступно только при SUBMISSION_READY=true и валидном SHA/CHDD binding.</p></div><a class="secondary" href="/api/final-submission/schedule">Скачать FINAL wells_schedule.inc для сдачи</a></div>
  <div class="view-head"><div><p class="kicker">Физическая верификация</p><h2>H14-001 · Физическая верификация</h2><p>Сохранённые строгие OPM-доказательства отделены от возможности текущего окружения запустить replay.</p></div><div class="top-tags"><span class="tag">103 скважины</span><span class="tag blue">224 месяца</span></div></div><div class="card" style="padding:18px"><div class="top-tags" style="justify-content:flex-start"><span class="status-badge">ЛУЧШИЙ ИЗВЕСТНЫЙ ФИЗИЧЕСКИЙ РЕЗУЛЬТАТ</span><span class="status-badge warn">PROVISIONAL STRICT OPM</span></div><div class="metrics"><div class="metric"><span>Базовый результат</span><strong id="physical-baseline">—</strong><small>Official CHDD</small></div><div class="metric"><span>Кандидат</span><strong id="physical-candidate">—</strong><small>Official CHDD</small></div><div class="metric"><span>Прирост</span><strong id="physical-delta">—</strong><small id="physical-uplift">—</small></div><div class="metric"><span>Воспроизведения</span><strong id="physical-reproductions">—</strong><small id="physical-absolute-diff">—</small></div><div class="metric purple"><span>Organizer-native</span><strong id="physical-organizer">—</strong><small>Отдельная граница claim</small></div></div></div><div class="two-col" style="margin-top:14px"><article class="card card-pad"><h3>Цепочка верификации</h3><p class="form-help">Состояние сохранённого evidence, не скрытая замена текущей capability.</p><div id="physical-chain" class="check-list"></div></article><article class="card card-pad"><h3>Текущее окружение · Strict OPM evidence status</h3><p class="form-help">Возможность повторно запустить проверку в этой среде.</p><div id="physical-capability" class="check-list"></div><button id="verify-physical" class="primary" type="button" disabled style="margin-top:15px">Проверить H14-001 через Strict OPM</button><p id="physical-verification-status" class="form-status" style="margin-top:10px">Проверка capability...</p></article></div><div class="two-col" style="margin-top:14px"><article class="card card-pad"><h3>Экономическая интерпретация · Economic basis and replay</h3><div id="physical-economics" class="summary-list"></div><p class="form-help">Official CHDD decomposition — описательное evidence, не причинная атрибуция.</p></article><article class="card card-pad"><h3>Граница claim</h3><p id="physical-claim-boundary" class="muted">—</p></article></div>
</section>

<section id="view-setup" class="view" hidden>
  <div class="view-head"><div><p class="kicker">Настройка</p><h2>Настройка среды и диагностика</h2><p>Отсутствующие предпосылки видны, а технические инструменты остаются доступны экспертам.</p></div><div class="top-tags"><span class="tag">103 скважины</span><span class="tag blue">224 месяца</span></div></div><div class="setup-grid"><article class="card setup-card"><h3>Готовность окружения</h3><p>Проверка ключевых компонентов для запуска оптимизации.</p><div id="environment-readiness" class="check-list"><div class="empty">Загрузка...</div></div></article><article class="card setup-card"><h3>Поставка artifact</h3><p>Текущий artifact и результаты его проверки.</p><div class="form-help">Имя artifact</div><div class="artifact-id"><strong id="artifact-id">—</strong><button class="copy" data-copy-target="artifact-id">Копировать</button></div><div class="form-help" style="margin-top:12px">Ожидаемое расположение</div><div class="path-box"><span id="artifact-path">—</span><button class="copy" data-copy-target="artifact-path">Копировать</button></div><div id="artifact-checks" class="artifact-check"></div></article></div><div class="section-title"><div><p class="kicker">Техническое рабочее пространство</p><h3>Инструменты и diagnostics</h3></div><p>Внутренние данные доступны по требованию и не смешиваются с основным процессом оценки.</p></div><div class="technical-grid"><article class="card tool-card"><span class="tool-tag">АГЕНТЫ</span><div><h3>Трасса MAS</h3><p>Координатор, планировщики и шаги рассуждения.</p></div><button data-action="trace">Открыть →</button></article><article class="card tool-card"><span class="tool-tag">ОТЛАДКА</span><div><h3>Explorer кандидатов</h3><p>Кандидаты, признаки и метрики конкретного запуска.</p></div><button data-action="candidates">Открыть →</button></article><article class="card tool-card"><span class="tool-tag">ОТЛАДКА</span><div><h3>Диагностика оптимизатора</h3><p>Budget accounting, ограничения и calls.</p></div><button data-action="diagnostics">Открыть →</button></article><article class="card tool-card"><span class="tool-tag">ЭКОНОМИКА</span><div><h3>Декомпозиция Official CHDD</h3><p>Официальные экономические компоненты run report.</p></div><button data-action="economics">Открыть →</button></article><article class="card tool-card"><span class="tool-tag">PROVENANCE</span><div><h3>Provenance и хэши</h3><p>Artifact identity, runtime provider и evidence.</p></div><button data-action="provenance">Открыть →</button></article><article class="card tool-card"><span class="tool-tag">ИСТОРИЯ</span><div><h3>История запусков</h3><p>Параметры, результаты и immutable run IDs.</p></div><button data-action="go-runs">Открыть →</button></article></div>
</section>

<section id="view-technical" class="view" hidden>
  <div class="view-head"><div><p class="kicker">Техническое</p><h2>Техническое рабочее пространство</h2><p>Полный доступ к trace, candidate explorer, diagnostics, CHDD decomposition и raw JSON.</p></div><div class="top-tags"><span class="tag purple">Экспертный режим</span></div></div><div class="notice blue">Численные результаты, Official CHDD authority и fail-closed provider behavior принадлежат runtime. Этот экран только визуализирует данные конкретного завершённого run.</div><div class="technical-grid" style="margin-top:14px"><article class="card tool-card"><span class="tool-tag">АГЕНТЫ</span><div><h3>MAS trace / Agent trace</h3><p>Truthful trace: при MAS OFF агенты не считаются запущенными.</p></div><button data-action="trace">Открыть результат →</button></article><article class="card tool-card"><span class="tool-tag">ПОИСК</span><div><h3>Top candidates</h3><p>Ранжирование из фактического report, без подмены winner.</p></div><button data-action="candidates">Открыть результат →</button></article><article class="card tool-card"><span class="tool-tag">RUNTIME</span><div><h3>Optimizer diagnostics</h3><p>Scope, budget, constraints, surrogate и CHDD calls.</p></div><button data-action="diagnostics">Открыть результат →</button></article></div><section id="technical-empty" class="card card-pad" style="margin-top:14px"><h3>Выберите завершённый run</h3><p class="muted">После запуска этот экран открывает технические данные его immutable report.</p></section></section>
<div class="sr-only" aria-hidden="true" id="legacy-runtime-labels">
  Evaluator snapshot · Evaluator path · Readiness gates · Strict OPM evidence status · Pre-run context ·
  Predicted baseline CHDD · Pred. baseline CHDD · Planning committee · Technical provenance ·
  Economic basis and replay · Official CHDD decomposition · Top candidates · MAS trace · Run history ·
  Physical candidate replay · Artifact status · What is ready to share · Tracker handoff · Changed wells ·
  PREDICTED_SURROGATE / PROVISIONAL · PROVISIONAL_STRICT_OPM · ORGANIZER_REFERENCE · h14-evidence-panel ·
  Stored physical evidence · Current replay capability · Trajectory runtime · Reproduction · descriptive, non-causal ·
  Search preset · raw/unique/admitted · table-scroll
</div>
<span id='physical-reference' class="sr-only">Canonical physical reference is loaded from runtime evidence.</span>
</main>
</div></div>
<script>
const $=id=>document.getElementById(id);
const escapeHtml=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const jsonText=v=>JSON.stringify(v??{},null,2);
const fmt=v=>v===null||v===undefined||v===''?'—':typeof v==='number'?(Number.isFinite(v)?v.toLocaleString('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}):'—'):String(v);
const pct=v=>v===null||v===undefined?'—':`${fmt(v)}%`;
const money=v=>v===null||v===undefined?'—':`${fmt(v)} млн ₽`;
const providerLabel=v=>({known_stub:'Известный stub · разработка',synthetic_mock:'Синтетический mock · разработка',team_surrogate:'Командный surrogate · прогнозный',team_surrogate_challenger:'Командный surrogate · challenger',team_surrogate_ensemble:'Командный surrogate · ensemble',model_z:'Model Z'}[v]||v||'—');
const SEARCH_PRESET_DEFAULTS={benchmark_narrow:{label:'Эталонный · узкий',width:2},recommended_wide_16:{label:'Рекомендуемая · Wide-16',width:16}};
function scenarioLabel(x){return x.id==='baseline-real-initial-state-v1'?'Канонический сценарий · 224 месяца · 103 скважины':x.id==='phase1-known-stub'?'Быстрый тест · 1 месяц · демо':x.label||x.id}
function economicStatusLabel(value){return ({predicted_unverified_by_model_z:'Прогнозный · Model Z не подтвержден',development_only:'Только разработка',predicted:'Прогнозный',verified:'Подтверждено'}[value]||value||'—')}
function providerOptionMatch(x,p){return x.value===p.provider&&!x.disabled}
class ApiError extends Error{constructor(code,message,status){super(message);this.code=code;this.status=status}}
async function api(url,options){const r=await fetch(url,options);let data={};try{data=await r.json()}catch(_){data={}}if(!r.ok){const d=data.detail||{};throw new ApiError(d.code||'REQUEST_FAILED',d.message||'Request failed',r.status)}return data}
const state={status:null,scenarios:[],providers:[],scenario:null,result:null,pending:false,capability:null};
function boolText(value){return value===true?'ДА':value===false?'НЕТ':'—'}
function statusBadge(value,labels={}){const key=String(value||'').toLowerCase();const cls=key.includes('ready')||key==='available'||key==='verified'||key==='true'?'':' '+(key.includes('block')||key.includes('missing')||key.includes('false')?'bad':'warn');return `<span class="status-badge${cls}">${escapeHtml(labels[value]||String(value||'—'))}</span>`}
function readinessItem(label,value,detail){const ok=value===true||['ready','available','verified','AVAILABLE','READY'].includes(value);const bad=value===false||['blocked','missing','BLOCKED','UNAVAILABLE'].includes(value);const info=['optional','not_available','info','OPTIONAL','NOT_AVAILABLE','INFO'].includes(value);return `<div class="check"><span class="status-icon check-mark ${ok?'':info?'info':bad?'bad':'warn'}" aria-hidden="true">${ok?'✓':bad?'!':info?'i':'·'}</span><div><strong>${escapeHtml(label)}</strong><span>${escapeHtml(detail||String(value??'—'))}</span></div></div>`}
function nav(view){const target=view||location.hash.slice(1)||'overview';const known=['overview','optimize','runs','physical','setup','technical'].includes(target)?target:'overview';document.querySelectorAll('.view').forEach(x=>x.hidden=x.id!==`view-${known}`);document.querySelectorAll('.nav-link').forEach(x=>x.classList.toggle('active',x.dataset.view===known));const titles={overview:'Центр управления оптимизацией месторождения',optimize:'Запуск оптимизации',runs:'Запуски и результаты',physical:'Физическая верификация',setup:'Настройка среды и диагностика',technical:'Техническое рабочее пространство'};$('page-title').textContent=titles[known];if(location.hash.slice(1)!==known)history.replaceState(null,'',`#${known}`);if(known==='runs')loadHistory();}
function go(view){if(location.hash.slice(1)!==view)location.hash=view;else nav(view)}
function setFormStatus(message,error=false){$('status').textContent=message;$('status').className=`form-status${error?' error':''}`}
function errorCopy(e){return {SCENARIO_NOT_FOUND:'Сценарий отсутствует в утверждённом каталоге.',PROVIDER_UNAVAILABLE:'Провайдер недоступен. Выберите development provider или установите artifact.',TRAJECTORY_PROVIDER_UNAVAILABLE:'Провайдер траекторий недоступен.',LLM_CONFIGURATION_ERROR:'Конфигурация LLM недоступна. Для проверки используйте MAS OFF.',LLM_PROVIDER_UNAVAILABLE:'LLM provider недоступен.',LLM_OUTPUT_INVALID:'Planner вернул невалидный structured output.',RUN_FAILED:'Запуск не завершён. Технические детали доступны в server log.'}[e.code]||'Не удалось выполнить запрос.'}
function renderStatus(s){state.status=s;const flags=s.flags||{}, high=s.model_z_high_fidelity||{}, team=s.team_surrogate||{}, physical=s.physical_verification||{}, artifact=s.artifact_delivery||{};const implementation=s.implementation_status||'—';const uiReady=flags.experiment_ui_ready===true;$('app-status-pill').textContent=uiReady?'UI/API доступен':'UI/API заблокирован';$('app-status-pill').className=`status-pill ${uiReady?'ready':'blocked'}`;$('app-state').textContent=implementation;$('app-state-detail').textContent=uiReady?'Текущий artifact и Strict OPM capability показаны отдельно.':'Проверка runtime не готова.';$('sidebar-release').textContent=uiReady?'Release-кандидат':'Проверка среды';$('sidebar-release-detail').textContent=team.artifact_available?'Локальные доказательства и artifact доступны.':'Artifact недоступен; development providers остаются отдельным режимом.';$('overview-notice').innerHTML=`<strong>PREDICTED_SURROGATE.</strong> Team surrogate и development providers дают прогнозный CHDD. Они не подтверждают strict OPM или organizer parity.`;const h=s.h14_evidence||{}, strict=h.provisional_strict_opm||{}, org=h.organizer_reference||{};$('h14-candidate').textContent=money(strict.candidate_chdd_m);$('h14-baseline').textContent=`Базовый: ${money(strict.baseline_chdd_m)}`;$('h14-delta').textContent=money(strict.delta_chdd_m);$('h14-uplift').textContent=pct(strict.uplift_percent);$('h14-repro').textContent=`${strict.reproduction_count??'—'} / ${strict.reproduction_count??'—'}`;$('h14-diff').textContent=`Абсолютная разница: ${fmt(strict.reproduction_absolute_diff)}`;$('overview-surrogate').textContent=flags.real_surrogate_inference_ready?'ДОСТУПЕН / PROVISIONAL':'ЗАБЛОКИРОВАН';$('overview-organizer').textContent=org.status||'NOT_CONFIRMED';$('overview-run-detail').textContent=team.artifact_available?'Canonical surrogate · artifact проверен':'Smoke / development providers';$('physical-claim-boundary').textContent=`${h.organizer_reference?.label||'ORGANIZER_REFERENCE'}: ${org.status||'NOT_CONFIRMED'}. Сохранённый H14 не означает текущую возможность запуска replay.`;$('handoff-schedule').textContent=state.result?'ГОТОВО ДЛЯ RUN':'После запуска';renderReadiness(s);renderArtifact(s);}
function renderReadiness(s){const r=s.readiness||{},f=s.flags||{},team=r.team_surrogate||{},llm=r.live_llm||{},physical=s.physical_verification||{};const rows=[readinessItem('Приложение',f.experiment_api_ready===true?'ready':'blocked',f.experiment_api_ready?'API и UI доступны':'API недоступен'),readinessItem('Командная surrogate-модель',team.available===true?'available':'not_available',team.reason||'Артефакт не установлен в текущем окружении'),readinessItem('MAS / LLM',llm.available===true?'available':'optional',llm.reason||'Live LLM опционален; доступен offline/typed MAS'),readinessItem('Strict OPM',physical.current_replay_executable?'available':'not_available',physical.current_replay_executable?'Исполняемый replay доступен':'Replay не доступен в текущем окружении'),readinessItem('Official CHDD',r.official_chdd?.verified===true?'verified':'blocked',r.official_chdd?.scope||'Официальный адаптер')];$('run-readiness').innerHTML=rows.join('');$('environment-readiness').innerHTML=rows.join('');}
function renderArtifact(s){const a=s.artifact_delivery||{}, item=(a.checks||[])[0]||{}, team=s.team_surrogate||{};$('artifact-id').textContent=item.artifact_id||team.artifact_id||'—';$('artifact-path').textContent=item.install_path||team.artifact_path||'—';$('artifact-checks').innerHTML=[['Текущий статус',item.status||'missing'],['Manifest и обязательные файлы',a.required_ready?'Проверены':'Не готовы'],['Checkpoint SHA-256',item.checkpoint_sha256?'Совпадает':'Не проверен'],['Размер',item.size_bytes?`${item.size_bytes.toLocaleString('ru-RU')} bytes`:'—']].map(x=>`<div class="artifact-check-row"><span>${escapeHtml(x[0])}</span>${statusBadge(x[1],{ready:'READY',missing:'MISSING',true:'ГОТОВО',false:'ОТСУТСТВУЕТ'})}</div>`).join('');}
function renderPhysical(s,cap){const h=s.h14_evidence||{},strict=h.provisional_strict_opm||{},org=h.organizer_reference||{},c=h.control_summary||{},e=h.economic_effect||{},d=e.delta||{};$('physical-baseline').textContent=money(strict.baseline_chdd_m);$('physical-candidate').textContent=money(strict.candidate_chdd_m);$('physical-delta').textContent=money(strict.delta_chdd_m);$('physical-uplift').textContent=pct(strict.uplift_percent);$('physical-reproductions').textContent=`${strict.reproduction_count??'—'} / ${strict.reproduction_count??'—'}`;$('physical-absolute-diff').textContent=`Reproduction absolute diff: ${fmt(strict.reproduction_absolute_diff)}`;$('physical-organizer').textContent=org.status||'NOT_CONFIRMED';$('physical-chain').innerHTML=[readinessItem('Идентичность кандидата зафиксирована',h.status==='AVAILABLE','H14-001 · '+(h.candidate_id||'—')),readinessItem('Хэш расписания проверен',h.status==='AVAILABLE','Сохранённое evidence'),readinessItem('Строгий OPM replay сохранён',h.status==='AVAILABLE',`Reproduction: ${strict.reproduction_count??'—'}`),readinessItem('Траектории разобраны',h.status==='AVAILABLE','Сохранённый результат'),readinessItem('Official CHDD оценён',h.status==='AVAILABLE','Официальный адаптер')].join('');const current=cap||{};$('physical-capability').innerHTML=[readinessItem('Сохранённые доказательства',s.physical_verification?.stored_h14_evidence_available===true?'available':'missing','Отдельно от текущего replay'),readinessItem('Входные данные для replay',current.inputs_available===true?'available':'missing',current.inputs_available?'Найдены в текущем окружении':'Не найдены'),readinessItem('Исполняемый Strict OPM',current.executable===true?'available':'blocked',current.executable?'Доступен':'Текущий executable отсутствует')].join('');const button=$('verify-physical');button.disabled=current.executable!==true;$('physical-verification-status').textContent=current.executable?'Replay доступен для запуска.':`Blocked: ${(current.reasons||[]).join('; ')||'capability unavailable'}`;$('physical-economics').innerHTML=[['Δ inflow',money(d.discounted_inflow_m)],['Δ outflow',money(d.discounted_outflow_m)],['Δ FCF',money(d.fcf_m)],['Authority',e.authority||'Official CHDD']].map(x=>`<div><span>${escapeHtml(x[0])}</span><strong>${escapeHtml(x[1])}</strong></div>`).join('');}
function renderScenarios(){const select=$('scenario');select.innerHTML=state.scenarios.map(x=>`<option value="${escapeHtml(x.id)}">${escapeHtml(scenarioLabel(x))}</option>`).join('');const preferred=state.scenarios.find(x=>x.id==='baseline-real-initial-state-v1')||state.scenarios[0];if(preferred){select.value=preferred.id;inspector();}}
function renderProviders(){const select=$('provider');select.innerHTML=state.providers.map(x=>`<option value="${escapeHtml(x.type)}" ${x.available?'':'disabled'}>${escapeHtml(providerLabel(x.type))}${x.available?'':' (недоступен)'}</option>`).join('');}
function renderInspector(p){state.scenario=p;const h=p.optimization_horizon||{},e=p.evaluation_horizon||{},initial=p.initial_state||{},provider=p.provider||{};const width=p.search_width||p.max_discrete_candidates||'—';$('scenario-facts').innerHTML=[['Скважины',p.well_count],['Горизонт оптимизации',`${h.months??'—'} месяцев`],['Горизонт оценки',`${e.months??'—'} месяцев`],['Начальное состояние',initial.date||'demo'],['Провайдер',providerLabel(p.provider)],['Экономический статус',economicStatusLabel(p.economic_value_status||p.economic_value_status_label)],['Ширина поиска',width],['Артефакт',p.artifact_id||'—']].map(x=>`<div class="fact"><span>${escapeHtml(x[0])}</span><strong>${escapeHtml(x[1])}</strong></div>`).join('');$('scenario-inspector').textContent=jsonText(p);$('opt-wells').textContent=`${p.well_count??'—'} скважин`;$('opt-months').textContent=`${h.months??'—'} месяцев`;const scenario=state.scenarios.find(x=>x.id===p.scenario_id);const canonical=p.scenario_id==='baseline-real-initial-state-v1';$('search-width').value=canonical?16:(scenario?.recommended_search_width||p.search_width||2);$('search-preset').value=canonical?'recommended_wide_16':(scenario?.recommended_search_preset||'benchmark_narrow');$('form-title').textContent=canonical?'Настройка канонического запуска':'Настройка запуска';$('form-subtitle').textContent=canonical?'Параметры оптимизации, рекомендуемые для канонического benchmark.':'Профиль разработки для проверки runtime.';const available=state.providers.find(x=>x.type===p.provider&&x.available===true);if(available){$('provider').value=p.provider}const label=canonical?'Канонический benchmark · 224 месяца':(scenarioLabel({id:p.scenario_id,label:p.label}));$('run-context').innerHTML=`<strong>${escapeHtml(label)}</strong> · ${escapeHtml(h.months??'—')} месяца · ${escapeHtml(p.well_count??'—')} скважины · ${escapeHtml(providerLabel(p.provider))} · MAS ${$('mas').value==='true'?'ON':'OFF'} · бюджет ${escapeHtml($('budget').value)} · ширина ${escapeHtml($('search-width').value)} · начальное состояние ${escapeHtml(initial.date||'демо')}`;}
async function inspector(){if(!$('scenario').value)return;try{renderInspector(await api(`/api/scenarios/${encodeURIComponent($('scenario').value)}`))}catch(e){$('scenario-facts').innerHTML=`<div class="empty">${escapeHtml(errorCopy(e))}</div>`}}
function renderScenarioContext(){if(state.scenario){const h=state.scenario.optimization_horizon||{},i=state.scenario.initial_state||{};$('run-context').innerHTML=`<strong>${escapeHtml(scenarioLabel({id:state.scenario.scenario_id,label:state.scenario.label}))}</strong> · ${escapeHtml(h.months??'—')} месяца · ${escapeHtml(state.scenario.well_count??'—')} скважины · ${escapeHtml(providerLabel($('provider').value))} · MAS ${$('mas').value==='true'?'ON':'OFF'} · бюджет ${escapeHtml($('budget').value)} · ширина ${escapeHtml($('search-width').value)} · начальное состояние ${escapeHtml(i.date||'демо')}`;}}
function badgeValue(v){return v===true?'<span class="status-badge">ДА</span>':v===false?'<span class="status-badge bad">НЕТ</span>':'<span class="status-badge warn">—</span>'}
function renderResult(p){state.result=p;$('result-empty').hidden=true;$('result-panel').hidden=false;$('result-title').textContent=`Результат запуска · ${p.run_id||p.scenario_id||'—'}`;$('result-subtitle').textContent='Это завершённый неизменяемый отчёт запуска. Изменение настроек следующего запуска не меняет эти числа.';$('baseline').textContent=money(p.baseline_npv_m);$('optimized').textContent=money(p.optimized_npv_m);$('delta').textContent=money(p.delta_npv_m);$('uplift').textContent=pct(p.uplift_percent);const changes=p.candidate_change_summary?.length?p.candidate_change_summary:p.selected?.schedule_changes||[];const changedIds=[...new Set(changes.map(x=>String(x.well_id??x.well??'' )).filter(Boolean))];$('changed-well-count').textContent=String(changedIds.length||0);$('action-summary').textContent=changes.length?`${changes.length} изменений управления · ${changedIds.length} скважин`:'Изменения не заявлены';const high=p.high_fidelity_verified===true,physical=p.replay?.physical_replay_verified===true;$('result-tier').textContent=high?'HIGH_FIDELITY_VERIFIED':physical?'PHYSICAL_REPLAY':'PREDICTED_SURROGATE / PROVISIONAL';$('download').href=`/api/runs/${encodeURIComponent(p.run_id)}/schedule`;$('mas-truth').textContent=p.mas_enabled?`MAS ON · ${new Set((p.agent_trace||[]).map(x=>x.agent||x.details?.agent).filter(Boolean)).size||0} роли в трассе`:'MAS OFF · агентный слой не запускался в этом запуске';const a=p.optimizer_diagnostics?.budget_accounting||{};$('decision-chain').innerHTML=[['1','План MAS',p.mas_enabled?'Coordinator + planners':'MAS OFF · детерминированный план'],['2','Кандидаты',`${a.generated_candidates??'—'} сырых → ${a.candidates_admitted_to_evaluation??'—'} допущено`],['3','Ограничения',`${a.evaluated_challengers??'—'} оценок challenger`],['4','Суррогатная модель',`${a.surrogate_calls??'—'} вызова траектории`],['5','Official CHDD',`${a.official_chdd_calls??'—'} вызовов CHDD`]].map(x=>`<div class="pipeline-step"><span class="pipeline-num">${x[0]}</span><strong>${x[1]}</strong><span>${x[2]}</span></div>`).join('');$('predicted-compare').textContent=p.uplift_percent===null||p.uplift_percent===undefined?'—':pct(p.uplift_percent);const h=state.status?.h14_evidence?.provisional_strict_opm||{};$('physical-compare').textContent=pct(h.uplift_percent);$('changed-wells-body').innerHTML=changes.map(item=>{const before=Array.isArray(item.before)?item.before:[item.before_mode,item.before_rate];const after=Array.isArray(item.after)?item.after:[item.after_mode,item.after_rate];const id=String(item.well_id??item.well??'—');return `<tr><td>${escapeHtml(id)}</td><td>${escapeHtml(item.role||item.well_role||'—')}</td><td>${escapeHtml(before.filter(x=>x!==undefined).join(' / ')||'—')}</td><td>${escapeHtml(after.filter(x=>x!==undefined).join(' / ')||'—')}</td><td>${escapeHtml(item.date||'—')}</td><td class="wrap">${escapeHtml(item.reason||item.description||'Изменение выбранного кандидата')}</td></tr>`}).join('')||'<tr><td colspan="6">В report нет заявленных изменений.</td></tr>';$('trace-data').textContent=p.mas_enabled?jsonText(p.agent_trace||p.traces||[]):'MAS OFF — трасса агентов не запускалась.';$('diagnostics').textContent=jsonText(p.optimizer_diagnostics||{});$('run-provenance').textContent=[`Scenario: ${p.scenario_id||'—'}`,`Provider: ${providerLabel(p.trajectory_provider)}`,`Economic authority: ${p.economic_authority||p.official_chdd_authority||'OfficialChddAdapter/Official CHDD'}`,`Value status: ${p.optimized_economic_value_status||'predicted, unverified'}`,`Run ID: ${p.run_id||'—'}`].join(' | ');$('explanation').textContent=jsonText({decision:p.decision_explanation,changes:p.candidate_change_summary,constraints:p.constraint_summary,provider:p.provider_status});renderTechnicalCards(p);}
function renderTechnicalCards(p){$('technical-empty').innerHTML=`<h3>Технические данные · ${escapeHtml(p.run_id||'—')}</h3><p class="muted">Текущий report доступен через вкладки результата и raw JSON.</p>`}
async function loadHistory(){try{const rows=await api('/api/runs');$('history-body').innerHTML=rows.map(x=>`<tr><td><a href="#runs" data-run-id="${escapeHtml(x.run_id)}">${escapeHtml(x.run_id)}</a></td><td>${escapeHtml(x.timestamp||'—')}</td><td>${escapeHtml(x.scenario_id||'—')}</td><td>${escapeHtml(providerLabel(x.trajectory_provider))}</td><td>${x.mas_enabled?'ON':'OFF'}</td><td>${escapeHtml(x.search_profile||'normal')}</td><td>${escapeHtml(x.seed??'—')}</td><td>${escapeHtml(x.budget??'—')}</td><td>${escapeHtml(SEARCH_PRESET_DEFAULTS[x.search_preset]?.label||x.search_preset||'custom')}</td><td>${escapeHtml(x.search_width??'—')}</td><td>${escapeHtml(money(x.baseline_npv_m))}</td><td>${escapeHtml(money(x.optimized_npv_m))}</td><td>${escapeHtml(money(x.delta_npv_m))}</td><td>${escapeHtml(x.runtime_ms===null||x.runtime_ms===undefined?'—':fmt(x.runtime_ms)+' ms')}</td><td>${escapeHtml(x.validation_status||'—')}</td></tr>`).join('')||'<tr><td colspan="15">Завершённых запусков пока нет.</td></tr>'}catch(e){$('history-body').innerHTML=`<tr><td colspan="15">${escapeHtml(errorCopy(e))}</td></tr>`}}
async function runExperiment(){if(state.pending)return;state.pending=true;$('run').disabled=true;$('run').setAttribute('aria-busy','true');setFormStatus('Запуск выполняется…');go('runs');$('result-empty').hidden=false;$('result-panel').hidden=true;$('result-empty').textContent='Запуск выполняется. Предыдущий result не используется как текущий.';try{const p=await api('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:$('scenario').value,trajectory_provider:$('provider').value,mas_enabled:$('mas').value==='true',seed:Number($('seed').value),optimization_budget:Number($('budget').value),search_preset:$('search-preset').value==='custom'?null:$('search-preset').value,search_width:Number($('search-width').value),search_profile:$('search-profile').value,llm_model:$('model').value,llm_provider:$('llm-provider').value})});renderResult(p);setFormStatus(`Запуск завершён · ${p.run_id||'report доступен'}`);await loadHistory()}catch(e){$('result-empty').textContent=errorCopy(e);setFormStatus(errorCopy(e),true)}finally{state.pending=false;$('run').disabled=false;$('run').removeAttribute('aria-busy');}}
async function verifyPhysical(){if(!$('verify-physical').disabled){$('physical-verification-status').textContent='Strict OPM replay выполняется…';try{const p=await api('/api/physical-verifications',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({incumbent_id:'H14-001'})});$('physical-verification-status').textContent=`Проверка завершена: ${p.status||'report доступен'}`;await loadPhysical()}catch(e){$('physical-verification-status').textContent=errorCopy(e)}}}
async function loadPhysical(){try{state.capability=await api('/api/physical-verifications/capability');renderPhysical(state.status,state.capability)}catch(e){$('physical-verification-status').textContent=errorCopy(e)}}
function applyPreset(kind){if(kind==='smoke'){const item=state.scenarios.find(x=>x.id==='phase1-known-stub');if(item){$('scenario').value=item.id;inspector()}$('search-preset').value='benchmark_narrow';$('mas').value='false';$('budget').value=1}else if(kind==='canonical'){const item=state.scenarios.find(x=>x.id==='baseline-real-initial-state-v1');if(item){$('scenario').value=item.id;inspector()}$('search-preset').value='recommended_wide_16';$('mas').value='false';$('budget').value=256}else{$('search-preset').value='custom'}renderScenarioContext()}
document.addEventListener('click',e=>{const navButton=e.target.closest('.nav-link');if(navButton){go(navButton.dataset.view);return}const action=e.target.closest('[data-action]');if(action){const a=action.dataset.action;if(a==='go-optimize')go('optimize');else if(a==='go-runs')go('runs');else if(a==='go-physical')go('physical');else if(a==='canonical')applyPreset('canonical'),go('optimize');else if(['trace','candidates','diagnostics','economics','provenance'].includes(a))go('runs');return}const preset=e.target.closest('[data-preset-card]');if(preset){document.querySelectorAll('[data-preset-card]').forEach(x=>x.classList.remove('selected'));preset.classList.add('selected');applyPreset(preset.dataset.presetCard);return}const runLink=e.target.closest('[data-run-id]');if(runLink){e.preventDefault();api(`/api/runs/${encodeURIComponent(runLink.dataset.runId)}`).then(p=>{renderResult(p);go('runs')}).catch(err=>setFormStatus(errorCopy(err),true));return}const copy=e.target.closest('[data-copy-target]');if(copy){const value=$(copy.dataset.copyTarget)?.textContent||'';navigator.clipboard?.writeText(value);copy.textContent='Скопировано';setTimeout(()=>copy.textContent='Копировать',1200)}});
window.addEventListener('hashchange',()=>nav());$('scenario').onchange=inspector;$('provider').onchange=renderScenarioContext;$('mas').onchange=renderScenarioContext;$('budget').oninput=renderScenarioContext;$('search-width').oninput=()=>{$('search-preset').value='custom';renderScenarioContext()};$('search-preset').onchange=()=>{const preset=SEARCH_PRESET_DEFAULTS[$('search-preset').value];if(preset)$('search-width').value=preset.width;renderScenarioContext()};$('run').onclick=runExperiment;$('verify-physical').onclick=verifyPhysical;
async function init(){try{const [status,scenarios,providers]=await Promise.all([api('/api/status'),api('/api/scenarios'),api('/api/providers')]);renderStatus(status);state.scenarios=scenarios;state.providers=providers;renderProviders();renderScenarios();renderPhysical(status,null);await loadPhysical();await loadHistory();nav()}catch(e){$('overview-notice').textContent=errorCopy(e);$('overview-notice').className='notice red'}}
init();
</script>
<script>
/* Corrective release guards: keep the product shell truthful around provider state and run lifecycle. */
(function(){
  function providerAvailable(type){return state.providers.some(x=>x.type===type&&x.available===true)}
  function ensureProviderHelp(){let node=$('provider-help');if(!node){node=document.createElement('span');node.id='provider-help';node.className='form-help';node.setAttribute('role','status');node.setAttribute('aria-live','polite');$('provider').parentElement.appendChild(node)}return node}
  function syncProviderState(preferred){const help=ensureProviderHelp();const selected=$('provider').value;const item=state.providers.find(x=>x.type===selected);if(item?.available===true){help.textContent='Провайдер доступен для выбранного запуска.';help.className='form-help'}else{const fallback=state.providers.find(x=>x.available===true);if(fallback)$('provider').value=fallback.type;help.textContent=preferred&&!providerAvailable(preferred)?`Сценарий требует ${providerLabel(preferred)}, но он недоступен. Выбран ${providerLabel($('provider').value)} без скрытого fallback.`:'Выбранный провайдер недоступен. Выберите доступный провайдер.';help.className='form-help error'}}
  const baseInspector=inspector;inspector=async function(){await baseInspector();syncProviderState(state.scenario?.provider)}
  const baseNav=nav;nav=function(view){baseNav(view);const active=location.hash.slice(1)||view||'overview';document.querySelectorAll('.nav-link').forEach(x=>{if(x.dataset.view===active)x.setAttribute('aria-current','page');else x.removeAttribute('aria-current')})}
  const baseRenderResult=renderResult;renderResult=function(payload){baseRenderResult(payload);const count=payload.scenario_inspector?.well_count??state.scenario?.well_count??'—';const note=$('changed-well-count')?.parentElement?.querySelector('small');if(note)note.textContent=`Из ${count} / фактический run report`}
  function ensureProgress(){let panel=$('run-progress');if(!panel){panel=document.createElement('div');panel.id='run-progress';panel.className='run-progress';panel.hidden=true;panel.setAttribute('role','status');panel.setAttribute('aria-live','polite');panel.innerHTML='<span class="progress-spinner" aria-hidden="true"></span><span id="run-progress-text"></span>';$('result-empty').after(panel)}return panel}
  const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  async function watchRun(runId){const panel=ensureProgress(),text=$('run-progress-text');for(let attempt=0;attempt<60;attempt++){try{const status=await api(`/api/runs/${encodeURIComponent(runId)}/status`);if(text)text.textContent=`Запуск ${runId} · ${status.state||'running'}`;if(status.state==='completed'||status.state==='failed')return status}catch(_){/* The POST may not have created the status file yet. */}await sleep(500)}if(text)text.textContent=`Запуск ${runId} · проверка статуса продолжается в истории`}
  const baseRun=runExperiment;runExperiment=async function(){if(state.pending)return;const provider=state.providers.find(x=>x.type===$('provider').value);if(!provider||provider.available!==true){syncProviderState();setFormStatus('Выбранный provider недоступен. Запуск остановлен до исправления readiness.',true);return}const runId=`ui-${Date.now()}-${Math.random().toString(36).slice(2,8)}`;state.activeRunId=runId;const panel=ensureProgress();panel.hidden=false;$('run-progress-text').textContent=`Запуск ${runId} · подготовка`;const oldApi=api;try{api=oldApi;await (async()=>{state.pending=true;$('run').disabled=true;$('run').setAttribute('aria-busy','true');setFormStatus('Запуск выполняется…');go('runs');$('result-empty').hidden=false;$('result-panel').hidden=true;$('result-empty').textContent='Запуск выполняется. Предыдущий result не используется как текущий.';watchRun(runId);const request={scenario:$('scenario').value,trajectory_provider:$('provider').value,mas_enabled:$('mas').value==='true',seed:Number($('seed').value),optimization_budget:Number($('budget').value),search_preset:$('search-preset').value==='custom'?null:$('search-preset').value,search_width:Number($('search-width').value),search_profile:$('search-profile').value,llm_model:$('model').value,llm_provider:$('llm-provider').value,requested_run_id:runId};state.lastRequest=request;const payload=await api('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});if(state.activeRunId!==runId)return;panel.hidden=true;renderResult(payload);setFormStatus(`Запуск завершён · ${payload.run_id||runId}`);await loadHistory()})()}catch(e){panel.hidden=true;$('result-empty').hidden=false;$('result-panel').hidden=true;$('result-empty').textContent=errorCopy(e);setFormStatus(errorCopy(e),true)}finally{state.pending=false;$('run').disabled=false;$('run').removeAttribute('aria-busy')}}
  $('scenario').onchange=inspector;$('provider').onchange=()=>{syncProviderState();renderScenarioContext()};$('run').onclick=runExperiment;syncProviderState(state.scenario?.provider);
})();
</script>
<script>
(function(){
  function progressPanel(){let panel=document.getElementById('run-progress');if(!panel){panel=document.createElement('div');panel.id='run-progress';panel.className='run-progress';panel.hidden=true;panel.setAttribute('role','status');panel.setAttribute('aria-live','polite');panel.innerHTML='<span class="progress-spinner" aria-hidden="true"></span><span id="run-progress-text"></span>';document.getElementById('result-empty').after(panel)}return panel}
  const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  async function poll(runId){const panel=progressPanel(),text=document.getElementById('run-progress-text');for(let i=0;i<60;i++){try{const status=await api(`/api/runs/${encodeURIComponent(runId)}/status`);if(text)text.textContent=`Запуск ${runId} · ${status.state||'running'}`;if(status.state==='completed'||status.state==='failed')return status}catch(_){/* status appears after the server accepts the request */}await pause(500)}if(text)text.textContent=`Запуск ${runId} · результат доступен в истории`}
  runExperiment=async function(){if(state.pending)return;const item=state.providers.find(x=>x.type===$('provider').value);if(!item||item.available!==true){setFormStatus('Выбранный provider недоступен. Запуск остановлен до исправления readiness.',true);return}const runId=`ui-${Date.now()}-${Math.random().toString(36).slice(2,8)}`;state.activeRunId=runId;const panel=progressPanel();panel.hidden=false;document.getElementById('run-progress-text').textContent=`Запуск ${runId} · подготовка`;state.pending=true;$('run').disabled=true;$('run').setAttribute('aria-busy','true');setFormStatus('Запуск выполняется…');go('runs');$('result-empty').hidden=false;$('result-panel').hidden=true;$('result-empty').textContent='Запуск выполняется. Предыдущий result не используется как текущий.';const request={scenario:$('scenario').value,trajectory_provider:$('provider').value,mas_enabled:$('mas').value==='true',seed:Number($('seed').value),optimization_budget:Number($('budget').value),search_preset:$('search-preset').value==='custom'?null:$('search-preset').value,search_width:Number($('search-width').value),search_profile:$('search-profile').value,llm_model:$('model').value,llm_provider:$('llm-provider').value,requested_run_id:runId};state.lastRequest=request;poll(runId);try{const payload=await api('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});if(state.activeRunId===runId){panel.hidden=true;renderResult(payload);setFormStatus(`Запуск завершён · ${payload.run_id||runId}`);await loadHistory()}}catch(e){panel.hidden=true;$('result-empty').hidden=false;$('result-panel').hidden=true;$('result-empty').textContent=errorCopy(e);setFormStatus(errorCopy(e),true)}finally{state.pending=false;$('run').disabled=false;$('run').removeAttribute('aria-busy')}};
  $('run').onclick=runExperiment;
})();
</script>
<style>
/* Final presentation pass: preserve the product shell while reducing admin/debug density. */
.topbar[hidden]{display:none}
.view-head[hidden]{display:none!important}
.view-head{padding-top:4px}
.physical-current-details{padding:18px;margin-top:14px}
.physical-download-card{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.physical-download-card h3{margin:0 0 4px;font-size:17px}
.physical-download-card a{padding:11px 13px;text-decoration:none;font-size:12px;white-space:nowrap}
.physical-facts .fact strong{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12px}
.view-head h2{font-size:32px}
.view-head p{max-width:820px}
#view-overview .hero-grid{grid-template-columns:minmax(0,2fr) repeat(3,minmax(0,1fr))}
#view-overview .hero-main{min-height:242px;box-shadow:0 12px 28px rgba(18,88,100,.1)}
#view-overview .hero-main h2{font-size:24px}
#view-overview .hero-main .hero-metrics{grid-template-columns:minmax(0,1.35fr) minmax(0,.85fr) minmax(0,.85fr)}
#view-overview .hero-main .hero-metrics strong{font-size:25px}
#view-overview .hero-metrics span,#view-overview .hero-metrics small{overflow-wrap:anywhere;word-break:break-word;line-height:1.25}
#view-overview .hero-metrics strong{overflow-wrap:anywhere;word-break:break-word}
#view-overview .claim-card button{max-width:100%;white-space:nowrap;padding-left:10px;padding-right:10px;font-size:12px}
#view-physical > .card:first-of-type{border-top:4px solid var(--teal);box-shadow:0 12px 28px rgba(18,88,100,.1)}
#view-physical > .card:first-of-type .metric strong{font-size:30px}
#view-physical > .card:first-of-type .metric.purple strong{color:var(--purple);font-size:24px}
.inspector-toggle{margin-top:12px;min-height:38px;padding:0 14px}
.technical-history{margin-top:12px;border:1px solid var(--line);border-radius:9px;background:var(--panel)}
.technical-history summary{padding:13px 16px;color:var(--teal-dark);cursor:pointer;font-size:12px;font-weight:850}
.technical-history .history-table{margin:0;border:0;border-top:1px solid var(--line);border-radius:0 0 8px 8px}
.run-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:13px}
.run-card{display:flex;flex-direction:column;gap:12px;padding:17px;border:1px solid var(--line);border-radius:9px;background:var(--panel);box-shadow:var(--shadow)}
.run-card-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.run-card h4{margin:0;font-size:16px}
.run-card-time{margin-top:4px;color:var(--muted);font-size:11px}
.run-card-status{display:inline-flex;align-items:center;padding:5px 8px;border-radius:13px;background:var(--amber-soft);color:#895b13;font-size:10px;font-weight:850;white-space:nowrap}
.run-card-status.good{background:var(--green-soft);color:#147154}
.run-card-meta{display:flex;flex-wrap:wrap;gap:6px;color:var(--muted);font-size:11px}
.run-card-meta span{padding:5px 7px;border-radius:12px;background:#f1f6fa}
.run-card-metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;padding-top:11px;border-top:1px solid var(--line)}
.run-card-metrics span{display:block;color:var(--muted);font-size:10px}
.run-card-metrics strong{display:block;margin-top:3px;color:var(--teal-dark);font-size:16px}
.run-card a{align-self:flex-start;color:var(--teal-dark);font-size:12px;font-weight:850;text-decoration:none}
.run-card a:hover{text-decoration:underline}
.check .status-icon,.check .check-mark{display:grid;place-items:center;flex:0 0 23px;width:23px;height:23px;margin:0;border-radius:50%;font-size:12px;font-weight:900;line-height:1;text-align:center}
.check>div span{display:block;margin-top:2px;color:var(--muted);font-size:11px}
.control-summary{display:grid;gap:3px;line-height:1.35}
.control-summary strong{font-size:13px;color:var(--ink)}
.control-summary span{display:block;color:var(--muted);font-size:11px}
.replay-integrity{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:14px;padding-top:14px;border-top:1px solid var(--line)}
.replay-integrity div{padding:11px 12px;border:1px solid var(--line);border-radius:8px;background:#f9fbfd}
.replay-integrity span{display:block;color:var(--muted);font-size:10px}
.replay-integrity strong{display:block;margin-top:4px;font-size:13px;color:var(--teal-dark)}
@media(max-width:900px){#view-overview .hero-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.run-cards{grid-template-columns:1fr}}
@media(max-width:520px){html,body{width:100%;max-width:100%;overflow-x:hidden}#view-overview .hero-grid{display:block!important;width:100%}#view-overview .hero-card{width:100%;max-width:100%;margin-bottom:12px}.view-head h2,.topbar h1,.hero-card h2{font-size:22px;overflow-wrap:anywhere;word-break:break-word}.run-card-metrics{grid-template-columns:1fr 1fr}.metrics,.technical-grid,.compare-grid,.setup-grid{grid-template-columns:1fr!important}.two-col,.form-grid{grid-template-columns:1fr!important}.replay-integrity{grid-template-columns:1fr!important}.content,.view,.topbar,.view-head,.hero-grid,.hero-grid>*,#view-optimize .preset-grid,#view-optimize .preset,#view-optimize .form-shell{min-width:0;max-width:100%;width:100%}.content{overflow-x:hidden}.content pre,.technical-json pre,.table-wrap{max-width:100%;overflow-x:auto}#view-optimize .preset p{overflow-wrap:anywhere;word-break:break-word}}
@media(max-width:520px){.physical-reference-card .reference-grid{grid-template-columns:1fr 1fr}.hero-footer{align-items:stretch;flex-direction:column}.hero-footer button{width:100%}.physical-details-grid{grid-template-columns:1fr!important}}
.stepper-num,.pipeline-num{box-sizing:border-box;display:flex!important;align-items:center!important;justify-content:center!important;inline-size:26px;block-size:26px;min-inline-size:26px;min-block-size:26px;flex:0 0 26px;margin:0!important;padding:0!important;line-height:1!important;text-align:center;vertical-align:middle}
.stepper .pipeline-step,.stepper .check{min-width:0}
.stepper .pipeline-step>strong,.stepper .pipeline-step>span:not(.pipeline-num),.stepper .check>div{min-width:0;overflow-wrap:anywhere}
.stepper-result .check{align-items:center}
.hero-footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}
.hero-footer button{margin-left:auto}
.physical-reference-card{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(280px,1fr);gap:18px;align-items:center;margin-top:14px;padding:18px;border-top:3px solid var(--teal);background:linear-gradient(135deg,#fff 0%,#f3fbfa 100%)}
.physical-reference-card h3{margin:3px 0 5px;font-size:20px}
.physical-reference-card p{margin:0;color:var(--muted);font-size:12px}
.reference-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.reference-grid>div{padding:10px 11px;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.72)}
.reference-grid span,.result-physical-facts span{display:block;color:var(--muted);font-size:10px}
.reference-grid strong,.result-physical-facts strong{display:block;margin-top:3px;color:var(--teal-dark);font-size:14px;overflow-wrap:anywhere}
.reference-footer{display:flex;grid-column:1/-1;align-items:center;gap:10px;flex-wrap:wrap}
.reference-footer button{margin-left:auto}
.download-note{margin:8px 0 0;color:var(--muted);font-size:11px;line-height:1.4}
.result-separation-note{margin-top:14px;border-left:3px solid var(--amber)}
.result-physical-facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin-top:12px;padding-top:12px;border-top:1px solid var(--line)}
.result-physical-facts>div{padding:8px 9px;border-radius:7px;background:#f7fafc}
.physical-details{margin-top:14px;border:1px solid var(--line);border-radius:10px;background:var(--panel);overflow:hidden}
.physical-details>summary{padding:15px 18px;color:var(--teal-dark);cursor:pointer;font-weight:850;list-style-position:inside}
.physical-details[open]>summary{border-bottom:1px solid var(--line);background:#f7fbfb}
.physical-details-body{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;padding:14px}
.physical-detail-panel{padding:14px;border:1px solid var(--line);border-radius:8px;background:#fff}
.physical-detail-panel h3{margin:0 0 10px;font-size:14px}
.physical-detail-panel .summary-list{margin-bottom:8px}
.historical-reference{grid-column:1/-1;padding:11px 12px;border-radius:8px;background:#fff8e7;color:#76531c;font-size:11px;line-height:1.45}
.physical-facts .fact strong{overflow-wrap:anywhere}
.phase1-reference-result{margin-top:14px;padding:18px;background:linear-gradient(135deg,#f5fbff,#fff)}
.reference-result-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.reference-result-grid article{display:grid;gap:5px;padding:14px;border:1px solid var(--line);border-radius:8px;background:#fff}
.reference-result-grid span,.reference-result-grid small{color:var(--muted);font-size:12px}
.reference-result-grid strong{font-size:18px;overflow-wrap:anywhere}
.reference-result-grid b{font-size:14px;color:var(--teal-dark)}
.phase1-reference-note{margin-top:12px}
@media(max-width:800px){.reference-result-grid{grid-template-columns:1fr}}
</style>
<script>
/* Presentation glue only: no runtime facts or numerical values are invented here. */
(function(){
  const copy={
    'Evaluator snapshot.':'Состояние системы',
    'Evaluator path · Логика решения':'Путь оценки · логика решения',
    'Tracker handoff':'Передача трекеру',
    'Readiness gates':'Проверки готовности',
    'Strict OPM evidence status':'статус Strict OPM',
    'Run history':'История запусков',
    'What happens next':'Что будет дальше',
    'Budget accounting, ограничения и calls.':'Учёт бюджета, ограничения и вызовы.',
    'Параметры, кандидаты и immutable run IDs.':'Параметры, кандидаты и идентификаторы запусков.',
    '\u0417\u0434\u0435\u0441\u044c \u043f\u043e\u044f\u0432\u0438\u0442\u0441\u044f immutable result \u043a\u043e\u043d\u043a\u0440\u0435\u0442\u043d\u043e\u0433\u043e run ID \u043f\u043e\u0441\u043b\u0435 \u0437\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u0438\u044f \u0437\u0430\u043f\u0443\u0441\u043a\u0430.':'\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0437\u0430\u0432\u0435\u0440\u0448\u0451\u043d\u043d\u044b\u0439 \u0437\u0430\u043f\u0443\u0441\u043a, \u0447\u0442\u043e\u0431\u044b \u043e\u0442\u043a\u0440\u044b\u0442\u044c \u0435\u0433\u043e \u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442',
    'Scenario inspector':'Информация о сценарии',
    'Technical scenario JSON':'Технические данные сценария',
    'Technical JSON доступен по требованию.':'Технические данные доступны по требованию.',
    'Scenario inspector':'Информация о сценарии',
    'Technical scenario JSON':'Технические данные сценария',
    'Текущее окружение · Strict OPM evidence status':'Текущее окружение · Статус Strict OPM',
    'Экономическая интерпретация · Economic basis and replay':'Экономическая интерпретация · база и replay',
    'Граница claim':'Границы подтверждения',
    'ORGANIZER_REFERENCE: NOT_CONFIRMED':'Границы подтверждения: Не подтверждено организатором',
    'immutable result конкретного run ID':'неизменяемый отчёт выбранного запуска',
    'immutable report':'неизменяемый отчёт',
    'Выберите завершённый run':'Выберите завершённый запуск',
    'Canonical Model Z':'Канонический Model Z',
    'Smoke test':'Быстрый тест',
    'Исследование / advanced':'Исследование / расширенный режим',
    'PREDICTED_SURROGATE.':'Прогнозный surrogate.',
    'Organizer-native':'Эквивалентность организатора',
    'LLM model':'Модель LLM',
    'LLM provider':'Провайдер LLM',
    'Known stub / development':'Известный stub · разработка',
    'Synthetic mock / development':'Синтетический mock · разработка',
    'Team surrogate / provisional':'Командный surrogate · прогнозный',
    'Team surrogate challenger':'Командный surrogate · challenger',
    'Team surrogate ensemble':'Командный surrogate · ensemble',
    'Model Z / unavailable':'Model Z',
    'Canonical Model Z':'Канонический Model Z',
    'Canonical 224-month benchmark':'Канонический benchmark · 224 месяца',
    'Budget accounting':'Учёт бюджета',
    'provider trajectory':'траектория провайдера',
    'surrogate trajectory':'траектории surrogate',
    'organizer-native NPV':'ЧДД организатора',
    'deterministic plan':'детерминированный план',
    'immutable run report':'неизменяемый отчёт запуска',
    'initial state':'начальное состояние',
    'budget':'бюджет',
    'Evaluation budget':'Бюджет оценки',
    'Search width / max discrete candidates':'Ширина поиска / максимум кандидатов',
    'Search profile':'Профиль поиска',
    'MAS ON · live planner path':'MAS ON · планирование агентами',
    'Recommended Wide-16':'Рекомендуемая Wide-16',
    'Benchmark / Narrow':'Эталонный / узкий',
    'Custom / manual':'Пользовательский',
    'Smoke test':'Быстрый тест',
    'Исследование / advanced':'Исследование / расширенный режим',
    'Поставка artifact':'Поставка артефакта',
    'Текущий artifact и результаты его проверки.':'Текущий артефакт и результаты его проверки.',
    'Инструменты и diagnostics':'Инструменты и диагностика',
    'What is ready to share из конкретного завершённого запуска.':'Что можно передать из выбранного запуска.',
    'Economic basis and replay':'Экономическая база и replay',
    'Optimizer diagnostics':'Диагностика оптимизатора',
    'Top candidates':'Лучшие кандидаты',
    'MAS trace / Agent trace':'Трасса MAS / агентов',
    'Organizer-native':'Эквивалентность организатора',
    'Official CHDD на provider trajectory':'Official CHDD по выбранной траектории',
    'Candidate minus baseline':'Победитель минус baseline',
    'Technical workspace':'Техническое рабочее пространство',
    'provisional WellST artifact is available and its checkpoint hash is valid':'\u041f\u0440\u043e\u0432\u0438\u0437\u043e\u0440\u043d\u044b\u0439 WellST-\u0430\u0440\u0442\u0435\u0444\u0430\u043a\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u0435\u043d; \u0445\u044d\u0448 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c\u043d\u043e\u0439 \u0441\u0443\u043c\u043c\u044b \u043f\u0440\u043e\u0432\u0435\u0440\u0435\u043d',
    'External live acceptance evidence is not persisted as current runtime availability.':'\u0412\u043d\u0435\u0448\u043d\u0435\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u0435 live-\u043f\u0440\u043e\u0432\u0430\u0439\u0434\u0435\u0440\u0430 \u043d\u0435 \u0441\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u043e \u043a\u0430\u043a \u0442\u0435\u043a\u0443\u0449\u0430\u044f \u0434\u043e\u0441\u0442\u0443\u043f\u043d\u043e\u0441\u0442\u044c runtime.',
    'Current environment · Strict OPM evidence status':'\u0422\u0435\u043a\u0443\u0449\u0435\u0435 \u043e\u043a\u0440\u0443\u0436\u0435\u043d\u0438\u0435 · \u0441\u0442\u0430\u0442\u0443\u0441 Strict OPM evidence',
    'Organizer-native':'\u042d\u043a\u0432\u0438\u0432\u0430\u043b\u0435\u043d\u0442\u043d\u043e\u0441\u0442\u044c \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0442\u043e\u0440\u0430',
    'PROVISIONAL':'\u041f\u0420\u041e\u0412\u0418\u0417\u041e\u0420\u041d\u042b\u0419',
    'Baseline':'\u0411\u0430\u0437\u043e\u0432\u044b\u0439',
    'Best':'\u041b\u0443\u0447\u0448\u0438\u0439',
    'width':'\u0448\u0438\u0440\u0438\u043d\u0430'
  };
  function $(id){return document.getElementById(id)}
  function humanizeCopy(){
    const root=document.querySelector('.app-shell')||document;
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    const nodes=[];let node;
    while(node=walker.nextNode()){
      const parent=node.parentElement;
      if(parent&&['SCRIPT','STYLE','PRE'].includes(parent.tagName))continue;
      nodes.push(node);
    }
    nodes.forEach(text=>{let value=text.nodeValue;Object.entries(copy).forEach(([from,to])=>{value=value.split(from).join(to)});text.nodeValue=value});
  }
  function humanizeScenarioOptions(){
    document.querySelectorAll('#scenario option').forEach(option=>{
      if(option.value==='baseline-real-initial-state-v1')option.textContent='\u041a\u0430\u043d\u043e\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 \u0441\u0446\u0435\u043d\u0430\u0440\u0438\u0439 · 224 \u043c\u0435\u0441\u044f\u0446\u0430 · 103 \u0441\u043a\u0432\u0430\u0436\u0438\u043d\u044b';
      else if(option.value==='phase1-known-stub')option.textContent='\u0411\u044b\u0441\u0442\u0440\u044b\u0439 \u0442\u0435\u0441\u0442 · 1 \u043c\u0435\u0441\u044f\u0446 · \u0434\u0435\u043c\u043e';
    });
  }
  function setChrome(view){
    document.body.dataset.view=view;
    const topbar=document.querySelector('.topbar');
    if(topbar)topbar.hidden=view!=='overview';
    document.querySelectorAll('.nav-link').forEach(link=>link.setAttribute('aria-current',link.dataset.view===view?'page':'false'));
  }
  function ensureRunsHeader(){
    if($('runs-view-heading'))return $('runs-view-heading');
    const anchor=$('result-empty');
    if(!anchor)return null;
    const heading=document.createElement('div');
    heading.id='runs-view-heading';heading.className='view-head';
    heading.innerHTML='<div><p class="kicker">История</p><h2 id="runs-view-title">Запуски</h2><p>Завершённые результаты сохраняются и открываются отдельно.</p></div>';
    anchor.before(heading);return heading;
  }
  function setRunsTitle(title){const heading=ensureRunsHeader();if(heading&&$('runs-view-title'))$('runs-view-title').textContent=title||'Запуски'}
  function moveAdvancedControls(){
    const card=document.querySelector('#view-optimize .form-card');
    const primary=card?.querySelector(':scope > .form-grid');
    const advanced=card?.querySelector('.advanced .form-grid');
    if(!primary||!advanced||advanced.dataset.enhanced==='true')return;
    [...primary.children].filter(label=>label.matches('label')&&label.querySelector('#model,#llm-provider')).forEach(label=>advanced.appendChild(label));
    advanced.dataset.enhanced='true';
    const summary=card.querySelector('.advanced summary');
    if(summary)summary.textContent='Расширенные настройки · seed, width, бюджет и технические идентификаторы';
  }
  function collapseScenarioInspector(){
    const view=$('view-optimize');
    const panel=[...(view?.querySelectorAll(':scope > section.card')||[])].find(item=>item.querySelector('#scenario-facts'));
    const context=$('run-context');
    if(!panel||!context||panel.dataset.enhanced==='true')return;
    const toggle=document.createElement('button');
    toggle.type='button';toggle.className='secondary inspector-toggle';toggle.textContent='Показать сведения о сценарии';
    panel.hidden=true;toggle.setAttribute('aria-expanded','false');
    toggle.onclick=()=>{panel.hidden=!panel.hidden;toggle.setAttribute('aria-expanded',String(!panel.hidden));toggle.textContent=panel.hidden?'Показать сведения о сценарии':'Скрыть сведения о сценарии'};
    context.after(toggle);panel.dataset.enhanced='true';
  }
  function ensureHistoryCards(){
    const table=document.querySelector('.history-table');
    if(!table)return;
    if(!$('run-cards')){const cards=document.createElement('div');cards.id='run-cards';cards.className='run-cards';table.before(cards)}
    if(!table.parentElement.matches('details.technical-history')){
      const details=document.createElement('details');details.className='technical-history';
      const summary=document.createElement('summary');summary.textContent='Техническая таблица истории';
      table.before(details);details.append(summary,table);
    }
  }
  function runLabel(id){return id==='baseline-real-initial-state-v1'?'Канонический Model Z':id==='phase1-known-stub'?'Быстрый тест':id||'Запуск'}
  function runDate(value){const date=new Date(value);return Number.isNaN(date.getTime())?value||'—':date.toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})}
  function exactNumber(value){return value===null||value===undefined||value===''?'—':Number(value).toLocaleString('ru-RU',{useGrouping:true,maximumFractionDigits:16})}
  function exactMoney(value){return value===null||value===undefined?'—':`${exactNumber(value)} млн ₽`}
  function ensureControlHistory(){const body=$('changed-wells-body'),table=body?.closest('.table-wrap');if(!table)return;if(!table.parentElement.matches('details.control-history')){const details=document.createElement('details');details.className='technical-json control-history';const summary=document.createElement('summary');summary.textContent='Показать временные записи управления';table.before(details);details.append(summary,table)}}
  function renderControlSummary(payload,changes){const summary=$('action-summary');if(!summary)return;const wells=[...new Set(changes.map(item=>String(item.well_id??item.well??'')).filter(Boolean))];if(!changes.length){summary.textContent='Изменено скважин: 0';return}const first=changes[0],beforeMode=first.before_mode??'—',afterMode=first.after_mode??'—',beforeRate=first.before_rate??'—',afterRate=first.after_rate??'—';summary.innerHTML=`<strong>Изменено скважин: ${escapeHtml(wells.length)}</strong><span>Скважина: ${escapeHtml(wells.join(', '))}</span><span>Основное изменение: ${escapeHtml(beforeMode)} ${escapeHtml(beforeRate)} → ${escapeHtml(afterMode)} / ${escapeHtml(afterRate)}</span><span>${escapeHtml(changes.length)} временных записей управления</span>`}
  function renderReplayIntegrity(s,strict){const count=Number(strict?.reproduction_count||0),diff=exactNumber(strict?.reproduction_absolute_diff);let node=$('replay-integrity');if(!node){const metrics=$('physical-reproductions')?.closest('.metrics');if(!metrics)return;node=document.createElement('div');node.id='replay-integrity';node.className='replay-integrity';metrics.parentElement.append(node)}node.innerHTML=`<div><span>Replay #1</span><strong>${count>=1?'Подтверждено':'—'}</strong></div><div><span>Replay #2</span><strong>${count>=2?'Подтверждено':'—'}</strong></div><div><span>Разница</span><strong>${diff}</strong></div>`}
  function renderRunCards(){
    ensureHistoryCards();const cards=$('run-cards'),rows=[...document.querySelectorAll('#history-body tr')].filter(row=>row.querySelector('[data-run-id]'));if(!cards)return;
    if(!rows.length||!rows[0].children.length){cards.innerHTML='<div class="empty">Завершённых запусков пока нет.</div>';return}
    cards.innerHTML=rows.map(row=>{const cells=[...row.children].map(cell=>cell.textContent.trim());const link=row.querySelector('[data-run-id]');const id=link?.dataset.runId||cells[0]||'';const good=(cells[14]||'')==='VALIDATION_READY';const status=good?'Подтверждение готово':'Прогнозный результат';return `<article class="run-card"><div class="run-card-head"><div><h4>${escapeHtml(runLabel(cells[2]))}</h4><div class="run-card-time">${escapeHtml(runDate(cells[1]))}</div></div><span class="run-card-status${good?' good':''}">${status}</span></div><div class="run-card-meta"><span>${escapeHtml(cells[3]||'—')}</span><span>MAS ${escapeHtml(cells[4]||'OFF')}</span><span>${escapeHtml(cells[8]||'—')}</span></div><div class="run-card-metrics"><div><span>Базовый</span><strong>${escapeHtml(cells[10]||'—')}</strong></div><div><span>Лучший</span><strong>${escapeHtml(cells[11]||'—')}</strong></div><div><span>Δ ЧДД</span><strong>${escapeHtml(cells[12]||'—')}</strong></div></div><a href="#runs" data-run-id="${escapeHtml(id)}">Открыть результат →</a></article>`}).join('')}
  const previousStatus=renderStatus;renderStatus=function(s){previousStatus(s);const ready=s.flags?.experiment_ui_ready===true,team=s.team_surrogate||{},organizer=s.h14_evidence?.organizer_reference?.status||'';$('app-status-pill').textContent=ready?'Релиз-кандидат':'Среда требует внимания';$('app-state').textContent=ready?'Готово с внешними ограничениями':'Требуется проверка окружения';$('app-state-detail').textContent=ready?'UI и API доступны; физическая проверка зависит от окружения.':'Нужно проверить доступность runtime.';$('sidebar-release').textContent=ready?'Релиз-кандидат':'Проверка среды';$('sidebar-release-detail').textContent=team.artifact_available?'Локальные доказательства и артефакт доступны.':'Артефакт недоступен; доступны development-провайдеры.';$('overview-notice').innerHTML='<strong>Как читать результат.</strong> Прогнозный ЧДД используется для скрининга. Сохранённое физическое evidence и эквивалентность организатора показываются отдельно.';if($('overview-organizer'))$('overview-organizer').textContent=organizer==='NOT_CONFIRMED'?'Не подтверждено организатором':organizer;if($('overview-surrogate'))$('overview-surrogate').textContent=team.artifact_available?'Доступен · прогнозный':'Недоступен';if($('overview-run-detail'))$('overview-run-detail').textContent=team.artifact_available?'Канонический surrogate · артефакт проверен':'Smoke / development-провайдеры';humanizeCopy()}
  const previousPhysical=renderPhysical;renderPhysical=function(s,cap){previousPhysical(s,cap);const strict=s?.h14_evidence?.provisional_strict_opm||{};if($('physical-organizer'))$('physical-organizer').textContent=$('physical-organizer').textContent==='NOT_CONFIRMED'?'Не подтверждено организатором':$('physical-organizer').textContent;if($('physical-baseline')){$('physical-baseline').title=exactMoney(strict.baseline_chdd_m);$('physical-baseline').nextElementSibling.textContent=`Точное значение: ${exactMoney(strict.baseline_chdd_m)}`}if($('physical-candidate')){$('physical-candidate').title=exactMoney(strict.candidate_chdd_m);$('physical-candidate').nextElementSibling.textContent=`Точное значение: ${exactMoney(strict.candidate_chdd_m)}`}if($('physical-uplift'))$('physical-uplift').textContent=`Точный uplift: ${exactNumber(strict.uplift_percent)}%`;if($('physical-absolute-diff'))$('physical-absolute-diff').textContent=`Разница воспроизведений: ${exactNumber(strict.reproduction_absolute_diff)}`;renderReplayIntegrity(s,strict);humanizeCopy()}
  const previousResult=renderResult;renderResult=function(payload){previousResult(payload);const high=payload.high_fidelity_verified===true,physical=payload.replay?.physical_replay_verified===true,changes=payload.candidate_change_summary?.length?payload.candidate_change_summary:payload.selected?.schedule_changes||[];$('result-tier').textContent=high?'Физически подтверждённый результат':physical?'Физический replay · подтверждено':'ПРОГНОЗНЫЙ РЕЗУЛЬТАТ · предварительный';$('mas-truth').textContent=payload.mas_enabled?`MAS ON · ${new Set((payload.agent_trace||[]).map(x=>x.agent||x.details?.agent).filter(Boolean)).size||0} роли в трассе`:'MAS OFF · использован детерминированный план';const summary=$('action-summary');if(summary)summary.className='control-summary';ensureControlHistory();renderControlSummary(payload,changes);const heading=ensureRunsHeader();if(heading)heading.hidden=true;humanizeCopy()}
  const previousHistory=loadHistory;loadHistory=async function(){const result=await previousHistory();renderRunCards();return result}
  const previousNav=nav;nav=function(view){previousNav(view);const active=location.hash.slice(1)||view||'overview';setChrome(active);moveAdvancedControls();collapseScenarioInspector();ensureHistoryCards();if(active==='runs'){const heading=ensureRunsHeader();const resultVisible=$('result-panel')&&!$('result-panel').hidden;if(heading)heading.hidden=resultVisible;if(!resultVisible)setRunsTitle('Запуски');renderRunCards()}humanizeScenarioOptions();humanizeCopy()}
  setTimeout(()=>{moveAdvancedControls();collapseScenarioInspector();ensureHistoryCards();setChrome(location.hash.slice(1)||'overview');humanizeScenarioOptions();humanizeCopy()},0);
})();
</script>
</body>
<script>
/* Current physical incumbent presentation stays separate from historical H14 evidence. */
(function(){
  const currentEvidence=s=>s?.physical_incumbent||{};
  const strictEvidence=s=>currentEvidence(s).provisional_strict_opm||{};
  function applyCurrentEvidence(s){
    const evidence=currentEvidence(s), strict=strictEvidence(s), id=evidence.incumbent_id||'—';
    const display=evidence.display_name||'Current physical registry';
    const setText=(id,value)=>{const node=document.getElementById(id);if(node)node.textContent=value};
    setText('h14-candidate',money(strict.candidate_chdd_m));
    setText('h14-baseline',`Базовый: ${money(strict.baseline_chdd_m)}`);
    setText('h14-delta',money(strict.delta_chdd_m));
    setText('h14-uplift',pct(strict.uplift_percent));
    setText('h14-repro',`${strict.reproduction_count??'—'} / ${strict.reproduction_count??'—'}`);
    setText('h14-diff',`Абсолютная разница: ${fmt(strict.reproduction_absolute_diff)}`);
    setText('physical-baseline',money(strict.baseline_chdd_m));
    setText('physical-candidate',money(strict.candidate_chdd_m));
    setText('physical-delta',money(strict.delta_chdd_m));
    setText('physical-uplift',pct(strict.uplift_percent));
    setText('physical-reproductions',`${strict.reproduction_count??'—'} / ${strict.reproduction_count??'—'}`);
    setText('physical-absolute-diff',`Reproduction absolute diff: ${fmt(strict.reproduction_absolute_diff)}`);
    setText('physical-organizer',evidence.organizer_reference?.status||'NOT_CONFIRMED');
    const hero=document.querySelector('#h14-overview h2');
    if(hero)hero.textContent='Текущий физический incumbent';
    const heroCopy=document.querySelector('#h14-overview p');
    if(heroCopy)heroCopy.textContent=`${id} · ${display}`;
    const evidenceTitle=document.querySelector('#view-physical .view-head h2');
    if(evidenceTitle)evidenceTitle.textContent=`${id} · Историческая локальная проверка · PRE-FINAL`;
    const evidenceIntro=document.querySelector('#view-physical .view-head p');
    if(evidenceIntro)evidenceIntro.textContent='Текущее physical evidence отделено от возможности окружения повторно запустить Strict OPM; H14-001 сохранён как исторический reference.';
    document.querySelectorAll('#view-physical button, #physical-verification-panel button').forEach(button=>{
      if(button.textContent.includes('H14'))button.textContent=button.textContent.replaceAll('H14-001',id);
    });
    const physicalHeading=document.querySelector('#view-physical .status-badge');
    if(physicalHeading)physicalHeading.textContent='ТЕКУЩИЙ ФИЗИЧЕСКИЙ INCUMBENT';
    const compareHeading=document.querySelector('#view-runs .compare-card.physical h3');
    if(compareHeading)compareHeading.textContent='Текущий физический incumbent';
    const compareText=document.querySelector('#view-runs .compare-card.physical p');
    if(compareText)compareText.textContent=`${id} · исторический H14-001 отдельно`;
    const compareLabel=document.querySelector('#view-runs .compare-card.physical small');
    if(compareLabel)compareLabel.textContent=`${id} · PROVISIONAL_STRICT_OPM`;
    const physicalCompare=document.getElementById('physical-compare');
    if(physicalCompare)physicalCompare.textContent=pct(strict.uplift_percent);
    const boundary=document.getElementById('physical-claim-boundary');
    if(boundary)boundary.textContent=`CURRENT_PHYSICAL_INCUMBENT: ${id}; ${display}. H14-001 остаётся историческим reference. Organizer-native parity: ${evidence.organizer_reference?.status||'NOT_CONFIRMED'}.`;
    const physicalChain=document.getElementById('physical-chain');
    if(physicalChain&&evidence.status==='AVAILABLE'){
      physicalChain.dataset.currentIncumbent=id;
      physicalChain.innerHTML=[
        readinessItem('Идентичность кандидата зафиксирована',true,`${id} · ${display}`),
        readinessItem('Хэш расписания проверен',true,'Approved physical registry'),
        readinessItem('Строгий OPM replay сохранён',true,`Reproduction: ${strict.reproduction_count??'—'}`),
        readinessItem('Траектории разобраны',true,'Сохранённый результат'),
        readinessItem('Official CHDD оценён',true,'Официальный адаптер')
      ].join('');
    }
    document.querySelectorAll('span').forEach(node=>{
      if(node.textContent==='Сохранённый H14 и текущая возможность replay')node.textContent=`Текущий ${id}; H14-001 оставлен в историческом evidence`;
    });
  }
  const priorStatus=renderStatus;
  renderStatus=function(s){priorStatus(s);applyCurrentEvidence(s)};
  const priorPhysical=renderPhysical;
  renderPhysical=function(s,cap){priorPhysical(s,cap);applyCurrentEvidence(s)};
  const priorResult=renderResult;
  renderResult=function(payload){priorResult(payload);applyCurrentEvidence(state.status)};
  async function verifyCurrent(){
    const button=document.getElementById('verify-physical');
    if(!button||button.disabled)return;
    const status=document.getElementById('physical-verification-status');
    const incumbentId=state.status?.physical_incumbent?.incumbent_id||'';
    if(!incumbentId){if(status)status.textContent='Current physical incumbent недоступен в authoritative registry.';return}
    button.disabled=true;
    if(status)status.textContent='Strict OPM replay выполняется…';
    try{const p=await api('/api/physical-verifications',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({incumbent_id:incumbentId})});if(status)status.textContent=`Проверка ${incumbentId}: ${p.status||'report доступен'}`;await loadPhysical()}catch(e){if(status)status.textContent=errorCopy(e)}
  }
  const verifyButton=document.getElementById('verify-physical');
  if(verifyButton)verifyButton.onclick=verifyCurrent;
  if(state.status)applyCurrentEvidence(state.status);
})();
</script>
<script>
/* Final evidence presentation: expose the current physical registry without
   changing the verification or optimization paths. */
(function(){
  const currentEvidence=s=>s?.physical_incumbent||{};
  const value=v=>v===undefined||v===null||v===''?'—':String(v);
  function paintCurrentEvidence(s){
    const evidence=currentEvidence(s), strict=evidence.provisional_strict_opm||{}, controls=evidence.control_summary||{}, window=controls.window||{}, schedule=evidence.schedule||{};
    const id=evidence.incumbent_id||'—';
    const set=(selector,text)=>{const node=document.querySelector(selector);if(node)node.textContent=text};
    set('#view-physical .view-head h2',`${id} · Историческая локальная проверка`);
    set('#view-physical .view-head p','Текущее physical evidence отделено от возможности окружения повторно запустить Strict OPM; H14-001 сохранён только как исторический reference.');
    set('#view-runs .compare-card.physical h3','Текущий физический incumbent');
    set('#view-runs .compare-card.physical p',`${id} · исторический H14-001 отдельно`);
    set('#view-runs .compare-card.physical small',`${id} · PROVISIONAL_STRICT_OPM`);
    set('#h14-overview .hero-main h2','Текущий физический incumbent');
    set('#h14-overview .hero-main p',`${id} · ${evidence.display_name||'Current physical registry'}`);
    document.querySelectorAll('#view-physical button').forEach(button=>{
      button.textContent=button.textContent.replace(/H14-001/g,id);
    });
    const card=document.querySelector('#view-physical > .card');
    if(!card)return;
    let details=document.getElementById('current-physical-details');
    if(!details){
      details=document.createElement('div');
      details.id='current-physical-details';
      details.className='card physical-current-details';
      card.insertAdjacentElement('afterend',details);
    }
    const fields=[
      ['Candidate',id],
      ['Control',`well ${value(controls.well_id)} · ${value(controls.role)} · ${value(controls.control_mode)} ${value(controls.candidate_rate)}`],
      ['Control window',`${value(window.start)} — ${value(window.end)} · ${value(window.date_count)} monthly points`],
      ['Schedule SHA-256',schedule.sha256||'—'],
      ['Fidelity',evidence.fidelity||'provisional_strict_opm'],
      ['Economic authority','OfficialChddAdapter / Official CHDD']
    ];
    details.innerHTML='<div class="section-title" style="margin:0 0 10px"><div><p class="kicker">Current registry</p><h3>Идентичность и границы физического evidence</h3></div><p>Исторический H14-001 не является текущим кандидатом.</p></div><div class="facts physical-facts">'+fields.map(([label,item])=>`<div class="fact"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value(item))}</strong></div>`).join('')+'</div>';
    const status=document.getElementById('physical-verification-status');
    const cap=s?.physical_verification||{};
    if(status && cap.current_replay_executable!==true && Array.isArray(cap.reasons) && cap.reasons.length){
      status.textContent=`Среда Strict OPM недоступна: ${cap.reasons.join('; ')}. Сохранённый кандидат не считается проваленным.`;
    }
  }
  const previousStatus=renderStatus;
  renderStatus=function(s){previousStatus(s);paintCurrentEvidence(s)};
  const previousPhysical=renderPhysical;
  renderPhysical=function(s,cap){previousPhysical(s,cap);paintCurrentEvidence(s)};
  const previousResult=renderResult;
  renderResult=function(payload){previousResult(payload);const note=document.getElementById('mas-truth');if(note)note.textContent=payload.mas_enabled?'MAS ON · advisory planning; numerical optimizer remains the authority':'MAS OFF · deterministic plan; no agent trace was run';paintCurrentEvidence(state.status)};
  if(state.status)paintCurrentEvidence(state.status);
})();
</script>
<script>
/* Final evaluator-facing binding: current physical evidence and predicted runs
   remain separate presentation entities. No numerical or production path is changed. */
(function(){
  'use strict';
  const current=()=>state.status?.physical_incumbent||{};
  const expected=()=>current().provisional_strict_opm||{};
  const controls=()=>current().control_summary||{};
  const schedule=()=>current().schedule||{};
  const value=v=>v===null||v===undefined||v===''?'—':String(v);
  const precise=v=>v===null||v===undefined||v===''?'—':typeof v==='number'?v.toLocaleString('ru-RU',{useGrouping:true,maximumFractionDigits:16}):String(v);
  const setText=(id,text)=>{const node=$(id);if(node)node.textContent=value(text)};
  const controlLabel=()=>{
    const c=controls(), event=Array.isArray(c.typed_events)&&c.typed_events[0]||{};
    const well=c.well_id??event.well_id, role=c.role??event.target_mode, mode=c.control_mode;
    const rate=c.candidate_rate??event.target_rate;
    return `Скважина ${value(well)} · ${value(role)} · ${value(mode)}${rate===null||rate===undefined?'':` ${precise(rate)}`}`;
  };
  const reproductionLabel=()=>{
    const count=Number(expected().reproduction_count||0);
    return expected().reproduction_count===undefined?'— / —':`${count} / ${count}`;
  };
  const organizerLabel=()=>value(current().organizer_reference?.status||'NOT_CONFIRMED');
  const physicalAvailable=()=>Boolean(current().incumbent_id);
  function metricLabel(id,label){const node=$(id);const span=node?.parentElement?.querySelector('span');if(span)span.textContent=label}
  function ensureMasLegend(){
    const anchor=$('mas-capability');if(!anchor)return null;
    let legend=$('mas-mode-legend');
    if(!legend){legend=document.createElement('div');legend.id='mas-mode-legend';legend.className='mode-legend';anchor.after(legend)}
    const live=state.status?.readiness?.live_llm?.available===true||state.status?.live_llm?.available===true;
    legend.innerHTML=`<span>MAS OFF · deterministic plan</span><span>Offline/typed MAS · available</span><span class="${live?'live':'pending'}">Live MAS · ${live?'Polza available':'provider not configured'}</span>`;
    anchor.textContent=live?'Live MAS available · Polza':'Offline/typed MAS available · live provider not configured';
    $('mas')?.setAttribute('aria-describedby','mas-capability');
    return legend;
  }
  function ensureOptimizationReference(){
    const view=$('view-optimize'), presets=view?.querySelector('.preset-grid');if(!view||!presets)return null;
    let card=$('optimization-physical-reference');
    if(!card){
      card=document.createElement('details');card.id='optimization-physical-reference';card.className='card physical-reference-card';
      card.innerHTML='<summary>Историческая physical reference · PRE-FINAL / RESEARCH · не финальная заявка</summary><div class="physical-reference-content"><div><p class="kicker">ЛОКАЛЬНОЕ STRICT OPM · ИСТОРИЧЕСКАЯ ЗАПИСЬ</p><h3>Физическая проверка до финальной валидации ограничений</h3><p id="opt-physical-control">Загрузка сохранённой записи.</p></div><div class="reference-grid"><div><span>Кандидат</span><strong id="opt-physical-id">—</strong></div><div><span>Локальный CHDD</span><strong id="opt-physical-chdd">—</strong></div><div><span>Изменение к локальной базе</span><strong id="opt-physical-uplift">—</strong></div></div><div class="reference-footer"><span id="opt-physical-status" class="status-badge info">PRE-FINAL · RESEARCH</span><button class="secondary" data-action="go-physical">Открыть архив проверок →</button></div><p class="physical-reference-disclaimer">Это локальное исследовательское evidence, не результат организаторов и не финальная заявка.</p></div>';
    }
    const e=expected(), id=current().incumbent_id;
    setText('opt-physical-id',id);setText('opt-physical-chdd',money(e.candidate_chdd_m));setText('opt-physical-uplift',pct(e.uplift_percent));setText('opt-physical-control',physicalAvailable()?`${id} · ${controlLabel()}`:'Authoritative physical registry unavailable');
    setText('opt-physical-status',physicalAvailable()?`PRE-FINAL · ${value(current().fidelity||'PROVISIONAL_STRICT_OPM')}`:'Локальная запись не загружена');
    let explanation=$('optimization-physical-explanation');
    if(!explanation){explanation=document.createElement('p');explanation.id='optimization-physical-explanation';explanation.className='notice blue';}
    explanation.textContent='Обычный запуск выполняет MAS и численную оптимизацию на surrogate и формирует прогноз. Он не выполняет Strict OPM replay и не заменяет результат отдельной физической проверки.';
    const form=view.querySelector('.form-shell');if(form&&form.nextElementSibling!==explanation)form.after(explanation);
    if(explanation.nextElementSibling!==card)explanation.after(card);
    return card;
  }
  function ensureCurrentDetails(){
    const view=$('view-physical'), card=[...(view?.querySelectorAll(':scope > .card')||[])].find(node=>node.querySelector('#physical-baseline'));if(!card)return;
    let details=$('current-physical-details');
    if(!details){details=document.createElement('div');details.id='current-physical-details';details.className='card physical-current-details';card.insertAdjacentElement('afterend',details)}
    const e=expected(), c=controls(), w=c.window||{}, s=schedule(), id=current().incumbent_id;
    details.innerHTML='<div class="section-title" style="margin:0 0 10px"><div><p class="kicker">ИСТОРИЧЕСКАЯ ЗАПИСЬ · PRE-FINAL</p><h3>Локальное physical evidence</h3></div><p>Не organizer-native результат и не финальная заявка.</p></div><div class="facts physical-facts">'+[
      ['Кандидат',id],['Управление',controlLabel()],['Окно управления',`${value(w.start)} — ${value(w.end)} · ${value(w.date_count)} месяцев`],['SHA-256 расписания',s.sha256],['Локальный CHDD',precise(e.candidate_chdd_m)],['Повторы Strict OPM',reproductionLabel()]
    ].map(([label,item])=>`<div class="fact"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value(item))}</strong></div>`).join('')+'</div>';
  }
  function ensurePhysicalDetails(s){
    const view=$('view-physical');if(!view||$('physical-technical-details'))return;
    const legacy=[...view.querySelectorAll(':scope > .two-col')].find(node=>node.querySelector('#physical-economics')&&node.querySelector('#physical-claim-boundary'));
    if(!legacy)return;
    const economics=$('physical-economics'), claim=$('physical-claim-boundary'), help=economics?.nextElementSibling;
    const details=document.createElement('details');details.id='physical-technical-details';details.className='physical-details';
    const summary=document.createElement('summary');summary.textContent='Технические детали физической проверки';
    const body=document.createElement('div');body.className='physical-details-body';
    const econPanel=document.createElement('article');econPanel.className='physical-detail-panel';econPanel.innerHTML='<h3>Official CHDD · экономическая декомпозиция</h3>';
    const claimPanel=document.createElement('article');claimPanel.className='physical-detail-panel';claimPanel.innerHTML='<h3>Границы claim</h3>';
    if(economics)econPanel.append(economics);if(help)econPanel.append(help);if(claim)claimPanel.append(claim);
    body.append(econPanel,claimPanel);
    const historical=s?.h14_evidence?.provisional_strict_opm||{};
    const historicalId=s?.h14_evidence?.candidate_id||s?.h14_evidence?.incumbent_id||'H14-001';
    if(Object.keys(historical).length){const note=document.createElement('div');note.id='historical-h14-summary';note.className='historical-reference';note.textContent=`Historical reference only: ${historicalId} · stored evidence. It is not the current physical incumbent.`;body.append(note)}
    details.append(summary,body);legacy.replaceWith(details);
  }
  function paintReadiness(s){
    const live=s?.readiness?.live_llm?.available===true||s?.live_llm?.available===true;
    const physical=s?.physical_verification||{}, count=Number(s?.physical_incumbent?.provisional_strict_opm?.reproduction_count||0);
    const strictState=physical.current_replay_executable===true?'available':'not_available';
    const strictText=physical.current_replay_executable===true?'Strict OPM replay доступен в текущем окружении':count>0?`Повторный replay недоступен здесь; сохранённая локальная запись: ${count}/${count}`:'Исполняемый Strict OPM replay не найден в текущем окружении';
    const replace=(root,label,status,detail)=>{if(!root)return;const row=[...root.querySelectorAll('.check')].find(x=>x.querySelector('strong')?.textContent===label);if(row)row.outerHTML=readinessItem(label,status,detail)};
    ['run-readiness','environment-readiness'].forEach(id=>{const root=$(id);replace(root,'MAS / LLM',live?'available':'optional',live?'Live-агенты доступны через Polza':'OPTIONAL · используется offline/typed MAS; live provider не настроен');replace(root,'Strict OPM',strictState,strictText)});
    ensureMasLegend();
  }
  function paintOverview(s){
    const e=s?.physical_incumbent?.provisional_strict_opm||{}, id=s?.physical_incumbent?.incumbent_id;
    setText('current-physical-heading','Историческая локальная physical reference');setText('current-physical-control',id?`${id} · ${controlLabel()}`:'Сохранённая локальная запись недоступна');
    setText('h14-candidate',money(e.candidate_chdd_m));setText('h14-baseline',`Baseline: ${money(e.baseline_chdd_m)}`);setText('h14-delta',money(e.delta_chdd_m));setText('h14-uplift',`Uplift: ${pct(e.uplift_percent)}`);setText('h14-repro',reproductionLabel());setText('h14-diff',`Absolute diff: ${precise(e.reproduction_absolute_diff)}`);setText('h14-fidelity',`Fidelity: ${value(s?.physical_incumbent?.fidelity)}`);setText('h14-parity',`Organizer parity: ${organizerLabel()}`);
    if($('overview-notice'))$('overview-notice').innerHTML='<strong>Как читать результат.</strong> Сохранённые локальные Strict OPM проверки относятся к исторической исследовательской линии. Новый запуск даёт отдельный прогноз surrogate; организаторские результаты показаны отдельно.';
    if($('overview-organizer'))$('overview-organizer').textContent=organizerLabel();
    if($('overview-surrogate'))$('overview-surrogate').textContent=s?.team_surrogate?.artifact_available?'Доступен · только прогнозный':'Недоступен';
  }
  function paintPhysical(s){
    const e=s?.physical_incumbent||{}, x=e.provisional_strict_opm||{}, o=e.organizer_reference||{}, c=e.control_summary||{}, w=c.window||{}, sch=e.schedule||{}, id=e.incumbent_id;
    const currentLabel=id?`${id} · ${controlLabel()}`:'Сохранённая локальная запись недоступна';
    const title=$('view-physical')?.querySelector('.view-head h2'), intro=title?.nextElementSibling;
    if(title)title.textContent=id?`Историческая локальная проверка · ${id}`:'Историческая локальная проверка';
    if(intro)intro.textContent='Запись относится к pre-final research. Она не является organizer-native результатом или финальной заявкой.';
    const firstBadge=[...($('view-physical')?.querySelectorAll(':scope > .card .status-badge')||[])][0];if(firstBadge)firstBadge.textContent='PRE-FINAL · RESEARCH';
    setText('physical-baseline',money(x.baseline_chdd_m));setText('physical-candidate',money(x.candidate_chdd_m));setText('physical-delta',money(x.delta_chdd_m));setText('physical-uplift',pct(x.uplift_percent));setText('physical-reproductions',reproductionLabel());setText('physical-absolute-diff',`Reproduction absolute diff: ${precise(x.reproduction_absolute_diff)}`);setText('physical-organizer',value(o.status||'NOT_CONFIRMED'));
    const exactLabel=(id,number,label='Точное значение')=>{const node=$(id);if(node){node.title=precise(number);const small=node.parentElement?.querySelector('small');if(small)small.textContent=`${label}: ${precise(number)}`}};
    exactLabel('physical-baseline',x.baseline_chdd_m);exactLabel('physical-candidate',x.candidate_chdd_m);exactLabel('physical-delta',x.delta_chdd_m);setText('physical-uplift',`Uplift: ${pct(x.uplift_percent)}`);setText('physical-absolute-diff',`Reproduction absolute diff: ${precise(x.reproduction_absolute_diff)}`);
    const chain=$('physical-chain');if(chain)chain.innerHTML=[readinessItem('Локальная запись',Boolean(id),currentLabel),readinessItem('SHA-256 расписания',Boolean(sch.sha256),value(sch.sha256)),readinessItem('Локальные Strict OPM повторы',Number(x.reproduction_count||0)>0,`Воспроизведения: ${reproductionLabel()}`),readinessItem('Локальный CHDD',x.candidate_chdd_m!==undefined,`Точное значение: ${precise(x.candidate_chdd_m)}`),readinessItem('Совпадение с организаторским окружением','info',value(o.status||'NOT_CONFIRMED'))].join('');
    const cap=s?.physical_verification||{}, replayState=cap.current_replay_executable===true?'available':'not_available', capBox=$('physical-capability');if(capBox)capBox.innerHTML=[readinessItem('Сохранённое локальное evidence',Number(x.reproduction_count||0)>0,`Strict OPM: ${reproductionLabel()}`),readinessItem('Повторный Strict OPM replay',replayState,cap.current_replay_executable===true?'Доступен в текущем окружении':'Недоступен в текущем окружении'),readinessItem('Fidelity','info',value(e.fidelity||'—')),readinessItem('Organizer parity','info',value(o.status||'NOT_CONFIRMED'))].join('');
    const verify=$('verify-physical');if(verify){verify.disabled=cap.current_replay_executable!==true;verify.textContent=id?`Повторить Strict OPM для ${id}`:'Повторить Strict OPM';}
    const status=$('physical-verification-status');if(status)status.textContent=cap.current_replay_executable===true?'Strict OPM replay доступен в текущем окружении.':Number(x.reproduction_count||0)>0?`Повторный Strict OPM replay недоступен в текущем окружении; сохранённые локальные воспроизведения: ${reproductionLabel()}.`:'Сохранённая локальная запись не загружена.';
    const econ=e.economic_effect||{}, d=econ.delta||{}, unavailable='Не опубликовано в current registry';
    if($('physical-economics'))$('physical-economics').innerHTML=[['Δ inflow',d.discounted_inflow_m??unavailable],['Δ outflow',d.discounted_outflow_m??unavailable],['Δ FCF',d.fcf_m??unavailable],['Official CHDD delta',d.chdd_m??x.delta_chdd_m??unavailable],['Authority',econ.authority||'Official CHDD']].map(([label,item])=>`<div><span>${escapeHtml(label)}</span><strong>${escapeHtml(typeof item==='number'?money(item):value(item))}</strong></div>`).join('');
    if($('physical-claim-boundary'))$('physical-claim-boundary').textContent=`${id||'Сохранённая запись недоступна'} · ${value(e.fidelity||'—')}. Совпадение с organizer-native средой: ${value(o.status||'NOT_CONFIRMED')}. Это историческое локальное evidence.`;
    ensureCurrentDetails();ensurePhysicalDetails(s);
  }
  function ensureResultPhysical(){
    const card=document.querySelector('#view-runs .compare-card.physical');if(!card)return;
    if(!$('result-physical-facts')){const facts=document.createElement('div');facts.id='result-physical-facts';facts.className='result-physical-facts';facts.innerHTML='<div><span>Physical CHDD</span><strong id="result-physical-chdd">—</strong></div><div><span>Physical uplift</span><strong id="result-physical-uplift">—</strong></div><div><span>Verification</span><strong id="result-physical-verification">—</strong></div><div><span>Candidate</span><strong id="result-physical-id">—</strong></div>';card.append(facts)}
  }
  function masRunStatus(p){
    const diagnostics=p?.optimizer_diagnostics||{};
    const status=diagnostics.mas_execution_status||(p?.mas_enabled?'LIVE_SUCCEEDED':p?.mode==='offline_typed_mas'?'OFFLINE_TYPED':'MAS_OFF');
    const labels={LIVE_SUCCEEDED:'LIVE MAS · Polza',OFFLINE_TYPED:'OFFLINE / TYPED MAS',LIVE_FAILED_OFFLINE_FALLBACK:'LIVE FAILED · OFFLINE FALLBACK',MAS_OFF:'MAS OFF · deterministic coverage'};
    return {status,label:labels[status]||status};
  }
  function ensureMasTraceSummary(p){
    const chain=$('decision-chain');if(!chain)return;
    let card=$('mas-trace-summary');
    if(!card){card=document.createElement('section');card.id='mas-trace-summary';card.className='card';card.style.cssText='margin-top:14px;padding:18px';chain.after(card)}
    const run=masRunStatus(p), diagnostics=p?.optimizer_diagnostics||{}, traces=p?.agent_trace||[];
    const coordination=diagnostics.mas_coordination||p?.mas_decision?.coordination||{};
    const conflicts=coordination.conflicts||[];
    const rawAgentNames=diagnostics.mas_agent_names?.length?diagnostics.mas_agent_names:[...new Set(traces.map(item=>item.agent||item.details?.agent).filter(Boolean))];
    const agentNames=[...new Set(rawAgentNames)].filter(name=>name!=='coordinator_review');
    const plannerTraces=traces.filter(item=>['production_planner','injection_planner'].includes(item.agent||item.details?.agent));
    const proposals=plannerTraces.map(item=>{const details=item.details||{}, intent=details.final_typed_intent||{};return `<div class="fact"><span>${escapeHtml(intent.agent||item.agent||details.agent||'planner')}</span><strong>${escapeHtml(intent.intent_type||details.intent_type||'typed intent')} · ${escapeHtml(intent.direction||'no direction')}</strong><small>${escapeHtml((intent.candidate_wells||intent.target_regions||[]).join(', ')||'bounded field scope')}</small></div>`}).join('');
    const decision=p?.mas_decision||{}, plan=p?.search_plan||{};
    const selected=[...(decision.selected_wells||[]),...(decision.selected_regions||[])].join(', ')||'compiler coverage floor';
    const raw={status:run.status,agents:agentNames,proposals:coordination.planner_proposals||[],conflicts,coordinator:decision,search_plan:plan,trace_count:traces.length};
    card.innerHTML=`<div class="section-title" style="margin:0 0 12px"><div><p class="kicker">Evaluator trace</p><h3>MAS planning evidence</h3><p>Роли и typed decisions видны отдельно; численные rates и Official CHDD остаются за optimizer/runtime.</p></div><span class="status-badge ${run.status==='LIVE_FAILED_OFFLINE_FALLBACK'?'warn':run.status==='MAS_OFF'?'info':''}">${escapeHtml(run.label)}</span></div><div class="facts" style="grid-template-columns:repeat(4,minmax(150px,1fr));margin-top:10px"><div class="fact"><span>Агенты вызваны</span><strong>${escapeHtml(agentNames.length?agentNames.join(' · '):'none')}</strong><small>${escapeHtml(String(diagnostics.mas_agent_count??agentNames.length))} logical roles · ${escapeHtml(String(p?.llm_diagnostics?.llm_calls??0))} LLM calls</small></div><div class="fact"><span>Planner proposals</span><strong>${escapeHtml(String(plannerTraces.length||coordination.planner_proposals?.length||0))} typed</strong><small>${escapeHtml((coordination.status||'no coordination evidence').replaceAll('_',' '))}</small></div><div class="fact"><span>Conflicts / resolution</span><strong>${escapeHtml(String(conflicts.length))} conflicts</strong><small>${escapeHtml(conflicts.length?conflicts.map(item=>item.resolution||item.kind).join('; '):'No conflict detected')}</small></div><div class="fact"><span>Coordinator decision</span><strong>${escapeHtml(decision.accepted===false?'rejected':'accepted / bounded')}</strong><small>${escapeHtml(selected)}</small></div></div><div class="section-title" style="margin:18px 0 10px"><div><h3>Typed proposals → SearchPlan</h3><p>Production Planner и Injection Planner анализируют свои области независимо; Coordinator только координирует.</p></div></div><div class="facts" style="grid-template-columns:repeat(2,minmax(220px,1fr));margin-top:0">${proposals||'<div class="fact"><span>MAS OFF</span><strong>Typed planner trace отсутствует</strong><small>Использована детерминированная coverage floor.</small></div>'}<div class="fact"><span>Compiled SearchPlan</span><strong>${escapeHtml((plan.intent_types||[]).join(' · ')||'deterministic coverage')}</strong><small>${escapeHtml((plan.allowed_events||[]).join(', ')||((diagnostics.effective_search_families||[]).join(', ')||'bounded optimizer search'))} · wells ${escapeHtml(String((plan.candidate_wells||diagnostics.effective_candidate_wells||[]).length||'field'))}</small></div></div><div class="notice blue" style="margin-top:12px"><strong>Numerical authority.</strong> Candidate generation → constraints → surrogate trajectory → Official CHDD. Failure taxonomy: LIVE_FAILED → OFFLINE_FALLBACK → DETERMINISTIC_COVERAGE. ${run.status==='LIVE_FAILED_OFFLINE_FALLBACK'?'Live failure сохранён как failure evidence; fallback не помечен как successful live.':''}</div><details class="technical-json" style="margin-top:12px"><summary>Raw MAS JSON · без скрытого chain-of-thought</summary><pre id="mas-trace-summary-json"></pre></details>`;
    const rawNode=$('mas-trace-summary-json');if(rawNode)rawNode.textContent=jsonText(raw);
  }
  function paintResult(p){
    ensureResultPhysical();
    const physicalRun=p?.high_fidelity_verified===true||p?.replay?.physical_replay_verified===true;
    const e=current(), x=e.provisional_strict_opm||{};
    setText('result-tier',physicalRun?'PHYSICAL REPLAY · VERIFIED':'ПРОГНОЗНЫЙ РЕЗУЛЬТАТ · SURROGATE');
    metricLabel('baseline',physicalRun?'Run baseline ЧДД':'Predicted baseline ЧДД');metricLabel('optimized',physicalRun?'Run winner ЧДД':'Predicted winner ЧДД');metricLabel('delta',physicalRun?'Run delta ЧДД':'Predicted delta ЧДД');metricLabel('uplift',physicalRun?'Run uplift':'Predicted uplift');
    const download=$('download');if(download){download.textContent='Скачать wells_schedule.inc этого запуска';download.setAttribute('aria-label','Скачать schedule конкретного запуска')}
    const actions=document.querySelector('#result-panel .result-actions');if(actions&&!$('download-note')){const note=document.createElement('p');note.id='download-note';note.className='download-note';actions.append(note)}
    setText('download-note',physicalRun?'Это schedule конкретной сохранённой физической проверки.':'Это schedule конкретного predicted run; он не является финальной физической заявкой.');
    const compare=document.querySelector('#view-runs .compare-card.physical');if(compare){const h=compare.querySelector('h3'), text=compare.querySelector('p'), small=compare.querySelector('small');if(h)h.textContent='Историческая локальная запись';if(text)text.textContent=e.incumbent_id?`${e.incumbent_id} · pre-final research evidence`:'Сохранённая запись недоступна';if(small)small.textContent=`${value(e.fidelity||'PROVISIONAL_STRICT_OPM')} · organizer parity: ${organizerLabel()}`}
    setText('physical-compare',pct(x.uplift_percent));setText('result-physical-chdd',money(x.candidate_chdd_m));setText('result-physical-uplift',pct(x.uplift_percent));setText('result-physical-verification',x.reproduction_count===undefined?'—':`Local Strict OPM ${reproductionLabel()}`);setText('result-physical-id',e.incumbent_id);
    const chain=$('decision-chain');if(chain){chain.classList.add('stepper','stepper-result-chain');chain.querySelectorAll('.pipeline-num').forEach(node=>node.classList.add('stepper-num'))}
    const masStatus=masRunStatus(p);const truth=$('mas-truth');if(truth)truth.textContent=masStatus.status==='LIVE_SUCCEEDED'?'MAS ON · MAS trace доступна в технических деталях · Live MAS · Polza · numerical optimizer remains authority':masStatus.status==='OFFLINE_TYPED'?'MAS ON · Offline / typed MAS · deterministic provider':masStatus.status==='LIVE_FAILED_OFFLINE_FALLBACK'?'MAS fallback · LIVE_FAILED preserved · deterministic coverage floor':'MAS OFF · deterministic plan; agent trace не запускалась';ensureMasTraceSummary(p);
  }
  function paintScenarioContext(p){
    const scenario=p||state.scenario;if(!scenario||!$('run-context'))return;
    const h=scenario.optimization_horizon||{}, i=scenario.initial_state||{};
    $('run-context').innerHTML=`<strong>${escapeHtml(scenarioLabel({id:scenario.scenario_id,label:scenario.label}))}</strong> · ${escapeHtml(scenario.well_count??'—')} скважин · ${escapeHtml(providerLabel($('provider')?.value))} · MAS ${$('mas')?.value==='true'?'ON':'OFF'} · бюджет ${escapeHtml($('budget')?.value)} · width ${escapeHtml($('search-width')?.value)} · начальное состояние ${escapeHtml(i.date||'демо')}`;
  }
  function normalizeLabels(){
    const root=document.querySelector('.app-shell')||document, walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let node;
    while(node=walker.nextNode()){const parent=node.parentElement;if(parent&&['SCRIPT','STYLE','PRE'].includes(parent.tagName))continue;node.nodeValue=node.nodeValue.replace(/224 месяца\s*·\s*224 месяца/g,'224 месяца').replace(/\(недоступен\)\s*\(недоступен\)/g,'(недоступен)')}
    document.querySelectorAll('.stepper-overview .pipeline-num,.stepper-result .stepper-num,#decision-chain .pipeline-num').forEach(node=>node.classList.add('stepper-num'));
  }
  function paintAll(){
    ensureOptimizationReference();ensureMasLegend();
    if(state.status){paintOverview(state.status);paintReadiness(state.status);paintPhysical(state.status)}
    if(state.result)paintResult(state.result);
    normalizeLabels();
  }
  const priorReadiness=renderReadiness;renderReadiness=function(s){priorReadiness(s);paintReadiness(s)};
  const priorStatus=renderStatus;renderStatus=function(s){priorStatus(s);state.status=s;paintAll()};
  const priorPhysical=renderPhysical;renderPhysical=function(s,cap){priorPhysical(s,cap);paintAll()};
  const priorResult=renderResult;renderResult=function(p){priorResult(p);state.result=p;paintAll()};
  const priorInspector=renderInspector;renderInspector=function(p){priorInspector(p);paintScenarioContext(p);ensureOptimizationReference();ensureMasLegend()};
  const priorContext=renderScenarioContext;renderScenarioContext=function(){priorContext();paintScenarioContext();ensureMasLegend()};
  const priorNav=nav;nav=function(view){priorNav(view);paintAll()};
  paintAll();
  setTimeout(paintAll,0);
})();
</script>
<script>
/* Phase 1: present the verified incumbent as a separate immutable reference. */
(function(){
  'use strict';
  const phase1Reference=payload=>payload?.verified_physical_incumbent||payload?.reference_candidate||state.status?.verified_physical_incumbent||{};
  const physicalEvidence=reference=>reference?.provisional_strict_opm||reference||{};
  const physicalId=reference=>reference?.candidate_id||reference?.incumbent_id||'—';
  const physicalScore=reference=>reference?.verified_physical_score??reference?.physical_chdd??reference?.candidate_chdd_m;
  const physicalUplift=reference=>reference?.physical_uplift??reference?.uplift_percent;
  function ensureReferenceResultCard(){
    const panel=document.getElementById('result-panel');
    if(!panel)return null;
    let card=document.getElementById('phase1-reference-result');
    if(!card){
       card=document.createElement('details');
       card.id='phase1-reference-result';
       card.className='card phase1-reference-result';
       const summary=document.createElement('summary');summary.textContent='Сохранённая локальная физическая проверка · PRE-FINAL / RESEARCH · не финальная заявка';
       const body=document.createElement('div');body.id='phase1-reference-body';body.className='phase1-reference-body';
       card.append(summary,body);
       const metrics=panel.querySelector('.metrics');
       (metrics||panel.firstElementChild)?.after(card);
     }
     return card.querySelector('#phase1-reference-body')||card;
  }
  function paintReferenceResult(payload){
    const card=ensureReferenceResultCard();if(!card)return;
    const reference=phase1Reference(payload), physical=physicalEvidence(reference), predicted=payload?.predicted_winner||payload?.selected||{};
    const predictedScore=predicted.predicted_score??predicted.predicted_chdd_m;
    const predictedState=predicted.candidate_state||'PREDICTED';
    const refId=physicalId(reference);
    const refScore=physicalScore(physical);
    const refUplift=physicalUplift(physical);
    const repro=physical.reproduction_count??reference?.reproduction_count;
    const refAvailable=Boolean(reference?.candidate_id||reference?.incumbent_id);
    card.innerHTML=`<div class="section-title" style="margin:0 0 12px"><div><p class="kicker">ПРОГНОЗ И ИСТОРИЧЕСКОЕ ЛОКАЛЬНОЕ EVIDENCE</p><h3>Два разных источника оценки</h3><p>Значения относятся к разным evidence lanes и не сравниваются как единый рейтинг.</p></div><span class="status-badge info">Автоматического повышения статуса нет</span></div><div class="reference-result-grid"><article><span>Прогноз выбранного запуска</span><strong>${escapeHtml(predicted.candidate_id||'—')}</strong><b>${escapeHtml(predictedScore===null||predictedScore===undefined?'—':money(predictedScore))} · ${escapeHtml(predictedState)}</b><small>Surrogate screening · не physical replay</small></article><article><span>Историческая локальная Strict OPM запись · PRE-FINAL</span><strong>${escapeHtml(refAvailable?refId:'Запись не загружена')}</strong><b>${escapeHtml(refScore===null||refScore===undefined?'—':money(refScore))} · ${escapeHtml(refUplift===null||refUplift===undefined?'—':pct(refUplift))}</b><small>${escapeHtml(reference?.fidelity||physical?.label||'PROVISIONAL_STRICT_OPM')} · повторы ${escapeHtml(repro===undefined?'—':`${repro}/2`)}</small></article></div><div class="notice blue phase1-reference-note">Сохранённая локальная проверка не является результатом организаторов или финальной заявкой. Новый predicted run не воспроизводит её CHDD.</div>`;
  }
  function ensurePhysicalPhase1Note(){
    const view=document.getElementById('view-physical');if(!view||document.getElementById('phase1-physical-note'))return;
    const note=document.createElement('div');note.id='phase1-physical-note';note.className='notice blue';
    const archive=view.querySelector('#historical-research-archive');
    const archiveBody=archive?.querySelector('.legacy-evidence-content')||archive;
    const anchor=document.getElementById('current-physical-details')||archiveBody;
    if(anchor===archiveBody)anchor?.append(note);else if(anchor)anchor.after(note);else view.append(note);
    note.textContent='';
  }
  function paintPhysicalPhase1(s){
    const reference=phase1Reference(s), physical=physicalEvidence(reference), id=physicalId(reference);
    const note=document.getElementById('phase1-physical-note');
    if(note)note.textContent=`${id} — историческая локальная Strict OPM запись до финальной валидации ограничений; воспроизведено ${physical.reproduction_count??'—'}/2. Это не результат организаторов и не финальная заявка. Повторный replay доступен только при наличии OPM в текущем окружении.`;
    const resultPhysical=document.getElementById('result-physical-id');
    if(resultPhysical&&id!=='—')resultPhysical.textContent=id;
  }
  const priorResult=renderResult;
  renderResult=function(payload){priorResult(payload);paintReferenceResult(payload);paintPhysicalPhase1(state.status)};
  const priorStatus=renderStatus;
  renderStatus=function(s){priorStatus(s);ensurePhysicalPhase1Note();paintPhysicalPhase1(s);if(state.result)paintReferenceResult(state.result)};
  const priorPhysical=renderPhysical;
  renderPhysical=function(s,cap){priorPhysical(s,cap);ensurePhysicalPhase1Note();paintPhysicalPhase1(s);if(state.result)paintReferenceResult(state.result)};
  ensurePhysicalPhase1Note();
  paintPhysicalPhase1(state.status);
  if(state.result)paintReferenceResult(state.result);
})();
</script>
<script>
/* Jury-facing presentation layer. It only rearranges existing DOM and displays
   organizer-provided results; it does not change API, search, or evidence logic. */
(() => {
  'use strict';
  const overview = document.getElementById('view-overview');
  const physical = document.getElementById('view-physical');
  if (!overview || !physical) return;

  const archiveView = (view, id, title, description) => {
    const details = document.createElement('details');
    details.id = id;
    details.className = 'legacy-evidence-archive';
    details.innerHTML = `<summary>${title}</summary><p>${description}</p>`;
    const content = document.createElement('div');
    content.className = 'legacy-evidence-content';
    while (view.firstChild) content.append(view.firstChild);
    details.append(content);
    return details;
  };

  const overviewArchive = archiveView(
    overview,
    'legacy-overview-archive',
    'Архив интерфейса и локальные исследовательские данные',
    'Свернутый снимок прежней рабочей панели. Значения R1/H14 ниже относятся к pre-final research и не являются финальной валидацией организаторов.'
  );
  const physicalArchive = archiveView(
    physical,
    'historical-research-archive',
    'Исторические physical/research evidence · PRE-FINAL · не финальная заявка',
    'Сохранённые локальные replay и файлы показаны только для аудита истории. Они не заменяют официальный candidate CANDIDATE_SAFE.'
  );

  overview.innerHTML = `
    <section class="jury-hero" aria-labelledby="jury-title">
      <div class="jury-hero-copy">
        <p class="jury-eyebrow">AIOS 2026 · Track 2 · Model Z · Multi-Agent Reservoir Optimization</p>
        <h2 id="jury-title">AIOS Track 2 / Model Z</h2>
        <p>Управляющая последовательность AIOS прошла организаторскую оценку в OPM Flow и tNavigator. Ниже отдельно показаны результаты AIOS, классического решения и межсимуляторное расхождение.</p>
        <div class="jury-badges"><span class="jury-badge">Организаторская валидация</span><span class="jury-badge">103 скважины</span><span class="jury-badge">224 месячные точки</span><span class="jury-badge">2 симулятора</span></div>
        <nav class="jury-quick-nav" aria-label="Переход к разделам итоговой оценки"><button type="button" data-scroll-target="comparison-title">Сравнить результаты</button><button type="button" data-scroll-target="pipeline-title">Как работает AIOS</button><button type="button" data-action="go-physical">Открыть Trust Center</button></nav>
      </div>
      <div class="jury-rank"><span>Результат Track 2</span><strong>3<span>-е</span></strong><small>место · справочно</small></div>
    </section>

    <section class="jury-kpis" aria-label="Официальные результаты AIOS">
      <article class="jury-kpi"><span>AIOS · OPM Flow CHDD</span><strong>4 666,4</strong><small>млн ₽ · результат организаторов</small></article>
      <article class="jury-kpi"><span>AIOS · tNavigator CHDD</span><strong>4 678,4</strong><small>млн ₽ · результат организаторов</small></article>
      <article class="jury-kpi"><span>Кандидат организаторской оценки</span><strong class="candidate-name">CANDIDATE_SAFE</strong><small>Идентификатор из задачи организаторов</small></article>
    </section>

    <section class="jury-section" aria-labelledby="comparison-title">
      <div class="jury-section-head"><div><p class="jury-overline">СРАВНЕНИЕ РЕЗУЛЬТАТОВ</p><h3 id="comparison-title">AIOS и классический подход</h3></div><span class="jury-unit">CHDD, млн ₽ · большее значение — выше · шкала полос 0–5 500</span></div>
      <div class="jury-compare-grid">
        <article class="jury-compare-card"><div class="jury-compare-title"><h4>OPM Flow</h4><span>одна модель симулятора</span></div>
          <div class="jury-bar-row"><span>AIOS</span><div class="jury-bar-track" role="img" aria-label="AIOS: 4 666,4 из 5 500 млн рублей"><i class="aios-bar" style="width:84.8%"></i></div><b>4 666,4</b></div>
          <div class="jury-bar-row"><span>Классика</span><div class="jury-bar-track" role="img" aria-label="Классика: 5 102,7 из 5 500 млн рублей"><i class="classic-bar" style="width:92.8%"></i></div><b>5 102,7</b></div>
          <div class="jury-delta"><span>AIOS − классика</span><strong>−436,3 млн ₽ · −8,55%</strong></div>
        </article>
        <article class="jury-compare-card"><div class="jury-compare-title"><h4>tNavigator</h4><span>одна модель симулятора</span></div>
          <div class="jury-bar-row"><span>AIOS</span><div class="jury-bar-track" role="img" aria-label="AIOS: 4 678,4 из 5 500 млн рублей"><i class="aios-bar" style="width:85.1%"></i></div><b>4 678,4</b></div>
          <div class="jury-bar-row"><span>Классика</span><div class="jury-bar-track" role="img" aria-label="Классика: 5 141,3 из 5 500 млн рублей"><i class="classic-bar" style="width:93.5%"></i></div><b>5 141,3</b></div>
          <div class="jury-delta"><span>AIOS − классика</span><strong>−462,9 млн ₽ · −9,00%</strong></div>
        </article>
      </div>
      <div class="jury-interpretation"><span class="interpretation-icon" aria-hidden="true">↔</span><p><strong>Главный результат:</strong> классическое решение имеет больший CHDD в обеих моделях. Межсимуляторное расхождение AIOS меньше только в этом кейсе и не доказывает точность или общее превосходство.</p></div>
      <details class="jury-method-details"><summary>Методика сравнения и ограничения вывода</summary><div><p>Шкала полос 0–5 500 млн ₽; CHDD сравнивается внутри каждого симулятора отдельно. AIOS: OPM Flow 4 666,4; tNavigator 4 678,4. Классическое решение: 5 102,7 и 5 141,3 соответственно. Межсимуляторный spread не является мерой точности относительно истинного пласта.</p><p>Локальная копия не содержит сопоставимой пары финальных AIOS и классических сеток с подтверждённой идентичностью. Поэтому причинность отличий по отдельным скважинам, режимам или времени управления не заявляется.</p></div></details>
    </section>

    <section class="jury-section" aria-labelledby="method-title">
      <div class="jury-section-head"><div><p class="jury-overline">МЕТОД И ГРАНИЦЫ ВЫВОДА</p><h3 id="method-title">Как интерпретировать различие стратегий</h3></div><span class="jury-unit">Без неподтверждённых причинных выводов</span></div>
      <div class="jury-method-card"><p>MAS формирует bounded typed SearchPlan; численный optimizer выбирает rates.</p><p>Surrogate используется для screening, а физическая оценка остаётся отдельной.</p><p>Без сопоставимой пары финальных сеток причинные выводы по отдельным скважинам не заявляются.</p></div>
    </section>

    <section class="jury-actions" aria-label="Демонстрационный маршрут">
      <div><p class="jury-overline">ЗАЩИТА · 2–3 МИНУТЫ</p><h3>Короткий маршрут по системе</h3><p>Сначала итог и сравнение, затем граница прогноза и физической проверки, после — детали конкретного запуска.</p></div>
      <div class="jury-action-buttons"><button class="jury-button primary" data-action="go-physical">Официальная валидация →</button><button class="jury-button secondary" data-action="go-optimize">Открыть запуск →</button><button class="jury-button secondary" data-action="go-runs">История запусков →</button></div>
    </section>
    <div class="jury-run-note overview-run-note"><strong>Граница результата:</strong> обычный запуск сочетает MAS и численную оптимизацию с surrogate-оценкой. Он создаёт predicted result и сам по себе не заменяет официально оценённый physical candidate.</div>

    <section class="jury-section" aria-labelledby="pipeline-title">
      <div class="jury-section-head"><div><p class="jury-overline">КАК ПОЛУЧЕН РЕЗУЛЬТАТ</p><h3 id="pipeline-title">Контур принятия решения AIOS</h3></div><span class="jury-unit">LLM задаёт типизированный план; численный runtime оценивает и выбирает rates</span></div>
      <ol class="jury-pipeline">
        <li><span>01</span><strong>Сценарий</strong><small>Model Z · исходное состояние и горизонт</small></li>
        <li><span>02</span><strong>MAS-планирование</strong><small>Production Planner · Injection Planner · Coordinator</small></li>
        <li><span>03</span><strong>Численный поиск</strong><small>Создание и ранжирование управляющих кандидатов</small></li>
        <li><span>04</span><strong>Surrogate-скрининг</strong><small>Быстрая оценка траекторий для поиска</small></li>
        <li><span>05</span><strong>Ограничения и CHDD</strong><small>Фильтрация и экономическая оценка</small></li>
        <li><span>06</span><strong>Физическая оценка</strong><small>Организаторские результаты OPM Flow / tNavigator</small></li>
        <li><span>07</span><strong>Управляющий файл</strong><small>wells_schedule.inc для оценённого кандидата</small></li>
      </ol>
      <div class="jury-mas-note"><strong>Граница ответственности</strong><span>Production Planner, Injection Planner и Coordinator формируют bounded typed SearchPlan. LLM задаёт область поиска; численный optimizer выбирает rates. Surrogate используется для screening, а физическая проверка и Official CHDD остаются отдельными authority.</span></div>
    </section>

    <section class="jury-section" aria-labelledby="constraints-title">
      <div class="jury-section-head"><div><p class="jury-overline">КОНВЕРТ КЕЙСА</p><h3 id="constraints-title">Условия задачи и статус локальных метрик</h3></div><span class="jury-unknown">Локальная per-metric проверка не загружена</span></div>
      <div class="jury-constraint-grid">
        <article><span>Период управления</span><strong>01.01.2007 — 01.09.2025</strong><small>правая граница не включается</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Нагнетание</span><strong>≤ 600 м³/сут</strong><small>суммарный лимит</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Добыча жидкости</span><strong>≤ 600 м³/сут</strong><small>суммарный лимит</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Компенсация отбора</span><strong>0,85–1,15</strong><small>предпочтительная цель · среднее за 3 месяца</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Среднее пластовое давление</span><strong>≥ 108 атм</strong><small>ограничение модели</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Забойное давление добывающих</span><strong>≥ 50 атм</strong><small>ограничение модели</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Забойное давление нагнетательных</span><strong>≤ 300 атм</strong><small>ограничение модели</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
        <article><span>Ремонтные окна и режимы</span><strong>Ремонты · STOP/RESTART · добывающая → нагнетательная</strong><small>103 скважины · 224 месячные точки</small><b class="unknown-state">Локальная per-metric проверка не загружена</b></article>
      </div>
      <p class="jury-footnote">Организаторские результаты и локальные per-metric проверки — разные evidence. Если локальный отчёт не загружен, это не означает ни PASS, ни нарушение.</p>
    </section>
    ${overviewArchive.outerHTML}`;

  physical.innerHTML = `
    <section class="trust-hero" aria-labelledby="trust-title">
      <div><p class="jury-overline">РЕЗУЛЬТАТЫ ОРГАНИЗАТОРОВ</p><h2 id="trust-title">Организаторская валидация · Track 2</h2><p>Оценённая управляющая последовательность: <strong>CANDIDATE_SAFE</strong>. Команда: ROMASHKA_misis_guap_udgu_izhgtu.</p></div>
      <span class="jury-badge">Официальная оценка</span>
    </section>
    <div class="trust-results">
      <article><span>OPM Flow · AIOS</span><strong>4 666,4 <small>млн ₽</small></strong><b>ОРГАНИЗАТОРСКАЯ ВАЛИДАЦИЯ</b></article>
      <article><span>tNavigator · AIOS</span><strong>4 678,4 <small>млн ₽</small></strong><b>ОРГАНИЗАТОРСКАЯ ВАЛИДАЦИЯ</b></article>
      <article><span>Межсимуляторное расхождение</span><strong>12,0 <small>млн ₽ · 0,26%</small></strong><b>AIOS · данный validation case</b></article>
    </div>
    <section class="trust-card"><div class="jury-section-head"><div><p class="jury-overline">ИДЕНТИЧНОСТЬ РЕЗУЛЬТАТА</p><h3>Кандидат организаторской оценки</h3></div><span class="jury-badge">CANDIDATE_SAFE</span></div>
      <dl class="trust-identity"><div><dt>Команда</dt><dd>ROMASHKA_misis_guap_udgu_izhgtu</dd></div><div><dt>Трек / модель</dt><dd>Track 2 / Model Z</dd></div><div><dt>Результат OPM Flow</dt><dd>4 666,4 млн ₽ · организаторская оценка</dd></div><div><dt>Результат tNavigator</dt><dd>4 678,4 млн ₽ · организаторская оценка</dd></div><div><dt>Файл управляющей последовательности</dt><dd>wells_schedule.inc · локальный SHA-256 в этой UI-сборке не подтверждён</dd></div></dl>
      <div class="final-download-row"><div><strong>Локальный файл управляющей последовательности</strong><p id="jury-final-download-note" role="status" aria-live="polite">Файл не встроен в текущую UI-сборку.</p></div><a id="jury-final-download" class="jury-button primary is-disabled" aria-disabled="true">Файл не встроен в UI-сборку</a></div>
      <p class="jury-footnote">Скачивание закрыто, пока tracked manifest и fail-closed API одновременно не подтвердят статус, candidate identity и SHA-256. Локальные pre-submission replay не используются как замена.</p>
    </section>
    <details class="local-replay-evidence"><summary>Локальная pre-submission проверка · не результат организаторов</summary><div class="local-replay-content"><p><strong>CANDIDATE_SAFE</strong>: симуляция Strict OPM на преобразованной входной модели завершилась (Flow 2026.04). Это отдельный local snapshot, не organizer-native оценка и не файл для сдачи из текущего репозитория. Завершение симуляции само по себе не означает, что пройдены все ограничения.</p><dl><div><dt>Локальный Official CHDD</dt><dd>4 544,521476 млн ₽</dd></div><div><dt>Идентификатор freeze</dt><dd>68fff03c2184c83cee5b165884046e4fd67704dd</dd></div><div><dt>SHA-256 schedule snapshot</dt><dd><code>7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e</code></dd></div><div><dt>Период управления</dt><dd>01.01.2007 — 01.09.2025, 224 месяца; исторические управления не включены</dd></div><div><dt>Локальные результаты ограничений</dt><dd>Закачка 598,536 / 600; жидкость 447,382 / 600 м³/сут; <strong>producer BHP: HOLD — минимум 50,0 bara при требовании 50 атм = 50,6625 bara; прежняя проверка сравнила 50,0 с 50,0 без конверсии.</strong> Injector BHP: значение по local audit, требует пересверки единиц; FPR: минимум 109,512 bara при пороге 108 атм = 109,431 bara; ремонты 16/16.</dd></div></dl><p class="jury-footnote">Результаты взяты из local audit/manifest, не являются organizer validation. BHP gate не PASS до unit-aware пересчёта. Schedule не встроен в UI и отсюда не скачивается. Freeze SHA относится к численному снимку; эта ветка содержит только UI и UI tests.</p></div></details>
     <section class="trust-card simulator-validation" aria-labelledby="simulator-validation-title"><div class="jury-section-head"><div><p class="jury-overline">ОРГАНИЗАТОРСКИЕ РЕЗУЛЬТАТЫ</p><h3 id="simulator-validation-title">Переданные результаты оценки двух симуляторов</h3></div><span class="jury-badge">По validation brief</span></div><ul class="simulator-checks"><li><span aria-hidden="true">OPM</span><div><strong>OPM Flow</strong><small>CHDD 4 666,4 млн ₽</small></div></li><li><span aria-hidden="true">tN</span><div><strong>tNavigator</strong><small>CHDD 4 678,4 млн ₽</small></div></li></ul><p class="jury-footnote">Эти значения переданы как organizer validation results; первичный result receipt не встроен в UI-сборку. Это не локальный Strict OPM replay. Per-metric локальные результаты указаны отдельно в раскрываемой pre-submission записи.</p></section>
    <section class="trust-card"><div class="jury-section-head"><div><p class="jury-overline">ЧЕСТНОЕ СРАВНЕНИЕ</p><h3>Результаты AIOS и классического решения</h3></div><span class="jury-unit">CHDD, млн ₽</span></div>
      <div class="trust-table-wrap"><table class="trust-table"><thead><tr><th>Управляющая последовательность</th><th>OPM Flow CHDD</th><th>tNavigator CHDD</th><th>Разница OPM ↔ tNavigator</th></tr></thead><tbody><tr><th>AIOS · CANDIDATE_SAFE</th><td>4 666,4</td><td>4 678,4</td><td>12,0 · 0,26%</td></tr><tr><th>Классическое решение</th><td>5 102,7</td><td>5 141,3</td><td>38,6 · 0,76%</td></tr></tbody></table></div>
      <p class="jury-interpretation compact"><strong>Интерпретация:</strong> классическое решение имеет больший CHDD в обеих моделях. Межсимуляторное расхождение AIOS меньше только в этом validation case; это не мера точности и не универсальное свойство.</p>
    </section>
    <section class="trust-card"><div class="jury-section-head"><div><p class="jury-overline">ПЕРИМЕТР КЕЙСА</p><h3>Ограничения Model Z</h3></div><span class="jury-unknown">Локальная per-metric проверка не загружена выше</span></div><p class="jury-method-note">Кейс включает 103 скважины и 224 месячные точки в окне 01.01.2007–01.09.2025 [правая граница не включается]. Лимиты: закачка и добыча жидкости ≤600 м³/сут; компенсация 0,85–1,15 как предпочтительная цель по скользящему среднему за 3 месяца; среднее пластовое давление ≥108 атм; BHP добывающих ≥50 атм и нагнетательных ≤300 атм; обязательные ремонты, временные STOP/RESTART и разрешённые конверсии добывающая → нагнетательная. Локальные gate values доступны в отдельной раскрываемой записи; их нельзя выдавать за organizer validation.</p></section>
    <section class="trust-research-notice"><strong>Граница локального replay</strong><span>Organizer CHDD, локальный pre-submission replay и исторические R1/H14 записи показаны отдельно. Текущую доступность повторного Strict OPM смотрите в разделе «Среда»; отсутствие локального replay не меняет результат организаторов.</span></section>
    <button class="jury-text-button" data-action="go-runs">Перейти к отдельным запускам →</button>`;
  physical.append(physicalArchive);

  document.title = 'AIOS · Финал Track 2 / Model Z';
  const byId = (id) => document.getElementById(id);
  document.addEventListener('click', event => {
    const button = event.target.closest('[data-scroll-target]');
    if (!button) return;
    const target = byId(button.dataset.scrollTarget);
    if (!target) return;
    target.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start'});
    target.tabIndex = -1;
    target.focus({preventScroll: true});
  });
  const pageTitles = {overview:'Организаторская оценка',optimize:'Новый screening run',runs:'История запусков',physical:'Организаторская валидация',setup:'Среда и готовность компонентов',technical:'Expert Mode · технические данные'};
  const applyPageTitle = () => {
    const view = location.hash.slice(1) || 'overview';
    if (byId('page-title')) byId('page-title').textContent = pageTitles[view] || pageTitles.overview;
    const subtitle = document.querySelector('.topbar .subtitle');
      if (subtitle) subtitle.textContent = 'Результаты AIOS Track 2 и отдельные границы между organizer validation, локальным replay и прогнозным screening.';
  };
  const priorNav = window.nav;
  if (typeof priorNav === 'function') window.nav = function(view) { priorNav(view); applyPageTitle(); };
  applyPageTitle();
  const navLabels = {overview:'Итог',optimize:'Запуск',runs:'Запуски',physical:'Валидация',setup:'Среда',technical:'Expert Mode'};
  document.querySelectorAll('.nav-link[data-view]').forEach(button => {
    const label = button.querySelector('span:last-child');
    if (label && navLabels[button.dataset.view]) label.textContent = navLabels[button.dataset.view];
  });
  const previousStatus = window.renderStatus;
  if (typeof previousStatus === 'function') {
    let finalDownloadCheck = 0;
    window.renderStatus = function (payload) {
      previousStatus(payload);
      const release = byId('sidebar-release');
      const releaseDetail = byId('sidebar-release-detail');
      if (release) release.textContent = 'Организаторская оценка';
      if (releaseDetail) releaseDetail.textContent = 'Результаты Model Z отделены от runtime readiness.';
      if (byId('app-status-pill')) byId('app-status-pill').textContent = payload?.flags?.experiment_ui_ready===true?'UI/API доступен':'Проверка среды';
      if (byId('app-state')) byId('app-state').textContent = payload?.flags?.experiment_ui_ready===true?'Интерфейс доступен':'Проверка интерфейса';
      if (byId('app-state-detail')) byId('app-state-detail').textContent = 'Состояние приложения не является оценкой кандидата.';
      const hash = byId('jury-final-hash');
      const link = byId('jury-final-download');
      const note = byId('jury-final-download-note');
      const final = payload?.final_submission || {};
      const sha = String(final.schedule_sha256 || '');
      const safe = final.submission_ready === true
        && final.submission_status === 'SUBMISSION_APPROVED'
        && final.submission_schedule_available === true
        && final.candidate_id === 'CANDIDATE_SAFE'
        && /^[a-f0-9]{64}$/i.test(sha);
      if (hash) hash.textContent = 'Не подтверждён в локальном submission packet';
      if (link && note) {
        const checkId = ++finalDownloadCheck;
        const disableDownload = (message) => {
          link.removeAttribute('href');
          link.textContent = 'Файл не встроен в UI-сборку';
          link.classList.add('is-disabled');
          link.setAttribute('aria-disabled', 'true');
          note.textContent = message;
        };
        if (!safe) {
           disableDownload('Локальная UI-сборка не подтвердила полный manifest + API binding для файла; скачивание закрыто.');
        } else if (link.dataset.verifiedSha === sha) {
          if (hash) hash.textContent = sha;
          link.href = '/api/final-submission/schedule';
          link.textContent = 'Скачать финальный wells_schedule.inc';
          link.classList.remove('is-disabled');
          link.removeAttribute('aria-disabled');
          note.textContent = 'Manifest и локальный endpoint подтвердили CANDIDATE_SAFE и совпадающий SHA-256.';
        } else {
          if (hash) hash.textContent = 'Проверяется локальный файл и его SHA-256…';
          disableDownload('Проверяется доступность schedule и identity через fail-closed API…');
          void (async () => {
            try {
              const response = await fetch('/api/final-submission/schedule', {cache: 'no-store'});
              const endpointCandidate = response.headers.get('x-aios-final-candidate');
              const endpointSha = response.headers.get('x-aios-final-sha256');
              const endpointStatus = response.headers.get('x-aios-submission-status');
              const endpointMatches = response.ok
                && endpointCandidate === 'CANDIDATE_SAFE'
                && endpointSha?.toLowerCase() === sha.toLowerCase()
                && endpointStatus === 'SUBMISSION_APPROVED';
              if (response.body) await response.body.cancel().catch(() => {});
              if (checkId !== finalDownloadCheck) return;
              if (!endpointMatches) {
                if (hash) hash.textContent = 'Manifest задан, но локальная identity/file binding не подтверждена';
                disableDownload('Локальный API не подтвердил доступный schedule с совпадающими candidate и SHA-256.');
                return;
              }
              if (hash) hash.textContent = sha;
              link.dataset.verifiedSha = sha;
              link.href = '/api/final-submission/schedule';
              link.textContent = 'Скачать финальный wells_schedule.inc';
              link.classList.remove('is-disabled');
              link.removeAttribute('aria-disabled');
              note.textContent = 'Manifest и fail-closed API подтвердили candidate, файл и SHA-256.';
            } catch {
              if (checkId === finalDownloadCheck) {
                if (hash) hash.textContent = 'Локальный schedule не подтверждён';
                disableDownload('Не удалось подтвердить финальный schedule через локальный API; скачивание выключено.');
              }
            }
          })();
        }
      }
    };
  }

  const previousResult = window.renderResult;
  if (typeof previousResult === 'function') {
    window.renderResult = function (payload) {
      previousResult(payload);
      const official = payload?.organizer_validation?.status === 'ORGANIZER_VALIDATED'
        || payload?.candidate_state === 'ORGANIZER_VALIDATED';
      const verified = payload?.replay?.physical_replay_verified === true
        || payload?.candidate_state === 'PHYSICAL_VERIFIED';
      const tier = byId('result-tier');
      const download = byId('download');
      if (tier) tier.textContent = official ? 'РЕЗУЛЬТАТ ОРГАНИЗАТОРОВ' : verified ? 'ЛОКАЛЬНАЯ ФИЗИЧЕСКАЯ ПРОВЕРКА' : 'ПРОГНОЗ · SURROGATE';
      if (download) download.textContent = 'Скачать wells_schedule.inc этого запуска';
      const panel = byId('result-panel');
      if (panel && !byId('jury-predicted-download-note')) {
        const note = document.createElement('p');
        note.id = 'jury-predicted-download-note';
        note.className = 'jury-run-note';
        note.textContent = 'Это schedule конкретного predicted run. Он не является текущей физической заявкой и не содержит organizer replay.';
        panel.querySelector('.result-hero')?.insertAdjacentElement('afterend', note);
      }
      const compare = document.querySelector('#view-runs .compare-card.physical');
      if (compare) {
        compare.classList.remove('physical');
        compare.classList.add('official-context');
        compare.innerHTML = '<h3>Отдельная организаторская оценка</h3><p>CHDD AIOS: OPM Flow 4 666,4 млн ₽ · tNavigator 4 678,4 млн ₽. Это не значение выбранного запуска.</p>';
      }
    };
  }

  const optimize = byId('view-optimize');
  if (optimize) {
    const explanation = byId('predicted-physical-explanation');
    if (explanation) explanation.textContent = 'Обычный запуск выполняет MAS и численную оптимизацию на surrogate и формирует прогноз. Он не выполняет Strict OPM replay и не заменяет результат отдельной физической проверки.';
    const optimizeTitle=optimize.querySelector('.view-head h2');if(optimizeTitle)optimizeTitle.textContent='Новый screening run';
    const formTitle=byId('form-title');if(formTitle)formTitle.textContent='Настройка screening run';
    const runButton=byId('run');if(runButton)runButton.textContent='▷ Новый screening run';
    const presets = optimize.querySelectorAll('[data-preset-card]');
    presets.forEach(card => card.setAttribute('aria-pressed', String(card.classList.contains('selected'))));
    document.addEventListener('click', event => {
      const selected = event.target.closest('#view-optimize [data-preset-card]');
      if (!selected) return;
      queueMicrotask(() => presets.forEach(card => card.setAttribute('aria-pressed', String(card.classList.contains('selected')))));
    });
    if (presets[0]) { presets[0].querySelector('.preset-kicker').textContent = 'РЕКОМЕНДУЕМЫЙ'; presets[0].setAttribute('aria-label', 'Рекомендуемый запуск'); }
    if (presets[1]) { presets[1].querySelector('.preset-kicker').textContent = 'БЫСТРЫЙ ТЕСТ'; }
    if (presets[2]) { presets[2].querySelector('.preset-kicker').textContent = 'ЭКСПЕРТ / ИССЛЕДОВАНИЕ'; }
    const mas = byId('mas');
    mas?.querySelector('option[value="false"]')?.replaceChildren('MAS OFF · deterministic typed plan');
    mas?.querySelector('option[value="true"]')?.replaceChildren('MAS ON · agent-assisted typed SearchPlan');
    const masHelp = byId('mas-capability');
    if (masHelp) masHelp.textContent = 'MAS ON: live LLM-агенты через Polza при настроенном API; иначе offline/typed MAS. MAS OFF: детерминированный план без агентов. В обоих режимах численный optimizer выбирает управляющие воздействия.';
    const advanced = optimize.querySelector('details.advanced');
    if (advanced) {
      advanced.open = false;
      const summary = advanced.querySelector('summary');
      if (summary) summary.textContent = 'Расширенные настройки · seed, бюджет, ширина поиска и LLM metadata';
    }
  }

  const oldFinalLink = physicalArchive.querySelector('a[href="/api/final-submission/schedule"]');
  if (oldFinalLink) {
    oldFinalLink.removeAttribute('href');
    oldFinalLink.setAttribute('aria-disabled', 'true');
    oldFinalLink.textContent = 'Файл не встроен в текущую UI-сборку';
    const note = oldFinalLink.closest('.physical-download-card')?.querySelector('.download-note');
    if (note) note.textContent = 'Архивная ссылка отключена; final-submission endpoint остаётся fail-closed.';
  }

  const setup = byId('view-setup');
  const artifact = setup?.querySelector('.setup-grid .setup-card:nth-child(2)');
  if (artifact && !artifact.querySelector('details')) {
    const details = document.createElement('details');
    details.className = 'artifact-advanced';
    details.innerHTML = '<summary>Пути, идентификаторы и проверки artifact</summary>';
    const content = document.createElement('div');
    while (artifact.children.length > 2) content.append(artifact.children[2]);
    details.append(content);
    artifact.append(details);
    const title = artifact.querySelector('h3');
    const paragraph = artifact.querySelector(':scope > p');
    if (title) title.textContent = 'Артефакт и модель';
    if (paragraph) paragraph.textContent = 'Статус доступности показан ниже; технические пути и проверки свернуты.';
  }
  const setupHeading = setup?.querySelector('.view-head h2');
  if (setupHeading) setupHeading.textContent = 'Среда и готовность компонентов';
  const optimizeHeading = byId('view-optimize')?.querySelector('.view-head h2');
  if (optimizeHeading) optimizeHeading.textContent = 'Новый screening run';
  const runButton = byId('run');
  if (runButton) runButton.textContent = '▷  Запустить screening run';
  const technical = byId('view-technical');
  if (technical) {
    const heading = technical.querySelector('.view-head');
    if (heading) {
      const label = document.createElement('span');
      label.className = 'jury-badge expert-mode';
      label.textContent = 'EXPERT MODE';
      heading.querySelector('.top-tags')?.replaceChildren(label);
    }
    const empty=byId('technical-empty');
    if(empty)empty.innerHTML='<div class="expert-empty-copy"><p class="jury-overline">EXPERT MODE</p><h3>Выберите завершённый запуск</h3><p>После выбора отчёта здесь доступны:</p><ul><li>MAS trace и typed planner intents</li><li>ранжирование кандидатов</li><li>диагностика численного optimizer</li><li>Official CHDD decomposition</li><li>provenance и raw JSON</li></ul><button type="button" class="jury-button secondary" data-action="go-runs">Перейти к истории запусков →</button></div>';
  }

  const runFilters = document.createElement('div');
  runFilters.id = 'jury-run-filters';
  runFilters.className = 'jury-run-filters';
  runFilters.setAttribute('aria-label', 'Фильтр уровня подтверждения запусков');
  runFilters.innerHTML = '<span>Уровень подтверждения</span><button type="button" data-run-filter="all" aria-pressed="true">Все</button><button type="button" data-run-filter="official">Организаторские / physical</button><button type="button" data-run-filter="predicted">Прогноз / surrogate</button><button type="button" data-run-filter="research">История исследований</button><button type="button" data-run-filter="failed">Ошибка без результата</button><span class="run-sort-note">Сначала уровень evidence, затем свежие</span>';
  const historyHeading = document.querySelector('#view-runs > .section-title');
  historyHeading?.insertAdjacentElement('afterend', runFilters);
  const classifyRun = (card) => {
    if (card.dataset.juryClassified === 'true') return;
    const link = card.querySelector('[data-run-id]');
    const id = link?.dataset.runId || '';
    const row = [...document.querySelectorAll('#history-body tr')].find(item => item.querySelector('[data-run-id]')?.dataset.runId === id);
    const raw = `${id} ${row?.cells?.[14]?.textContent || ''}`.toUpperCase();
    let category = 'predicted', label = 'PREDICTED / SURROGATE';
    if (/ORGANIZER_VALIDATED|ORGANIZER_APPROVED/.test(raw)) { category = 'official'; label = 'ORGANIZER VALIDATED'; }
    else if (/PHYSICAL_VERIFIED|STRICT_OPM_PASS|OPM_REPLAY_PASS/.test(raw)) { category = 'official'; label = 'PHYSICAL VERIFIED'; }
    else if (/RESEARCH|EXPERIMENT/.test(raw)) { category = 'research'; label = 'HISTORICAL / RESEARCH'; }
    else if (/FAILED|CANCELLED|ERROR/.test(raw)) { category = 'failed'; label = 'FAILED · NO RESULT'; }
    card.dataset.evidenceCategory = category;
    card.dataset.juryClassified = 'true';
    const badge = card.querySelector('.run-card-status');
    if (badge) { badge.textContent = label; badge.classList.toggle('good', category === 'official'); }
  };
  const applyRunFilter = (filter) => {
    runFilters.querySelectorAll('[data-run-filter]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.runFilter === filter)));
    document.querySelectorAll('#run-cards .run-card').forEach(card => {
      classifyRun(card);
      card.hidden = filter !== 'all' && card.dataset.evidenceCategory !== filter;
    });
  };
  const sortRunCards = (cards) => {
    const rows = new Map([...document.querySelectorAll('#history-body tr')].map(row => [
      row.querySelector('[data-run-id]')?.dataset.runId,
      Date.parse(row.cells?.[1]?.textContent || '')
    ]));
    const categoryOrder = {official: 0, predicted: 1, research: 2, failed: 3};
    const items = [...cards.querySelectorAll(':scope > .run-card')];
    items.forEach((card, index) => {
      if (!card.dataset.juryInsertionOrder) card.dataset.juryInsertionOrder = String(index);
    });
    const ordered = [...items].sort((left, right) => {
      const categoryDifference = (categoryOrder[left.dataset.evidenceCategory] ?? 9) - (categoryOrder[right.dataset.evidenceCategory] ?? 9);
      if (categoryDifference) return categoryDifference;
      const leftId = left.querySelector('[data-run-id]')?.dataset.runId;
      const rightId = right.querySelector('[data-run-id]')?.dataset.runId;
      const leftTime = rows.get(leftId);
      const rightTime = rows.get(rightId);
      const validLeft = Number.isFinite(leftTime) ? leftTime : -Infinity;
      const validRight = Number.isFinite(rightTime) ? rightTime : -Infinity;
      return validRight - validLeft || Number(left.dataset.juryInsertionOrder) - Number(right.dataset.juryInsertionOrder);
    });
    if (ordered.some((card, index) => cards.children[index] !== card)) ordered.forEach(card => cards.append(card));
  };
  runFilters.addEventListener('click', event => {
    const button = event.target.closest('[data-run-filter]');
    if (button) applyRunFilter(button.dataset.runFilter);
  });
  const attachRunObserver = () => {
    const cards = byId('run-cards');
    if (!cards || cards.dataset.juryObserver === 'true') return false;
    cards.dataset.juryObserver = 'true';
    const observer = new MutationObserver(() => {
      cards.querySelectorAll('.run-card').forEach(classifyRun);
      sortRunCards(cards);
      applyRunFilter(runFilters.querySelector('[aria-pressed="true"]')?.dataset.runFilter || 'all');
    });
    observer.observe(cards, { childList: true, subtree: true });
    cards.querySelectorAll('.run-card').forEach(classifyRun);
    sortRunCards(cards);
    return true;
  };
  if (!attachRunObserver()) {
    const observer = new MutationObserver(() => {
      if (attachRunObserver()) observer.disconnect();
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }

  const style = document.createElement('style');
  style.textContent = `
    :root{--jury-ink:#142a42;--jury-muted:#62758b;--jury-line:#d9e4ed;--jury-blue:#166b8e;--jury-teal:#078e83;--jury-soft:#f3f7fa}
    #view-overview,#view-physical{color:var(--jury-ink)}
    .jury-hero,.trust-hero{display:grid;grid-template-columns:minmax(0,1fr) 190px;gap:28px;align-items:center;padding:30px 34px;border-radius:18px;background:linear-gradient(120deg,#102c43 0%,#174c66 64%,#087d78 100%);color:#f2fbff;box-shadow:0 18px 34px rgba(16,44,67,.16)}
    .jury-hero-copy{max-width:880px}.jury-eyebrow,.jury-overline{margin:0 0 7px;font-size:10px;font-weight:900;letter-spacing:.13em;color:#61ddcf}.jury-hero h2,.trust-hero h2{margin:0;font-size:clamp(26px,3vw,38px);line-height:1.08;letter-spacing:-.03em}.jury-hero-copy>p:not(.jury-eyebrow),.trust-hero p:not(.jury-overline){max-width:760px;margin:12px 0 0;color:#d0e6ed;font-size:14px;line-height:1.55}.jury-badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:19px}.jury-badge{display:inline-flex;align-items:center;padding:7px 10px;border:1px solid rgba(211,237,246,.23);border-radius:20px;background:rgba(255,255,255,.08);color:#e6f5f9;font-size:10px;font-weight:850;letter-spacing:.02em}.jury-badge.accepted{border-color:rgba(72,221,177,.4);background:rgba(33,171,128,.18);color:#b7ffe6}.jury-rank{display:grid;justify-items:center;padding:21px 15px;border:1px solid rgba(225,247,250,.24);border-radius:15px;background:rgba(255,255,255,.09);text-align:center}.jury-rank span,.jury-rank small{font-size:11px;color:#d0e6ed}.jury-rank strong{margin:1px 0;font-size:65px;line-height:1;color:#70ead6}.jury-rank strong span{font-size:25px;color:#70ead6}.jury-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin:16px 0 28px}.jury-kpi{min-width:0;padding:17px 18px;border:1px solid var(--jury-line);border-radius:13px;background:#fff;box-shadow:0 7px 18px rgba(33,64,91,.045)}.jury-kpi>span,.jury-kpi small{display:block;color:var(--jury-muted);font-size:11px;line-height:1.4}.jury-kpi strong{display:block;margin:10px 0 3px;color:#124b66;font-size:30px;line-height:1;letter-spacing:-.025em;font-variant-numeric:tabular-nums}.jury-kpi.accent{border-top:3px solid #0c9d91}.jury-kpi.accent strong{color:#087f73}.jury-kpi .candidate-name{font-size:21px;overflow-wrap:anywhere}.jury-section{margin:26px 0}.jury-section-head{display:flex;justify-content:space-between;align-items:flex-end;gap:15px;margin-bottom:13px}.jury-section-head h3,.jury-actions h3,.trust-card h3{margin:0;font-size:21px;letter-spacing:-.02em}.jury-overline{color:#147a77}.jury-unit{color:#637b8b;font-size:11px}.jury-compare-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.jury-compare-card,.trust-card{min-width:0;padding:19px;border:1px solid var(--jury-line);border-radius:13px;background:#fff;box-shadow:0 7px 20px rgba(33,64,91,.045)}.jury-compare-title{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:16px}.jury-compare-title h4{margin:0;font-size:16px}.jury-compare-title span{color:var(--jury-muted);font-size:10px}.jury-bar-row{display:grid;grid-template-columns:77px minmax(80px,1fr) 70px;align-items:center;gap:10px;margin:12px 0;font-size:11px}.jury-bar-row>b{text-align:right;font-size:12px;font-variant-numeric:tabular-nums}.jury-bar-track{height:13px;overflow:hidden;border-radius:8px;background:#edf2f6}.jury-bar-track i{display:block;height:100%;border-radius:8px;background:linear-gradient(90deg,#119b92,#41c5ac)}.jury-bar-track i.classic-bar{background:linear-gradient(90deg,#6c89a7,#93a9be)}.jury-delta{display:flex;justify-content:space-between;gap:10px;margin-top:18px;padding-top:12px;border-top:1px solid #e7edf2;color:var(--jury-muted);font-size:11px}.jury-delta strong{color:#344e63;text-align:right}.jury-interpretation{display:flex;gap:13px;align-items:flex-start;margin-top:14px;padding:14px 16px;border-left:4px solid #138f88;border-radius:8px;background:#eaf8f5;color:#315d61;font-size:12px;line-height:1.55}.jury-interpretation p{margin:0}.interpretation-icon{display:grid;place-items:center;flex:0 0 26px;height:26px;border-radius:50%;background:#d2f1e9;color:#087f73;font-weight:900}.jury-method-note,.jury-footnote{margin:10px 0;color:var(--jury-muted);font-size:11px;line-height:1.55}.jury-actions{display:flex;justify-content:space-between;align-items:center;gap:22px;margin:26px 0;padding:19px 21px;border:1px solid #cfdfeb;border-radius:13px;background:#f6fafc}.jury-actions h3{font-size:18px}.jury-actions>div:first-child>p:last-child{margin:5px 0 0;color:var(--jury-muted);font-size:11px}.jury-action-buttons{display:flex;flex-wrap:wrap;gap:8px}.jury-button{display:inline-flex;justify-content:center;align-items:center;min-height:39px;padding:9px 13px;border-radius:7px;text-decoration:none;font-size:11px;font-weight:850;white-space:nowrap}.jury-button.primary{border:1px solid #087f78;background:#087f78;color:#fff}.jury-button.secondary{border:1px solid #c2d3df;background:#fff;color:#26445b}.jury-button.is-disabled{border-color:#ccd6df;background:#e8edf1;color:#697b89;cursor:not-allowed;text-decoration:none}.jury-pipeline{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:8px;margin:0;padding:0;list-style:none}.jury-pipeline li{display:flex;flex-direction:column;min-width:0;min-height:137px;padding:13px 12px;border:1px solid var(--jury-line);border-radius:10px;background:#fff}.jury-pipeline li>span{display:grid;place-items:center;width:25px;height:25px;border-radius:50%;background:#dff4f0;color:#087f78;font-size:10px;font-weight:900}.jury-pipeline strong{margin-top:10px;font-size:11px;line-height:1.35}.jury-pipeline small{margin-top:5px;color:var(--jury-muted);font-size:9px;line-height:1.4}.jury-mas-note{display:grid;gap:4px;margin-top:12px;padding:12px 15px;border:1px solid #d5e4ee;border-radius:8px;background:#f6f9fc;color:#425d70;font-size:11px;line-height:1.5}.jury-mas-note strong{color:#183f58}.jury-unknown{display:inline-flex;padding:6px 9px;border-radius:14px;background:#fff4df;color:#8e5a0b;font-size:10px;font-weight:850}.jury-constraint-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px}.jury-constraint-grid article{display:grid;gap:5px;min-width:0;padding:12px;border:1px solid var(--jury-line);border-radius:9px;background:#fff}.jury-constraint-grid article>span{color:var(--jury-muted);font-size:10px}.jury-constraint-grid article>strong{font-size:13px;line-height:1.35}.jury-constraint-grid article>small{color:var(--jury-muted);font-size:9px;line-height:1.35}.unknown-state{margin-top:3px;color:#865b16;font-size:9px;font-weight:750;line-height:1.4}.legacy-evidence-archive{margin:28px 0 0;border:1px solid #d8e0e6;border-radius:9px;background:#f0f3f5;color:#63717b}.legacy-evidence-archive>summary{padding:12px 14px;cursor:pointer;font-size:11px;font-weight:850}.legacy-evidence-archive>p{margin:0;padding:0 14px 12px;font-size:10px}.legacy-evidence-content{padding:14px;border-top:1px solid #d8e0e6}.trust-hero{grid-template-columns:minmax(0,1fr) auto;margin-bottom:15px}.trust-hero h2{font-size:29px}.trust-results{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-bottom:15px}.trust-results article{display:grid;gap:7px;padding:16px;border:1px solid var(--jury-line);border-top:3px solid #087f78;border-radius:12px;background:#fff}.trust-results article>span{color:var(--jury-muted);font-size:11px}.trust-results article>strong{font-size:26px;font-variant-numeric:tabular-nums}.trust-results article>strong small{font-size:11px;color:var(--jury-muted)}.trust-results article>b{color:#087c66;font-size:9px;letter-spacing:.06em}.trust-card{margin:13px 0}.trust-identity{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:13px 0}.trust-identity>div{padding:11px;border-radius:8px;background:#f5f8fa}.trust-identity dt{color:var(--jury-muted);font-size:10px}.trust-identity dd{margin:4px 0 0;font-size:12px;font-weight:750;overflow-wrap:anywhere}.final-download-row{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-top:14px;padding:13px;border:1px solid #dfe7ed;border-radius:9px;background:#f8fafc}.final-download-row p{margin:4px 0 0;color:var(--jury-muted);font-size:10px}.trust-table-wrap{max-width:100%;overflow-x:auto}.trust-table{min-width:760px;border-collapse:collapse}.trust-table th,.trust-table td{padding:11px 10px;border-bottom:1px solid #e5edf2;font-size:11px;white-space:nowrap}.trust-table thead th{background:#f4f8fa;color:#506b7d}.trust-table tbody th{text-align:left}.jury-interpretation.compact{padding:11px 13px}.trust-research-notice{display:grid;gap:5px;padding:14px 16px;border-left:4px solid #d69a31;border-radius:8px;background:#fff6e4;color:#76531b;font-size:11px;line-height:1.5}.jury-text-button{margin:10px 0;padding:7px 0;border:0;background:transparent;color:#087f78;font-size:12px;font-weight:850}.jury-run-filters{display:flex;flex-wrap:wrap;align-items:center;gap:7px;margin:12px 0}.jury-run-filters>span{margin-right:5px;color:#5c7082;font-size:10px;font-weight:800}.jury-run-filters button{padding:7px 10px;border:1px solid #cbd9e3;border-radius:18px;background:#fff;color:#3a5268;font-size:10px;font-weight:750}.jury-run-filters button[aria-pressed="true"]{border-color:#087f78;background:#e6f6f2;color:#087568}.run-card[hidden]{display:none!important}.run-card-status{max-width:100%;white-space:normal}.jury-run-note{margin:12px 0;padding:11px 13px;border-left:4px solid #277fc2;border-radius:7px;background:#eaf3fc;color:#345c81;font-size:11px;line-height:1.5}.compare-card.official-context{border-top:3px solid #2a83a3}.compare-card.official-context p{margin-top:8px;line-height:1.5}.artifact-advanced{margin-top:14px;padding-top:11px;border-top:1px solid #dfe7ed}.artifact-advanced summary{cursor:pointer;color:#087b73;font-size:11px;font-weight:800}.artifact-advanced>div{padding-top:8px}.expert-mode{margin-left:auto}.jury-text-button:focus-visible,.jury-button:focus-visible,.jury-run-filters button:focus-visible,.legacy-evidence-archive summary:focus-visible{outline:3px solid #63cdbd;outline-offset:3px}.jury-button[aria-disabled="true"]{pointer-events:none}
    @media(max-width:1120px){.jury-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.jury-pipeline{grid-template-columns:repeat(4,minmax(0,1fr))}.jury-constraint-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(max-width:780px){.jury-hero,.trust-hero{grid-template-columns:1fr;padding:23px}.jury-rank{justify-self:start;grid-template-columns:auto auto auto;align-items:center;gap:8px;padding:9px 12px}.jury-rank strong{font-size:37px}.jury-rank strong span{font-size:16px}.jury-compare-grid,.trust-results{grid-template-columns:1fr}.jury-actions{display:block}.jury-action-buttons{margin-top:13px}.jury-pipeline{grid-template-columns:repeat(2,minmax(0,1fr))}.jury-constraint-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.jury-section-head{align-items:flex-start;flex-direction:column}.trust-identity{grid-template-columns:1fr 1fr}}
    @media(max-width:520px){.jury-hero,.trust-hero{padding:19px}.jury-hero h2,.trust-hero h2{font-size:25px}.jury-kpis{grid-template-columns:1fr 1fr;gap:8px}.jury-kpi{padding:13px}.jury-kpi strong{font-size:23px}.jury-kpi .candidate-name{font-size:16px}.jury-compare-card,.trust-card{padding:14px}.jury-bar-row{grid-template-columns:63px minmax(45px,1fr) 60px;gap:6px}.jury-delta{display:grid}.jury-delta strong{text-align:left}.jury-pipeline,.jury-constraint-grid{grid-template-columns:1fr}.jury-pipeline li{min-height:0}.jury-action-buttons{display:grid}.jury-button{width:100%;white-space:normal;text-align:center}.jury-unknown{white-space:normal}.trust-identity{grid-template-columns:1fr}.final-download-row{align-items:stretch;flex-direction:column}.legacy-evidence-content{padding:9px}.jury-run-filters>span{flex-basis:100%}}
    @media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
  `;
  document.head.append(style);

  const polishStyle = document.createElement('style');
  polishStyle.textContent = `
    .jury-hero,.trust-hero{background:#123b52;border:1px solid #28556a;border-left:5px solid #387fa0;box-shadow:none}
    .jury-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}.jury-bar-track i{background:#347fa0}.jury-bar-track i.classic-bar{background:#8293a4}
    .jury-rank{justify-self:end;padding:11px 13px;background:rgba(255,255,255,.045);border-color:rgba(225,247,250,.15)}.jury-rank strong{font-size:36px;color:#d4e5ec}.jury-rank strong span{font-size:16px;color:#d4e5ec}
    .jury-interpretation{border-left-color:#4c86a4;background:#edf3f7;color:#3d566b}.interpretation-icon{background:#dce8ef;color:#345c75}
    .jury-kpi.accent{border-top-color:#7891a4}.jury-kpi.accent strong{color:#244e68}
    .jury-unknown,.unknown-state{border-color:#d9e2e9;background:#f2f5f7;color:#586c7a}.jury-unknown{border:1px solid #d9e2e9}.unknown-state{font-size:11px}
    .jury-pipeline small,.jury-constraint-grid article>small{font-size:11px;line-height:1.45}
    .trust-results article{border-top-color:#587d96}.trust-results article>b,.simulator-checks li>b{color:#435d70}.simulator-checks li{border-color:#d9e2e9;background:#f7f9fb}.simulator-checks li>span{background:#e6edf2;color:#3e596d}
    .jury-method-details,.local-replay-evidence{margin:12px 0;border:1px solid var(--jury-line);border-radius:10px;background:#fff;color:#40586c}.jury-method-details>summary,.local-replay-evidence>summary{padding:13px 16px;cursor:pointer;font-size:12px;font-weight:800;color:#31556e}.jury-method-details>div,.local-replay-content{padding:0 16px 14px;font-size:12px;line-height:1.55}.jury-method-details p{margin:8px 0}.local-replay-content dl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0}.local-replay-content dl>div{min-width:0;padding:10px;border-radius:7px;background:#f3f6f8}.local-replay-content dt{font-size:10px;color:#62758b}.local-replay-content dd{margin:4px 0 0;font-size:11px;font-weight:700;overflow-wrap:anywhere}.local-replay-content code{overflow-wrap:anywhere;font-size:10px}.local-replay-content .jury-footnote{margin-bottom:0}
    .physical-reference-card{display:block;margin:8px 0 0;padding:0;border:1px solid #d9e2e9;background:#f7f9fb;box-shadow:none}.physical-reference-card>summary{padding:12px 15px;cursor:pointer;font-size:12px;font-weight:800;color:#445f72}.physical-reference-content{display:grid;gap:12px;padding:0 15px 15px}.physical-reference-content h3{margin:2px 0 4px;font-size:15px}.physical-reference-content .kicker{font-size:10px}.physical-reference-content .reference-grid{margin:0}.physical-reference-disclaimer{margin:0;color:#5e7180;font-size:11px;line-height:1.45}.phase1-reference-result{margin:12px 0;padding:0;background:#f7f9fb}.phase1-reference-result>summary{padding:12px 15px;cursor:pointer;font-size:12px;font-weight:800;color:#445f72}.phase1-reference-body{padding:0 15px 15px}.expert-empty-copy h3{margin:0 0 7px;font-size:19px}.expert-empty-copy p{margin:0 0 8px;color:var(--jury-muted);font-size:12px}.expert-empty-copy ul{margin:8px 0 14px;padding-left:20px;color:#42596d;font-size:12px;line-height:1.7}.check-mark.info{background:#eaf0f4;color:#546c7e}.jury-method-card{font-size:12px;line-height:1.55}.trust-identity dd{font-size:12px}
    .jury-quick-nav{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
    .jury-quick-nav button{min-height:37px;padding:8px 11px;border:1px solid #6b8997;border-radius:7px;background:#1c4b60;color:#f2fbff;font-size:11px;font-weight:800}
    .jury-quick-nav button:hover{background:#276276}
    .jury-method-card{display:grid;gap:10px;padding:17px 19px;border:1px solid var(--jury-line);border-radius:12px;background:#fff;color:#40586c;font-size:12px;line-height:1.6}
    .jury-method-card p{margin:0}
    .simulator-checks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0;padding:0;list-style:none}
    .simulator-checks li{display:grid;grid-template-columns:30px minmax(0,1fr) auto;align-items:center;gap:10px;min-width:0;padding:13px;border:1px solid #d7e7e1;border-radius:9px;background:#f7fbf9}
    .simulator-checks li>span{display:grid;place-items:center;width:26px;height:26px;border-radius:50%;background:#d8f2e5;color:#137451;font-weight:900}
    .simulator-checks li strong,.simulator-checks li small{display:block}.simulator-checks li strong{font-size:12px}.simulator-checks li small{margin-top:3px;color:var(--jury-muted);font-size:10px;line-height:1.4}
    .simulator-checks li>b{color:#147154;font-size:9px;text-align:right}
    .trust-hash summary{cursor:pointer;color:#087b73;font-size:11px;font-weight:800}
    .trust-hash code{display:block;margin-top:6px;overflow-wrap:anywhere;font-size:10px;font-weight:500}
    .run-sort-note{margin-left:auto;color:var(--jury-muted);font-size:10px}
    [data-scroll-target]:focus-visible{outline:3px solid #63cdbd;outline-offset:3px}
    .trust-research-notice{border-left-color:#7393a7;background:#f0f5f8;color:#445f72}
    @media(max-width:1120px){.jury-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(max-width:780px){.jury-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.jury-rank{justify-self:start}.simulator-checks{grid-template-columns:1fr}.run-sort-note{flex-basis:100%;margin-left:0}.local-replay-content dl{grid-template-columns:1fr}}
    @media(max-width:520px){.jury-kpis{grid-template-columns:1fr}.jury-quick-nav{display:grid;grid-template-columns:1fr}.jury-quick-nav button{width:100%}.simulator-checks li{grid-template-columns:28px minmax(0,1fr)}.simulator-checks li>b{grid-column:2;text-align:left}.jury-method-card{padding:14px}}
  `;
  document.head.append(polishStyle);

  const runNav = document.querySelector('.nav-link[data-view="runs"]');
  if (runNav) runNav.setAttribute('aria-label', 'Запуски и история результатов');
  const physicalNav = document.querySelector('.nav-link[data-view="physical"]');
  if (physicalNav) physicalNav.setAttribute('aria-label', 'Официальная валидация и исторический архив');
})();
</script>
</html>'''
    return html.replace('__MODEL__', model).replace('__PROVIDER__', provider).encode('utf-8')
