import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

BIAS_FILE = Path("/data/bias.json")
TOKEN = os.environ.get("BIAS_PANEL_TOKEN", "ChangeMe123!")

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Freqtrade 多标的组合控制台</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; background: #0d1117; color: #e6edf3; margin: 0; padding: 16px; }
  .wrap { max-width: 560px; margin: 0 auto; }
  h1 { font-size: 20px; margin-bottom: 6px; }
  .sub { color: #8b949e; font-size: 13px; margin-bottom: 16px; }
  .card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 14px; margin-bottom: 14px; }
  .global { border-color: #388bfd; background: #131c2e; }
  .row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .pair { font-weight: 700; font-size: 16px; }
  .badge { padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .LONG { background: #133925; color: #3fb950; }
  .SHORT { background: #3d1419; color: #f85149; }
  .NEUTRAL { background: #21262d; color: #8b949e; }
  .btns { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; margin-bottom: 12px; }
  button { border: 1px solid #30363d; border-radius: 8px; padding: 10px; font-weight: 600; cursor: pointer; background: #21262d; color: #e6edf3; }
  button.long:hover, button.long.active { background: #238636; border-color: #2ea043; }
  button.short:hover, button.short.active { background: #da3633; border-color: #f85149; }
  button.neutral:hover, button.neutral.active { background: #484f58; }
  input { width: 100%; box-sizing: border-box; background: #0d1117; border: 1px solid #30363d; color: #e6edf3; border-radius: 8px; padding: 8px; margin-bottom: 10px; }
  .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }
  .field label { display: block; font-size: 11px; color: #8b949e; margin-bottom: 4px; }
  .field input { margin-bottom: 0; }
  #msg { font-size: 13px; color: #58a6ff; min-height: 20px; margin-bottom: 10px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Gate 组合控制台 · BTC / ETH / 黄金 / MSTR / QQQ</h1>
  <div class="sub">1 层 = 1倍总本金名义仓位；五标的合计严格不超过全局总层数上限</div>
  <div style="display:flex;gap:8px;margin-bottom:10px">
    <input id="token" type="password" style="margin-bottom:0" placeholder="输入控制口令 (默认 ChangeMe123!)" onkeydown="if(event.key==='Enter'){localStorage.setItem('bias_token',this.value);load();}" />
    <button style="white-space:nowrap;padding:8px 16px" onclick="localStorage.setItem('bias_token',document.getElementById('token').value);load();">解锁</button>
  </div>
  <div id="msg"></div>
  <div id="global-box"></div>
  <div id="list"></div>
</div>
<script>
  const tokenInput = document.getElementById('token');
  tokenInput.value = localStorage.getItem('bias_token') || '';
  tokenInput.addEventListener('change', () => {
    localStorage.setItem('bias_token', tokenInput.value);
    load();
  });

  async function load() {
    const res = await fetch('/api/bias', { headers: { 'X-Token': tokenInput.value } });
    if (res.status === 401) {
      document.getElementById('msg').textContent = '请输入正确的控制口令';
      return;
    }
    document.getElementById('msg').textContent = '';
    const data = await res.json();
    const gMax = (data._global && data._global.max_total_layers) ? data._global.max_total_layers : 10.0;
    document.getElementById('global-box').innerHTML = `
      <div class="card global">
        <div class="row" style="margin-bottom:0">
          <span class="pair">全局组合总层数上限（五标的合计）</span>
          <input id="global_max" type="number" min="1" max="10" step="0.5" value="${gMax}" style="width:90px;margin-bottom:0" onchange="saveGlobal(Number(this.value))" />
        </div>
      </div>
    `;

    const list = document.getElementById('list');
    list.innerHTML = '';
    for (const [pair, cfg] of Object.entries(data)) {
      if (pair === '_global') continue;
      const bias = (cfg.bias || 'NEUTRAL').toUpperCase();
      const initL = cfg.initial_layers ?? 1.0;
      const addL = cfg.add_layers ?? 0.5;
      const maxL = cfg.max_layers ?? 3.5;
      const id = pair.replace(/[^a-zA-Z0-9]/g, '_');
      const card = document.createElement('div');
      card.className = 'card';
      card.innerHTML = `
        <div class="row">
          <span class="pair">${pair}</span>
          <span class="badge ${bias}">${bias} · 首${initL}层 / +${addL}层 / 单顶${maxL}层</span>
        </div>
        <div class="btns">
          <button class="long ${bias==='LONG'?'active':''}" onclick="save('${pair}','LONG','${id}')">只做多 LONG</button>
          <button class="neutral ${bias==='NEUTRAL'?'active':''}" onclick="save('${pair}','NEUTRAL','${id}')">观望 / 平仓</button>
          <button class="short ${bias==='SHORT'?'active':''}" onclick="save('${pair}','SHORT','${id}')">只做空 SHORT</button>
        </div>
        <div class="grid3">
          <div class="field">
            <label>首仓层数</label>
            <input id="init_${id}" type="number" min="0.5" max="10" step="0.5" value="${initL}" onchange="save('${pair}','${bias}','${id}')" />
          </div>
          <div class="field">
            <label>每次加仓(层)</label>
            <input id="add_${id}" type="number" min="0.5" max="5" step="0.5" value="${addL}" onchange="save('${pair}','${bias}','${id}')" />
          </div>
          <div class="field">
            <label>单标的上限(层)</label>
            <input id="max_${id}" type="number" min="1" max="10" step="0.5" value="${maxL}" onchange="save('${pair}','${bias}','${id}')" />
          </div>
        </div>
      `;
      list.appendChild(card);
    }
  }

  async function saveGlobal(max_total_layers) {
    const res = await fetch('/api/bias', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Token': tokenInput.value },
      body: JSON.stringify({ _global: true, max_total_layers })
    });
    if (res.ok) {
      document.getElementById('msg').textContent = `已更新三标的合计总上限 -> ${max_total_layers} 层`;
      load();
    }
  }

  async function save(pair, bias, id) {
    const initial_layers = Number(document.getElementById('init_' + id).value);
    const add_layers = Number(document.getElementById('add_' + id).value);
    const max_layers = Number(document.getElementById('max_' + id).value);
    const res = await fetch('/api/bias', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Token': tokenInput.value },
      body: JSON.stringify({ pair, bias, initial_layers, add_layers, max_layers })
    });
    if (res.ok) {
      document.getElementById('msg').textContent = `已更新 ${pair} -> ${bias} (首${initial_layers}层, +${add_layers}层, 单顶${max_layers}层)`;
      load();
    } else {
      document.getElementById('msg').textContent = '更新失败，请检查口令或参数范围';
    }
  }
  load();
</script>
</body>
</html>
"""


def read_bias():
    if not BIAS_FILE.exists():
        return {}
    return json.loads(BIAS_FILE.read_text(encoding="utf-8"))


def write_bias(data):
    tmp = BIAS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(BIAS_FILE)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json"):
        raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _auth(self):
        return self.headers.get("X-Token", "") == TOKEN

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self._send(200, HTML_PAGE, "text/html")
        elif path == "/api/bias":
            if not self._auth():
                return self._send(401, {"error": "unauthorized"})
            self._send(200, read_bias())
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/bias":
            return self._send(404, {"error": "not found"})
        if not self._auth():
            return self._send(401, {"error": "unauthorized"})
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        data = read_bias()
        if payload.get("_global"):
            g_max = max(1.0, min(10.0, float(payload.get("max_total_layers", 10.0))))
            data["_global"] = {"max_total_layers": g_max}
            write_bias(data)
            return self._send(200, {"ok": True, "data": data})

        pair = payload.get("pair")
        bias = str(payload.get("bias", "NEUTRAL")).upper()
        initial_layers = max(0.5, min(10.0, float(payload.get("initial_layers", 1.0))))
        add_layers = max(0.5, min(5.0, float(payload.get("add_layers", 0.5))))
        max_layers = max(initial_layers, min(10.0, float(payload.get("max_layers", 3.5))))
        if not pair or bias not in ("LONG", "SHORT", "NEUTRAL"):
            return self._send(400, {"error": "invalid payload"})
        data[pair] = {
            "bias": bias,
            "initial_layers": initial_layers,
            "add_layers": add_layers,
            "max_layers": max_layers,
        }
        write_bias(data)
        self._send(200, {"ok": True, "data": data})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8081), Handler).serve_forever()
