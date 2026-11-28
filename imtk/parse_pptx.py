import re
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

CONT = re.compile(r'\s*[\(\[]?\s*(продовження|прод\.|cont\.?)\s*[\)\]]?\s*$', re.I)


def _slide_title(slide):
    for sh in slide.placeholders:
        if sh.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE) and sh.has_text_frame:
            return sh.text_frame.text.strip()
    return ''


def _slide_text(slide, title):
    parts = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            t = sh.text_frame.text.strip()
            if t and t != title:
                parts.append(t)
        elif sh.has_table:
            for row in sh.table.rows:
                parts.append(' | '.join(c.text.strip() for c in row.cells))
    return '\n'.join(parts)


def _notes(slide):
    if slide.has_notes_slide:
        return slide.notes_slide.notes_text_frame.text.strip()
    return ''


def parse_slides(path):
    """Повертає список слайдів: номер, заголовок, текст, нотатки."""
    prs = Presentation(path)
    out = []
    for i, s in enumerate(prs.slides, 1):
        title = _slide_title(s)
        out.append({'slide': i, 'title': title, 'text': _slide_text(s, title), 'notes': _notes(s)})
    return out


def decompose(path, course, lecture=None):
    """Розбиває лекцію на навчальні одиниці.

    Перший слайд вважається титульним і пропускається. Слайд без заголовка
    або з позначкою «продовження» приєднується до попередньої одиниці.
    """
    slides = parse_slides(path)
    lecture = lecture or (slides[0]['title'] if slides else Path(path).stem)
    units = []
    for s in slides[1:]:
        base = CONT.sub('', s['title']).strip()
        if units and (not base or base == units[-1]['title']):
            u = units[-1]
            u['slides'].append(s['slide'])
            u['text'] += '\n' + s['text']
            u['notes'] += ('\n' + s['notes']) if s['notes'] else ''
            continue
        units.append({'title': base, 'text': s['text'], 'notes': s['notes'], 'slides': [s['slide']]})
    for n, u in enumerate(units, 1):
        u.update({'id': f'{course["code"]}-{n:02d}', 'course': course['title'], 'course_code': course['code'],
                  'lecture': lecture, 'source': Path(path).name, 'order': n})
    return units
