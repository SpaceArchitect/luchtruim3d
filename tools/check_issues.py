#!/usr/bin/env python3
"""Eindcontrole (12 dec, les 'te vroeg gestopt'): elk open GitHub-issue heeft een verwijzing in BACKLOG ('issue N') of een reactie
van deze week. Anders: melden, want dan ligt er feedback van Christian/gebruikers stil. Gebruik: python tools/check_issues.py (vraagt gh api)."""
import datetime, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
back = open(os.path.join(ROOT, 'docs', 'BACKLOG.md'), encoding='utf-8').read() + open(os.path.join(ROOT, 'docs', 'LOG.md'), encoding='utf-8').read()
gh = lambda p: json.loads(subprocess.check_output(['gh', 'api', p]))
now = datetime.datetime.now(datetime.timezone.utc); bad = []
for i in gh('repos/SpaceArchitect/luchtruim3d/issues?state=open&per_page=100'):
    if 'pull_request' in i: continue
    n = i['number']; ref = re.search(rf'issue {n}\b', back)
    cs = gh(f'repos/SpaceArchitect/luchtruim3d/issues/{n}/comments?per_page=100')
    last = max([c['created_at'] for c in cs] or [i['created_at']])
    age = (now - datetime.datetime.fromisoformat(last.replace('Z', '+00:00'))).days
    if not ref and age > 7: bad.append(f'#{n} {i["title"][:50]} · geen BACKLOG-verwijzing, laatste reactie {age} d geleden')
print('\n'.join(bad) or 'ISSUES: elk open issue verwerkt')
sys.exit(1 if bad else 0)
