import json
import os
import urllib.request


def available():
    return bool(os.environ.get('IMTK_LLM_URL'))


def chat(system, user, max_tokens=400):
    if not available():
        return None
    url = os.environ['IMTK_LLM_URL'].rstrip('/') + '/chat/completions'
    body = {'model': os.environ.get('IMTK_LLM_MODEL', 'llama3.1'), 'max_tokens': max_tokens, 'temperature': 0.2,
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('IMTK_LLM_KEY', 'none')})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)['choices'][0]['message']['content'].strip()
    except Exception as e:  # NFR-10: збій моделі не зупиняє роботу
        print(f'[LLM недоступна: {e}] — продовжую без пояснення')
        return None


SYSTEM_EXPLAIN = ('Ти помічник викладача. Поясни студенту українською 2–3 реченнями, чому запропонована '
                  'траєкторія відповідає його запиту. Спирайся ЛИШЕ на наведені навчальні одиниці.')


def explain_trajectory(query, units):
    listing = '\n'.join(f"- {u['title']} ({u['course']})" for u in units)
    return chat(SYSTEM_EXPLAIN, f'Запит студента: {query}\nНавчальні одиниці:\n{listing}')
