from __future__ import annotations

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .allocation import AllocationConfig, allocate
from .analytics import SCENARIO_GENDER_CAPACITIES, scenario_capacities
from .storage import load_local_students


PAGE = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Симулятор поселения КПИ</title>
<style>:root{--ink:#17243b;--muted:#63718b;--paper:#f5f7fb;--panel:#fff;--brand:#2357d9;--line:#dfe6f3;--soft:#eaf0ff;--ok:#147a5a}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px Segoe UI,Arial,sans-serif}.top{background:linear-gradient(120deg,#1b3c9d,#286ae5);color:#fff;padding:42px max(20px,calc((100% - 1100px)/2)) 54px}.top h1{font-size:clamp(28px,5vw,42px);margin:0 0 10px}.top p{margin:0;color:#e7efff}.wrap{max-width:1100px;margin:-28px auto 0;padding:0 20px 48px}.search,.stat,.card{background:var(--panel);border:1px solid var(--line);border-radius:15px}.search{padding:22px;box-shadow:0 10px 30px #1f4d9c22}.search label{font-weight:700;display:block;margin-bottom:9px}.searchrow{display:flex;gap:10px}.search input{font:inherit;font-size:17px;border:1px solid var(--line);border-radius:10px;padding:13px 14px;min-width:0;flex:1}.search input:focus{outline:3px solid #bcd0ff;border-color:var(--brand)}button{border:0;border-radius:10px;background:var(--brand);color:#fff;padding:0 20px;font:inherit;font-weight:700;cursor:pointer}.hint,.meta,.footer{color:var(--muted);font-size:14px}.hint{margin:10px 0 0}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:24px 0}.stat{padding:18px}.stat b{display:block;font-size:27px;margin-top:4px}.notice{background:#fff8df;border:1px solid #f1d47b;border-radius:12px;padding:14px 16px;line-height:1.45;font-size:14px}.results{margin-top:22px;display:grid;gap:12px}.student{display:grid;grid-template-columns:64px 1fr auto;gap:16px;align-items:center;padding:18px}.rank{font-weight:800;color:var(--brand);font-size:20px;text-align:center}.student h2{font-size:18px;margin:0 0 6px}.priorities{display:flex;gap:8px;flex-wrap:wrap;justify-content:end}.priority{background:var(--soft);color:#234aab;border-radius:999px;padding:7px 10px;font-weight:700;font-size:13px}.priority small{font-weight:400}.benefit{color:#9a6200;font-weight:700}.allocation{margin-top:7px;font-weight:700;color:var(--ok)}.waitlist{color:#a44118}.empty{color:var(--muted);padding:28px;text-align:center}.footer{margin-top:18px}@media(max-width:680px){.top{padding:30px 20px 45px}.stats{grid-template-columns:1fr}.student{grid-template-columns:45px 1fr}.priorities{grid-column:1/-1;justify-content:start}.searchrow{display:block}.search button{width:100%;height:46px;margin-top:10px}}</style>
<header class="top"><h1>Симулятор поселения КПИ</h1><p>Модель распределения первой волны рейтинга.</p></header><main class="wrap"><section class="search"><label for="query">Найдите участника по фамилии и инициалам</label><div class="searchrow"><input id="query" autofocus placeholder="Например: Перепелиця Н.М."><button id="find">Найти</button></div><p class="hint">Без запроса показаны первые 100 участников. Поиск работает только с локально сохранёнными данными.</p></section><section class="stats" id="stats"></section><section class="notice"><b>Важно.</b> Это сценарий, а не официальный результат КПИ. Используются только мужские и женские места; unisex-места исключены.</section><section class="results" id="results"></section><p class="footer">Источник: settlement.kpi.ua/ratings · Используется только «Хвиля 1».</p></main>
<script>const q=document.querySelector('#query'),out=document.querySelector('#results');const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));async function stats(){let d=await fetch('/api/summary').then(x=>x.json());document.querySelector('#stats').innerHTML=`<div class="stat">Участников первой волны<b>${d.students}</b></div><div class="stat">Модель: получат место<b>${d.allocated}</b></div><div class="stat">Модель: лист ожидания<b>${d.waitlist}</b></div>`}function card(s){let p=s.priorities.map((x,i)=>{let actual=x.attempt_position?`Место по полу: ${x.attempt_position} / ${x.gender_places}`:'Не рассматривался';return `<span class="priority">${i+1}-й: №${x.dormitory}<br><small>${actual}</small></span>`}).join(''),kind=s.slot_type==='Ч'?'мужское':'женское',a=s.dormitory?`Модель: общежитие №${s.dormitory} · приоритет ${s.priority}<br>Занимает ${kind} место №${s.slot_position} из ${s.slot_capacity}`:'Модель: лист ожидания';return `<article class="card student"><div class="rank">#${s.rating_position}</div><div><h2>${esc(s.name||s.student_id)} ${s.benefit?'<span class="benefit">Пільга</span>':''}</h2><div class="meta">${esc(s.gender||'—')} · ${esc(s.unit||'Не указан')} · ${esc(s.study_mode||'Не указан')}</div><div class="allocation ${s.dormitory?'':'waitlist'}">${a}</div></div><div class="priorities">${p}</div></article>`}async function search(){let d=await fetch('/api/allocations?q='+encodeURIComponent(q.value.trim())).then(x=>x.json());out.innerHTML=d.items.length?d.items.map(card).join(''):'<div class="empty">Совпадений не найдено. Попробуйте только фамилию.</div>'}document.querySelector('#find').onclick=search;q.onkeydown=e=>{if(e.key==='Enter')search()};stats();search();</script>'''


def run_dashboard(root, port: int = 8765) -> None:
    students = load_local_students(root)
    eligible = [student for student in students if student.status == "submitted"]
    capacities = scenario_capacities(eligible)
    attempt_positions = {}
    assignments = {item.student_id: item for item in allocate(eligible, AllocationConfig(capacities, gender_capacities=SCENARIO_GENDER_CAPACITIES), attempt_positions)}
    queue_positions = {}
    gender_queue_positions = {}
    for dorm in capacities:
        candidates = sorted((s for s in eligible if any(p.dormitory == dorm for p in s.priorities)), key=lambda s: s.rating_position)
        queue_positions.update({(student.student_id, dorm): index for index, student in enumerate(candidates, start=1)})
        for gender in ("Ч", "Ж"):
            same_gender = [student for student in candidates if student.gender == gender]
            gender_queue_positions.update({(student.student_id, dorm): index for index, student in enumerate(same_gender, start=1)})

    def row(student):
        item = assignments[student.student_id]
        return {"student_id": student.student_id, "rating_position": student.rating_position, "name": student.name,
                "gender": student.gender, "unit": student.unit, "study_mode": student.study_mode, "benefit": student.benefit,
                "priorities": [{"dormitory": p.dormitory, "score": p.score,
                                "queue_position": queue_positions.get((student.student_id, p.dormitory), 0),
                                "gender_queue_position": gender_queue_positions.get((student.student_id, p.dormitory)),
                                "attempt_position": attempt_positions.get((student.student_id, p.dormitory)),
                                "gender_places": SCENARIO_GENDER_CAPACITIES.get(p.dormitory, {}).get(student.gender, 0)}
                               for p in student.priorities],
                "dormitory": item.dormitory, "priority": item.priority, "slot_type": item.slot_type,
                "slot_position": item.slot_position,
                "slot_capacity": SCENARIO_GENDER_CAPACITIES.get(item.dormitory, {}).get(item.slot_type, 0) if item.dormitory else None}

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
                self.send_json({"students": len(eligible), "allocated": sum(a.dormitory is not None for a in assignments.values()), "waitlist": sum(a.dormitory is None for a in assignments.values())}); return
            if parsed.path == "/api/allocations":
                term = parse_qs(parsed.query).get("q", [""])[0].casefold().strip()
                self.send_json({"items": [row(s) for s in eligible if not term or term in (s.name or "").casefold()][:100]}); return
            self.send_error(404)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Dashboard is running at {url}. Press Ctrl+C to stop.")
    webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nDashboard stopped.")
    finally: server.server_close()
