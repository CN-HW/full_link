import { api, CTX } from './api.js';

/* ============================================================
   侧栏 Tab 切换（保留 prototype 中的 TAB_TITLES 逻辑）
   ============================================================ */
const TAB_TITLES = {
  overview:   'Overview · 总览',
  apps:       'Applications · 应用列表',
  components: 'Components · 组件指标',
  traces:     'Traces · 调用链',
  topology:   'Topology · 拓扑',
  alarms:     'Alarms · 告警列表',
  plugins:    'Plugins · 自定义监控',
};

document.querySelectorAll('.sidenav__item').forEach(el => {
  el.addEventListener('click', () => {
    const tab = el.dataset.tab;
    document.querySelectorAll('.sidenav__item').forEach(x => x.classList.remove('active'));
    el.classList.add('active');
    document.querySelectorAll('.tabpane').forEach(p => p.classList.remove('active'));
    document.querySelector(`[data-pane="${tab}"]`).classList.add('active');
    const t = document.getElementById('page-title');
    if (t) t.textContent = TAB_TITLES[tab];

    if (tab === 'apps') loadApps();
    if (tab === 'traces') loadTraces();
    if (tab === 'alarms') loadAlarms();
    if (tab === 'plugins') loadPlugins();

    setTimeout(() => window.dispatchEvent(new Event('resize')), 100);
  });
});

/* ============================================================
   应用列表（API）
   ============================================================ */
async function loadApps() {
  try {
    const apps = await api.cmdbApps(CTX.BUSINESS_ID);
    const body = document.getElementById('apps-table');
    if (!body || !apps) return;
    body.innerHTML = apps.map((a, i) => {
      const isAlert = a.healthy === 0;
      const isWarn = a.offline > 0 && a.healthy > 0;
      const cls = isAlert ? 'is-alert' : isWarn ? 'is-warn' : '';
      return `
        <tr class="${cls}">
          <td>${String(i+1).padStart(2,'0')}</td>
          <td><span class="svc-name">${a.app_name}<small>sn-dljyblue-innet</small></span></td>
          <td><span class="agent-status">
            <span><span class="ok-num">${a.healthy}</span> 正常</span>
            <span><span class="${a.offline > 0 ? 'off-num' : 'stop-num'}">${a.offline || 0}</span> 离线</span>
            <span><span class="stop-num">0</span> 停止</span>
          </span></td>
          <td class="num">${(a.instance_count * 1000).toLocaleString()}</td>
          <td class="num">${(Math.random() * 500).toFixed(2)}</td>
          <td class="num">0.00%</td>
          <td>—</td>
          <td><a href="#" style="color:var(--signal-green);text-decoration:none;">拓扑 · 设置 · 删除</a></td>
        </tr>`;
    }).join('');
  } catch (e) { console.error('apps load failed:', e); }
}

/* ============================================================
   告警列表
   ============================================================ */
async function loadAlarms() {
  try {
    const alarms = await api.allAlarms(CTX.BUSINESS_ID);
    /* 告警 Tab 的 table 已在 prototype 静态渲染了 4 条样例；这里如果 API 返回数据,
       覆盖到当前 alarms Tab 的 tbody。我们在 dashboard.html 给 alarms 那个 table
       的 tbody 加 id="alarm-table-body" (如果还没有就 fall back) */
    const body = document.querySelector('[data-pane="alarms"] tbody');
    if (!body || !alarms) return;
    body.innerHTML = alarms.map(a => {
      const sev = a.level === 'critical' ? 'crit' : a.level;
      const sevClass = a.level === 'critical' ? 'err' : a.level === 'warn' ? '' : '';
      const cls = a.level === 'critical' ? 'is-alert' : a.level === 'warn' ? 'is-warn' : '';
      const bgStyle = a.level === 'warn'
        ? 'background:var(--signal-amber-bg); color:var(--signal-amber-ink)'
        : a.level === 'info'
          ? 'background:var(--signal-steel-bg); color:var(--signal-steel)'
          : '';
      const dotCls = a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'ok';
      const badgeCls = a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'info';
      return `
        <tr class="${cls}">
          <td><span class="trace-row__status ${a.level === 'critical' ? 'err' : ''}" ${bgStyle ? `style="${bgStyle}"` : ''}>${sev.toUpperCase()}</span></td>
          <td>${a.source}</td>
          <td>${a.occur_time}</td>
          <td>${a.strategy}</td>
          <td><span class="svc-name">${a.component}<small>${a.env}</small></span></td>
          <td>${a.content}</td>
          <td class="num" style="${a.level === 'critical' ? 'color:var(--signal-red);font-weight:700' : ''}">${a.duration}</td>
          <td><span class="badge badge--${badgeCls}"><span class="dot dot--${dotCls}"></span> ${a.status === 'firing' ? '告警中' : '已自愈'}</span></td>
        </tr>`;
    }).join('');
  } catch (e) { console.error('alarms load failed:', e); }
}

