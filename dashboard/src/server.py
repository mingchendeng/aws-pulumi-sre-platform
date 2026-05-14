"""Dashboard 后端 — 显示 Stack 输出与架构拓扑"""
import os
import subprocess
import json
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

STACK = os.environ.get("PULUMI_STACK", "dev")


def _get_stack_outputs() -> dict:
    try:
        result = subprocess.run(
            ["pulumi", "stack", "output", "--stack", STACK, "--json"],
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return {}


def _get_stack_info() -> dict:
    try:
        result = subprocess.run(
            ["pulumi", "stack", "--stack", STACK, "--json"],
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return {}


@app.route("/api/status")
def api_status():
    outputs = _get_stack_outputs()
    info = _get_stack_info()
    return jsonify({
        "stack": STACK,
        "outputs": outputs,
        "info": info,
    })


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AWS IaC Dashboard</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; color: #333; }
  h1 { color: #1a1a2e; }
  .card { background: white; border-radius: 8px; padding: 16px; margin: 12px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
  .card h2 { margin: 0 0 8px 0; font-size: 18px; color: #444; }
  .output-key { font-weight: 600; color: #2563eb; }
  .output-value { color: #666; margin-left: 8px; }
  .status-ok { color: #16a34a; }
  .status-err { color: #dc2626; }
  pre { background: #1e293b; color: #e2e8f0; padding: 12px; border-radius: 6px; overflow-x: auto; font-size: 13px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }
</style>
</head>
<body>
  <h1>AWS IaC Dashboard</h1>
  <p>Stack: <strong>{{ stack }}</strong></p>
  <div id="outputs" class="grid"></div>
  <div class="card">
    <h2>原始输出</h2>
    <pre id="raw"></pre>
  </div>
  <script>
    fetch('/api/status').then(r => r.json()).then(data => {
      document.getElementById('raw').textContent = JSON.stringify(data.outputs, null, 2);
      const container = document.getElementById('outputs');
      Object.entries(data.outputs || {}).forEach(([key, value]) => {
        const card = document.createElement('div');
        card.className = 'card';
        const display = typeof value === 'object' ? JSON.stringify(value) : String(value);
        card.innerHTML = '<span class="output-key">' + key + '</span><br><span class="output-value">' + display + '</span>';
        container.appendChild(card);
      });
    });
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3333, debug=True)
