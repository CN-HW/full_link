/* ============================================================
   API 客户端：所有请求走 /api/*，自动解 envelope，统一错误处理
   ============================================================ */

const DEGRADED_CALLBACKS = [];

export function onDegraded(cb) {
  DEGRADED_CALLBACKS.push(cb);
}

async function _fetch(url, { method = 'GET', body = null } = {}) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body) opts.body = JSON.stringify(body);

  let resp;
  try {
    resp = await fetch(url, opts);
  } catch (e) {
    throw new Error(`network: ${e.message}`);
  }
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);

  const env = await resp.json();
  if (env.degraded || env.stale) {
    DEGRADED_CALLBACKS.forEach(cb => cb({
      stale: env.stale, degraded: env.degraded, error: env.error, url
    }));
  }
  if (env.error && env.data == null) throw new Error(env.error);
  return env.data;
}

const BUSINESS_ID = 18;
const ENV_ID = 11;
export const CTX = { BUSINESS_ID, ENV_ID };

export const api = {
  topologyGlobal: (bid) => _fetch(`/api/topology/global${bid ? `?business_id=${bid}` : ''}`),
  cmdbApps:       (bid) => _fetch(`/api/cmdb/apps?business_id=${bid}`),
  alarms:         (bid) => _fetch(`/api/alarm/list?business_id=${bid}`),
  allAlarms:      (bid) => _fetch(`/api/alarm/all?business_id=${bid}`),
  topReplay:      (bid, envId, n = 3) =>
                  _fetch(`/api/trace/top-replay?business_id=${bid}&env_id=${envId}&top_n=${n}`),
  traceSearch:    (bid, envId, page = 1, size = 20) =>
                  _fetch(`/api/trace/search?business_id=${bid}&env_id=${envId}&page=${page}&page_size=${size}`),
  traceDetail:    (id) => _fetch(`/api/trace/${id}`),
  metricApp:      (bid, envId, set = 'url') =>
                  _fetch(`/api/metric/app?business_id=${bid}&env_id=${envId}&metric_set=${set}`),
  monitorItems:   (envId) => _fetch(`/api/metric/monitor-items?env_id=${envId}`),
  instances:      (envId) => _fetch(`/api/metric/instances?env_id=${envId}`),
  plugins:        ()    => _fetch(`/api/plugin/list`),
};

/* 顶部降级警示条（公共） */
function _ensureBanner() {
  let el = document.getElementById('degraded-banner');
  if (!el) {
    el = document.createElement('div');
    el.id = 'degraded-banner';
    el.className = 'banner-degraded';
    el.innerHTML = '<span id="degraded-msg"></span><button class="banner-degraded__close">×</button>';
    document.body.appendChild(el);
    el.querySelector('button').addEventListener('click', () => el.remove());
  }
  return el;
}

function _showBanner(msg, isError = false) {
  const el = _ensureBanner();
  el.classList.toggle('banner-degraded--err', isError);
  el.querySelector('#degraded-msg').textContent = `⚠ ${msg}`;
}

onDegraded(({ stale, degraded, error }) => {
  const tip = stale ? `数据来自缓存：${error}` : `已降级到 Mock：${error}`;
  _showBanner(tip, !stale);
});
