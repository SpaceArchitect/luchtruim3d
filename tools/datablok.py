"""Datablokken van de app (#17, 4 dec): data/<id>.txt i.p.v. <script id="<id>" type="text/plain"> in index.html.

index.html laadt ze bij het opstarten (DATA_IDS). Formaat per blok ongewijzigd (zie de lezer in index.html).
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def path(bid):
    return os.path.join(ROOT, 'data', bid + '.txt')


def read(bid):
    return open(path(bid), encoding='utf-8', newline='').read()


def write(bid, text):
    open(path(bid), 'w', encoding='utf-8', newline='').write(text)
