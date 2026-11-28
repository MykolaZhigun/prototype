import json
import os
import urllib.parse
import urllib.request

LECTURE_EXT = ('.pptx', '.pdf', '.docx')


class MoodleClient:
    def __init__(self, base_url, token):
        self.base = base_url.rstrip('/')
        self.token = token

    def call(self, function, **params):
        flat = {}
        for k, v in params.items():
            if isinstance(v, (list, tuple)):
                for i, x in enumerate(v):
                    flat[f'{k}[{i}]'] = x
            else:
                flat[k] = v
        q = urllib.parse.urlencode({'wstoken': self.token, 'wsfunction': function, 'moodlewsrestformat': 'json', **flat})
        with urllib.request.urlopen(f'{self.base}/webservice/rest/server.php?{q}', timeout=30) as r:
            data = json.load(r)
        if isinstance(data, dict) and data.get('exception'):
            raise RuntimeError(f"{data.get('errorcode')}: {data.get('message')}")
        return data

    def site_info(self):
        return self.call('core_webservice_get_site_info')

    def user_courses(self, userid):
        return self.call('core_enrol_get_users_courses', userid=userid)

    def course_files(self, courseid):
        """Файли лекцій курсу з метаданими для інкрементної синхронізації (timemodified)."""
        out = []
        for section in self.call('core_course_get_contents', courseid=courseid):
            for mod in section.get('modules', []):
                for c in mod.get('contents', []) or []:
                    if c.get('type') == 'file' and c['filename'].lower().endswith(LECTURE_EXT):
                        out.append({'course': courseid, 'section': section['name'], 'module': mod['name'],
                                    'filename': c['filename'], 'url': c['fileurl'],
                                    'timemodified': c.get('timemodified'), 'size': c.get('filesize')})
        return out

    def download(self, f, folder):
        os.makedirs(folder, exist_ok=True)
        sep = '&' if '?' in f['url'] else '?'
        path = os.path.join(folder, f['filename'])
        urllib.request.urlretrieve(f"{f['url']}{sep}token={self.token}", path)
        return path
