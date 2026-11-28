"""Демонстрація прототипу ІМТК.

1) Імпорт PPTX-лекцій кількох курсів і декомпозиція на навчальні одиниці.
2) Побудова пошукового індексу.
3) Генерація персональної траєкторії за запитом студента з посиланнями на слайди.

Запуск:
    python demo.py                — інтерактивно: програма питає запит, можна вводити кілька разів
    python demo.py "ваш запит"    — один запит одразу з командного рядка
    zapusk.bat                    — подвійним кліком у Windows
Результат: units.json (усі навчальні одиниці) і report.html (траєкторія).
"""
import html
import json
import sys
from pathlib import Path

import webbrowser

try:
    from imtk import llm
    from imtk.parse_pptx import decompose
    from imtk.search import Index, build_trajectory
except ImportError as e:
    print('Не знайдено бібліотеку python-pptx. Встановіть її командою:\n    pip install python-pptx\n')
    print('Деталі:', e)
    input('Натисніть Enter, щоб закрити...')
    sys.exit(1)

HERE = Path(__file__).parent
COURSES = [  # порядок курсів = пререквізити: основи → застосування
    {'code': 'BD', 'title': 'Бази даних', 'file': 'bd_lektsiia_4_sql.pptx'},
    {'code': 'ST', 'title': 'Математична статистика', 'file': 'stat_lektsiia_2_opysova.pptx'},
    {'code': 'PY', 'title': 'Програмування на Python', 'file': 'python_lektsiia_7_pandas.pptx'},
]


DEFAULT_QUERY = 'хочу навчитися аналізувати дані з бази даних і будувати звіти з графіками'


def load():
    units = []
    for c in COURSES:
        u = decompose(HERE / 'demo_lectures' / c['file'], c)
        units += u
        print(f"[імпорт] {c['title']}: {c['file']} → {len(u)} навчальних одиниць")
    (HERE / 'units.json').write_text(json.dumps(units, ensure_ascii=False, indent=2), encoding='utf-8')
    return units, Index(units)


def run_query(query, units, idx, open_browser=False):
    hits = idx.search(query, k=7)
    traj = build_trajectory(hits, [c['code'] for c in COURSES])
    print(f'\n[запит] {query}')
    if not traj:
        print('[траєкторія] нічого не знайдено. Спробуйте інші слова, напр.: SQL, pandas, статистика, графіки, звіти.')
        return
    print(f'[траєкторія] {len(traj)} одиниць:')
    for i, (s, u) in enumerate(traj, 1):
        print(f"  {i}. {u['title']}  —  {u['course']}, {u['source']}, слайди {', '.join(map(str, u['slides']))}  (релевантність {s:.2f})")

    why = llm.explain_trajectory(query, [u for _, u in traj])
    if not why:
        courses = sorted({u['course'] for _, u in traj}, key=lambda c: [x['title'] for x in COURSES].index(c))
        why = (f"Траєкторію зібрано з {len(courses)} курс{'у' if len(courses) == 1 else 'ів'} ({', '.join(courses)}). "
               'Спочатку йдуть базові теми, потім — їх застосування; кожна одиниця має посилання на слайди-джерела.')
    print('\n[обґрунтування]', why)
    write_report(query, traj, why, len(units))
    print('\nЗбережено: units.json, report.html')
    if open_browser:
        webbrowser.open((HERE / 'report.html').resolve().as_uri())


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    print('=== Прототип ІМТК: персональна траєкторія з лекцій кількох курсів ===\n')
    units, idx = load()
    if len(sys.argv) > 1:                      # запит із командного рядка
        run_query(' '.join(sys.argv[1:]), units, idx)
        return
    while True:                                # інтерактивний режим
        print('\nВведіть запит студента (Enter — приклад, q — вихід).')
        print(f'Приклад: {DEFAULT_QUERY}')
        q = input('> ').strip()
        if q.lower() in ('q', 'й', 'exit', 'вихід'):
            break
        run_query(q or DEFAULT_QUERY, units, idx, open_browser=True)
        print('\nСторінку з траєкторією відкрито в браузері (report.html).')


def write_report(query, traj, why, total):
    rows = ''.join(f'''<tr><td class="n">{i}</td><td><b>{html.escape(u['title'])}</b><div class="t">{html.escape(u['text']).replace(chr(10), '<br>')}</div></td>
<td>{html.escape(u['course'])}</td><td class="src">{html.escape(u['source'])}<br>слайди {', '.join(map(str, u['slides']))}</td><td class="n">{s:.2f}</td></tr>'''
                   for i, (s, u) in enumerate(traj, 1))
    page = f'''<!doctype html><html lang="uk"><head><meta charset="utf-8"><title>ІМТК — персональна траєкторія</title><style>
body{{font-family:Segoe UI,Arial,sans-serif;color:#1c2433;max-width:1100px;margin:28px auto;padding:0 20px}}
h1{{font-size:24px;color:#1e2a44;margin:0 0 4px}} .sub{{color:#5a6273;font-size:14px;margin-bottom:18px}}
.q{{background:#1e2a44;color:#fff;border-radius:10px;padding:14px 18px;font-size:16px}} .q b{{color:#e0950f}}
.why{{background:#eef1f6;border-radius:10px;padding:12px 18px;margin:14px 0 18px;font-size:14px}}
table{{border-collapse:collapse;width:100%;font-size:14px}} th{{background:#eef1f6;text-align:left;padding:8px}}
td{{border-top:1px solid #d5d9e0;padding:8px;vertical-align:top}} .n{{text-align:center;width:40px}}
.t{{color:#5a6273;font-size:12.5px;margin-top:4px}} .src{{font-size:12.5px;color:#5a6273;width:190px}}
</style></head><body><h1>Персональна траєкторія навчання</h1>
<div class="sub">Прототип ІМТК · проіндексовано {total} навчальних одиниць з {len(COURSES)} курсів</div>
<div class="q"><b>Запит студента:</b> {html.escape(query)}</div><div class="why"><b>Обґрунтування:</b> {html.escape(why)}</div>
<table><tr><th>№</th><th>Навчальна одиниця</th><th>Курс</th><th>Джерело</th><th>Релев.</th></tr>{rows}</table></body></html>'''
    (HERE / 'report.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    main()