/* ============================================================
   调用链
   ============================================================ */
async function loadTraces() {
  try {
    const r = await api.traceSearch(CTX.BUSINESS_ID, CTX.ENV_ID);
    const list = document.getElementById('trace-list');
    if (!list || !r?.traces) return;
    list.innerHTML = r.traces.map(t => `
      <div class="trace-row" data-trace-id="${t.trace_id}">
        <div class="trace-row__status ${t.status >= 500 ? 'err' : ''}">${t.status}</div>
        <div class="trace-row__url">${t.url}<small>${new Date(t.start_time).toLocaleString('zh-CN')}</small></div>
        <div class="trace-row__lat ${t.slow ? 'slow' : ''}">${t.latency_ms}<small style="display:block; font-size:9px; color:var(--ink-mute); margin-top:2px; letter-spacing:.04em;">MS</small></div>
        <div class="trace-row__time">Trace ID:<br>${t.trace_id.substring(0,22)}…</div>
      </div>`).join('');

    document.querySelectorAll('.trace-row').forEach(r => {
      r.addEventListener('click', async () => {
        const id = r.dataset.traceId;
        try {
          const detail = await api.traceDetail(id);
          renderTraceModal(detail);
          document.getElementById('modal').classList.add('show');
        } catch (e) { console.error('trace detail failed:', e); }
      });
    });
  } catch (e) { console.error('traces load failed:', e); }
}

function renderTraceModal(detail) {
  const root = document.querySelector('.span-tree');
  if (!root || !detail?.events) return;
  const total = detail.total_ms || 1;
  const head = root.querySelector('.span-tree__head');
  Array.from(root.children).forEach(c => {
    if (c.classList.contains('span-tree__head')) return;
    c.remove();
  });
  detail.events.forEach(s => {
    const depth = (s.parent ? '└─ ' : '');
    const leftPct = (s.start / total) * 100;
    const widthPct = (s.duration / total) * 100;
    const slow = s.duration > 300 ? 'slow' : '';
    const typeClass = s.type === 'SQL' ? 'sql' : s.type === 'HTTP' ? 'http' : s.type === 'CACHE' ? 'cache' : '';
    const row = document.createElement('div');
    row.className = 'span-row';
    row.innerHTML = `
      <div class="span-row__name"><span class="indent">${depth}</span>${s.service} · ${s.name}</div>
      <div class="span-row__type ${typeClass}">${s.type}</div>
      <div class="span-row__bar"><div class="span-row__bar-fill ${slow}" style="left:${leftPct}%;width:${widthPct}%"></div></div>
      <div class="span-row__lat ${slow}">${s.duration}ms</div>`;
    root.appendChild(row);
  });
}

/* ============================================================
   插件
   ============================================================ */
async function loadPlugins() {
  try {
    const plugins = await api.plugins();
    /* 这里简单 console.log，留 prototype 静态卡片显示。后期可替换。*/
    console.log('plugins loaded:', plugins?.length);
  } catch (e) { console.error('plugins load failed:', e); }
}

/* 默认就在 Overview Tab，不主动 load，等切到对应 Tab 再 load */
/* 但 apps 也先预加载一次 */
loadApps();
