import { api, CTX } from './api.js';

/* ============================================================
   时钟
   ============================================================ */
function pad(n) { return String(n).padStart(2, '0'); }
function updateClock() {
  const now = new Date();
  const t = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
  const clock = document.getElementById('clock');
  const refresh = document.getElementById('last-refresh');
  if (clock) clock.textContent = t;
  if (refresh) refresh.textContent = t;
}
setInterval(updateClock, 1000);
updateClock();

/* ============================================================
   场景 ①：KPI / 拓扑 / 列表
   ============================================================ */
let topologyChart = null;

async function loadScene1() {
  try {
    const data = await api.topologyGlobal(CTX.BUSINESS_ID);
    renderKpis(data.kpis);
    renderTopology(data.topology);
    renderAlarmList(data.alarms);
  } catch (e) {
    console.error('topologyGlobal failed:', e);
  }

  try {
    const metric = await api.metricApp(CTX.BUSINESS_ID, CTX.ENV_ID, 'url');
    renderSlowList(metric.rows || []);
    renderErrList(metric.rows || []);
  } catch (e) {
    console.error('metricApp failed:', e);
  }
}

function renderKpis(k) {
  const cells = document.querySelectorAll('.kpi-cell__number');
  // prototype 中 6 个 KPI cell 顺序对应：apps/agents/errors/qps/p95/traces
  if (cells.length >= 6 && k) {
    cells[0].textContent = k.app_count ?? '--';
    cells[1].textContent = k.agent_healthy ?? '--';
    cells[2].textContent = k.alarm_count ?? '--';
    // qps/p95/traces 暂无 API 数据，保留 mock 显示
  }
}

function renderTopology(topo) {
  if (!window.echarts) return;
  const dom = document.getElementById('topology-chart');
  if (!dom || !topo?.nodes?.length) return;

  if (!topologyChart) topologyChart = echarts.init(dom);

  const nodes = topo.nodes.map(n => ({
    id: n.id, name: n.name,
    symbolSize: 18 + Math.log10((n.call_count || 1) + 1) * 8,
    symbol: n.type === 'infra' ? 'rect' : 'circle',
    itemStyle: { color: n.health === 'err' ? '#c7000b' : n.health === 'warn' ? '#c97c00' : '#00963f',
                 borderColor: '#0a0f1a', borderWidth: 1.5 },
    label: { show: true, position: 'bottom', color: '#0a0f1a',
             fontFamily: 'JetBrains Mono', fontSize: 10,
             formatter: n.name.replace('px-', '') },
  }));
  const links = (topo.edges || []).map(e => ({
    source: e.source, target: e.target,
    lineStyle: { color: '#5a5f6a', opacity: 0.35, curveness: 0.15, width: Math.log10((e.weight || 1) + 1) * 0.5 + 0.5 }
  }));
  topologyChart.setOption({
    animationDurationUpdate: 800,
    series: [{ type: 'graph', layout: 'force', data: nodes, links,
               roam: false,
               force: { repulsion: 320, edgeLength: [80, 150], gravity: 0.04, friction: 0.4 },
               lineStyle: { color: 'source', curveness: 0.1 },
               emphasis: { focus: 'adjacency' } }],
  });
  window.addEventListener('resize', () => topologyChart.resize());
}

function renderSlowList(rows) {
  const el = document.getElementById('list-slow');
  if (!el) return;
  const top = [...rows].sort((a,b) => (b.avg_ms||0) - (a.avg_ms||0)).slice(0,5);
  el.innerHTML = top.map((r,i) => `
    <div class="list-row">
      <div class="list-row__rank">${pad(i+1)}</div>
      <div class="list-row__name">${r.url || ''}<small>${r.method || ''}</small></div>
      <div class="list-row__value">${Math.round(r.avg_ms || 0)}<small>ms (P95)</small></div>
    </div>`).join('');
}

