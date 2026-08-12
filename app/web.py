from __future__ import annotations

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .analytics import scenario_capacities
from .storage import load_local_students


PAGE = r'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Симулятор поселения КПИ</title><style>
:root{--ink:#18233a;--muted:#61708b;--paper:#f5f7fb;--panel:#fff;--brand:#2357d9;--line:#dfe6f3;--soft:#eaf0ff;--ok:#147a5a}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:Segoe UI,Arial,sans-serif}.top{background:linear-gradient(120deg,#1b3c9d,#286ae5);color:#fff;padding:42px max(20px,calc((100% - 1100px)/2)) 54px}.top h1{font-size:clamp(28px,5vw,42px);margin:0 0 10px}.top p{max-width:700px;margin:0;color:#e7efff;line-height:1.55}.wrap{max-width:1100px;margin:-28px auto 0;padding:0 20px 48px}.search{background:var(--panel);border-radius:18px;padding:22px;box-shadow:0 10px 30px #1f4d9c22}.search label{font-weight:700;display:block;margin-bottom:9px}.searchrow{display:flex;gap:10px}.search input{font:inherit;font-size:17px;border:1px solid var(--line);border-radius:10px;padding:13px 14px;min-width:0;flex:1}.search input:focus{outline:3px solid #bcd0ff;border-color:var(--brand)}button{border:0;border-radius:10px;background:var(--brand);color:#fff;padding:0 20px;font:inherit;font-weight:700;cursor:pointer}.hint{font-size:13px;color:var(--muted);margin:10px 0 0}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:24px 0}.stat,.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px}.stat b{display:block;font-size:27px;margin-top:4px}.stat span{color:var(--muted);font-size:14px}.notice{background:#fff8df;border:1px solid #f1d47b;border-radius:12px;padding:14px 16px;line-height:1.45;font-size:14px}.results{margin-top:22px;display:grid;gap:12px}.empty{color:var(--muted);padding:28px;text-align:center}.student{display:grid;grid-template-columns:64px 1fr auto;gap:16px;align-items:center}.rank{font-weight:800;color:var(--brand);font-size:20px;text-align:center}.student h2{font-size:18px;margin:0 0 6px}.meta{color:var(--muted);font-size:14px}.priorities{display:flex;gap:8px;flex-wrap:wrap;justify-content:end}.priority{background:var(--soft);color:#234aab;border-radius:999px;padding:7px 10px;font-weight:700;font-size:13px}.priority small{font-weight:400}.benefit{color:#9a6200;font-weight:700}.footer{font-size:13px;color:var(--muted);margin-top:18px}@media(max-width:680px){.top{padding:30px 20px 45px}.stats{grid-template-columns:1fr}.student{grid-template-columns:45px 1fr}.priorities{grid-column:1/-1;justify-content:start}.searchrow{display:block}.search button{width:100%;height:46px;margin-top:10px}}
</style></head><body><header class="top"><h1>Симулятор поселения КПИ</h1><p>Поиск по рейтингу первой волны и оценка сценариев распределения мест.</p></header><main class="wrap"><section class="search"><label for="query">Найдите себя по фамилии и инициалам</label><div class="searchrow"><input id="query" autofocus placeholder="Например: Перепелиця Н.М." autocomplete="off"><button id="find">Найти</button></div><p class="hint">Поиск выполняется только в локально сохранённом наборе данных.</p></section><section class="stats" id="stats"></section><section class="notice"><b>Важно.</b> Это симулятор, а не официальный алгоритм КПИ. Доступные места и правила распределения в модели являются предположениями; подробности — в документации проекта.</section><section class="results" id="results"><div class="empty">Введите фамилию или инициалы, чтобы увидеть совпадения.</div></section><p class="footer">Источник: settlement.kpi.ua/ratings · Используется только «Хвиля 1».</p></main><script>
const q=document.querySelector('#query'),out=document.querySelector('#results');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function stats(){let d=await fetch('/api/summary').then(x=>x.json());document.querySelector('#stats').innerHTML=`<div class="stat"><span>Записей первой волны</span><b>${d.students}</b></div><div class="stat"><span>Общежитий в приоритетах</span><b>${d.dormitories}</b></div><div class="stat"><span>Данные с именами</span><b>${d.named?'Да':'Нет'}</b></div>`}
function card(s){let ps=s.priorities.map((p,i)=>`<span class="priority">${i+1}-й: №${p.dormitory} <small>${p.score??''}</small></span>`).join('');return `<article class="card student"><div class="rank">#${s.rating_position}</div><div><h2>${esc(s.name||s.student_id)} ${s.benefit?'<span class="benefit">Пільга</span>':''}</h2><div class="meta">${esc(s.gender||'—')} · ${esc(s.unit||'Не указан')} · ${esc(s.study_mode||'Не указан')} · ${esc(s.status)}</div></div><div class="priorities">${ps}</div></article>`}
async function search(){let term=q.value.trim();if(!term){out.innerHTML='<div class="empty">Введите фамилию или инициалы.</div>';return}let d=await fetch('/api/students?q='+encodeURIComponent(term)).then(x=>x.json());out.innerHTML=d.items.length?d.items.map(card).join(''):`<div class="empty">Совпадений не найдено. Попробуйте только фамилию.</div>`}
document.querySelector('#find').onclick=search;q.onkeydown=e=>{if(e.key==='Enter')search()};stats();
</script></body></html>'''


def run_dashboard(root, port: int = 8765) -> None:
    students = load_local_students(root)
    named = any(student.name for student in students)
    capacities = scenario_capacities(students)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def send_json(self, payload):
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/":
                data = PAGE.encode("utf-8"); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(data); return
            if parsed.path == "/api/summary":
                self.send_json({"students": len(students), "dormitories": len(capacities), "named": named}); return
            if parsed.path == "/api/students":
                term = parse_qs(parsed.query).get("q", [""])[0].casefold().strip()
                matches = [s for s in students if term and term in (s.name or "").casefold()][:30]
                self.send_json({"items": [{"student_id":s.student_id,"rating_position":s.rating_position,"name":s.name,"gender":s.gender,"unit":s.unit,"study_mode":s.study_mode,"benefit":s.benefit,"status":s.status,"priorities":[{"dormitory":p.dormitory,"score":p.score} for p in s.priorities]} for s in matches]}); return
            self.send_error(404)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Dashboard is running at {url}. Press Ctrl+C to stop.")
    webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nDashboard stopped.")
    finally: server.server_close()
