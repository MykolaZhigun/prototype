import math
import re
from collections import Counter

WORD = re.compile(r"[a-zа-яіїєґ']+", re.I)
STOP = set('і й та в у на з із до для що як це за від по не чи а але або є при про його її їх який яка які ми ви вони цей ця ці бути також так щоб хочу треба навчитися вивчити'.split())
ENDINGS = sorted('ами ями ові еві ого ому ими іми ах ях ам ям ів їв ою ею ий ій ої ий ує ють ать ити ати ння ння ня ти ть ою ці ки ка ку ок а я о е є у ю і ї и ь'.split(), key=len, reverse=True)


def stem(w):
    w = w.lower()
    for e in ENDINGS:
        if len(w) - len(e) >= 4 and w.endswith(e):
            return w[:-len(e)]
    return w


def tokens(text):
    return [stem(w) for w in WORD.findall(text.lower()) if w.lower() not in STOP and len(w) > 2]


class Index:
    def __init__(self, units):
        self.units = units
        docs = [tokens(f"{u['title']} {u['title']} {u['text']} {u['notes']}") for u in units]
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(d) for d in docs]

    def _vec(self, toks):
        tf = Counter(toks)
        v = {t: (1 + math.log(c)) * self.idf.get(t, 0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / norm for t, x in v.items()}

    def search(self, query, k=6, min_score=0.05):
        q = self._vec(tokens(query))
        scored = [(sum(q.get(t, 0) * x for t, x in v.items()), u) for v, u in zip(self.vecs, self.units)]
        scored = [(s, u) for s, u in scored if s >= min_score]
        scored.sort(key=lambda p: -p[0])
        return scored[:k]


def build_trajectory(hits, courses_order):
    rank = {c: i for i, c in enumerate(courses_order)}
    return sorted(hits, key=lambda p: (rank.get(p[1]['course_code'], 99), p[1]['order']))