function renderErrList(rows) {
  const el = document.getElementById('list-err');
  if (!el) return;
  const top = [...rows].filter(r => (r.err_rate || 0) > 0).sort((a,b) => b.err_rate - a.err_rate).slice(0,5);
  el.innerHTML = top.map((r,i) => `
    <div class="list-row">
      <div class="list-row__rank">${pad(i+1)}</div>
      <div class="list-row__name">${r.url}<small>${r.method}</small></div>
      <div class="list-row__value">${r.err_rate.toFixed(1)}<small>% 错误率</small></div>
    </div>`).join('');
}

function renderAlarmList(alarms) {
  const el = document.getElementById('list-alarm');
  if (!el || !alarms) return;
  el.innerHTML = alarms.slice(0, 6).map(a => `
    <div class="list-row">
      <span class="dot dot--${a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'ok'}"></span>
      <div class="list-row__name">${a.content}<small>${a.component} · ${a.env}</small></div>
      <div class="list-row__value">${a.duration}<small>持续</small></div>
    </div>`).join('');
}

/* ============================================================
   场景 ②：调用链回放
   ============================================================ */
let lastTraces = [];

async function loadScene2() {
  try {
    const traces = await api.topReplay(CTX.BUSINESS_ID, CTX.ENV_ID, 3);
    lastTraces = traces || [];
    renderTracks(lastTraces);
    startCursorAnim(lastTraces);
  } catch (e) {
    console.error('topReplay failed:', e);
  }
}

function renderTracks(traces) {
  const root = document.getElementById('tracks');
  if (!root) return;

  if (!traces.length) { root.innerHTML = ''; return; }

  root.innerHTML = traces.map((t, ti) => {
    const entry = t.entry || {};
    const spans = t.spans || [];
    const trace = t.trace || {};
    if (!spans.length) return '';
    const spanWidth = spans.length > 1 ? 100 / (spans.length - 1) : 100;
    const spansHtml = spans.map((s, i) => {
      const left = i * spanWidth;
      const cls = (s.duration && s.duration > 300) ? 'span-node--slow' : 'span-node--ok';
      return `
        <div class="span-node ${cls}" style="left:${left}%">
          <div class="span-node__box">${s.service || s.name || ''}</div>
          <div class="span-node__lat ${cls === 'span-node--slow' ? 'slow' : ''}">${s.duration || 0}ms</div>
        </div>`;
    }).join('');
    return `
      <div class="track" data-track="${ti}">
        <div class="track__entry">
          <span class="track__entry-method">${entry.method || ''}</span>
          <div class="track__entry-url">${entry.url || ''}</div>
          <div class="track__entry-meta">
            CALL · <strong>${(entry.call_count || 0).toLocaleString()}</strong>
            · TOTAL · <strong>${entry.avg_ms || 0}ms</strong>
            <br>TRACE · ${(trace.trace_id || '').substring(0, 20)}...
          </div>
        </div>
        <div class="track__pipeline">
          <div class="span-rail"></div>
          ${spansHtml}
          <div class="span-cursor" data-cursor="${ti}" style="left:0%"></div>
        </div>
      </div>`;
  }).join('');
}

function startCursorAnim(traces) {
  traces.forEach((t, ti) => {
    const cursor = document.querySelector(`[data-cursor="${ti}"]`);
    if (!cursor) return;
    let progress = 0;
    function step() {
      progress = (progress + 0.4) % 105;
      cursor.style.left = Math.min(100, progress) + '%';
      const spans = document.querySelectorAll(`[data-track="${ti}"] .span-node`);
      const n = (t.spans || []).length;
      if (n > 1) {
        const w = 100 / (n - 1);
        spans.forEach((sp, i) => {
          const at = i * w;
          const dist = Math.abs(progress - at);
          sp.style.opacity = dist < w/2 ? '1' : '0.45';
          sp.style.transform = `translate(-50%, -50%) scale(${dist < w/2 ? 1.06 : 1})`;
        });
      }
      requestAnimationFrame(step);
    }
    step();
  });
}

/* ============================================================
   场景 ③：故障复盘表格 + 跑马灯
   ============================================================ */
async function loadScene3() {
  try {
    const alarms = await api.allAlarms(CTX.BUSINESS_ID);
    renderAlarmTable(alarms || []);
    renderTicker(alarms || []);
  } catch (e) {
    console.error('allAlarms failed:', e);
  }
}

function renderAlarmTable(alarms) {
  const el = document.getElementById('alarm-table');
  if (!el) return;
  el.innerHTML = alarms.concat(alarms.slice(0, 3)).map(a => `
    <div class="alarm-row">
      <span class="dot dot--${a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'ok'}"></span>
      <span class="alarm-row__sev ${a.level === 'critical' ? 'crit' : a.level}">${a.level}</span>
      <div class="alarm-row__svc">${a.component}<small>${a.env}</small></div>
      <div class="alarm-row__msg">${a.content}</div>
      <div class="alarm-row__dur">${a.duration}</div>
    </div>`).join('');
}

function renderTicker(alarms) {
  const ticker = document.getElementById('ticker');
  // 无告警时直接隐藏整条跑马灯，让 stage 自动填满底部
  if (!alarms || alarms.length === 0) {
    if (ticker) ticker.style.display = 'none';
    return;
  }
  if (ticker) ticker.style.display = '';
  const items = alarms.map(a => `
    <span class="ticker__item">
      <span class="badge badge--${a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'info'}">${a.level}</span>
      ${a.component} · ${a.content} · 持续 ${a.duration}
    </span>`).join('');
  const el = document.getElementById('ticker-track');
  if (el) el.innerHTML = items + items;
}

/* ============================================================
   轮播控制
   ============================================================ */
const SCENES = 3;
let currentScene = 1;
let timer = null;
const CAPTIONS = {
  1: '第一屏 · 全局拓扑健康总览',
  2: '第二屏 · 实时调用链路回放',
  3: '第三屏 · 故障复盘指引'
};
function setScene(n) {
  currentScene = n;
  document.querySelectorAll('.scene').forEach(el => {
    el.classList.toggle('active', Number(el.dataset.scene) === n);
  });
  const num = document.getElementById('page-num');
  if (num) num.textContent = `${pad(n)} / ${pad(SCENES)}`;
  document.querySelectorAll('.statusbar__page-dot').forEach((d, i) => {
    d.classList.toggle('active', i === n-1);
  });
  const cap = document.getElementById('page-caption');
  if (cap) cap.textContent = CAPTIONS[n];

  if (n === 1) loadScene1();
  if (n === 2) loadScene2();
  if (n === 3) loadScene3();

  if (topologyChart) topologyChart.resize();
}

function nextScene() { setScene(currentScene === SCENES ? 1 : currentScene + 1); }

function startTimer() {
  clearInterval(timer);
  timer = setInterval(nextScene, 12000);
}

/* 初始化 */
loadScene1();    // 首屏立即加载
loadScene2();    // 预加载场景 2
loadScene3();    // 预加载场景 3
startTimer();

document.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight') { nextScene(); startTimer(); }
  if (e.key === 'ArrowLeft')  { setScene(currentScene === 1 ? SCENES : currentScene - 1); startTimer(); }
  if (e.key === ' ') {
    e.preventDefault();
    if (timer) { clearInterval(timer); timer = null; }
    else { startTimer(); }
  }
});

document.querySelectorAll('.statusbar__page-dot').forEach((d, i) => {
  d.style.cursor = 'pointer';
  d.addEventListener('click', () => { setScene(i+1); startTimer(); });
});

/* 30 秒主轮询（刷新 scene1 数据） */
setInterval(() => { if (currentScene === 1) loadScene1(); }, 30000);
