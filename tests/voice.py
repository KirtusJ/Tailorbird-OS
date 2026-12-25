#!/usr/bin/env python3
"""Both sides of what Taylor says (assets/voice.txt): the same facts, no jokes about what went wrong, no flattery, not much longer; and that
nothing about her voice reaches a model."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []; n = 0; long_, short = 0, 0
def facts(t):
    'What must be in both: what is filled in, numbers, what is to be typed, names of places'
    x = re.findall(r'\{[ab]\}|\d+|"[^"]*"|\b(?:say|Tell me|for example): .*?(?=\.(?: |$)|$)', t, re.I); return sorted(i.lower() for i in x) + sorted(w for w in ('What Taylor should remember', "Taylor's check-ups", 'Task Manager', "Taylor's settings", 'test area', 'AI model', 'activity log', 'firewall', 'internet', 'not', 'nothing', 'two seconds') if re.search(r'\b' + w + r"\b", t.replace("n't", ' not'), re.I) and w != 'not')
for l in open(ROOT + '/assets/voice.txt'):
    if l[0] == '#' or not l.strip(): continue
    p = l.rstrip('\n').split('|'); n += 1
    if len(p) != 3 or not all(p): bad.append(('three parts', l)); continue
    k, t, s = p; long_ += len(t); short += len(s)
    if facts(t) != facts(s): bad.append((k, 'does not say the same', facts(t), facts(s)))
    if k.startswith('bad') and '!' in t + s: bad.append((k, 'an exclamation mark about something that went wrong'))
    if '!' in s: bad.append((k, 'plain speech has none'))
    if t.count('!') > 1: bad.append((k, 'one is enough'))
    if len(t) > 1.35 * len(s) + 25: bad.append((k, 'much longer than plain'))
    if re.search(r'great (idea|question|choice)|awesome|perfect|brilliant|amazing|you.re (right|so)|can we fix', t, re.I): bad.append((k, 'flattery, or somebody else\'s phrase'))
names = {l.split('|')[0] for l in open(ROOT + '/assets/voice.txt') if l.strip() and l[0] != '#'}; used = set()
for f in ('tailorbird', 'taylor', 'builder', 'console', 'terminal'):
    p = f'{ROOT}/programs/{f}.txt'
    if os.path.exists(p): used |= set(re.findall(r'(?:said_as\(|voice_\(s, |B_SAY, (?:join\()?)"([a-z_]+)', open(p).read()))
for k in used - names: bad.append((k, 'is said and stands nowhere'))
for f in ('general', 'critic', 'method', 'teach'):
    t = open(f'{ROOT}/kits/{f}.txt').read()
    if re.search(r'you are taylor|cheerful|chipper|optimis|hard hat|friendly|tone', t, re.I): bad.append((f, 'tells the model how to be'))
for f in ('weigh', 'settings', 'models', 'net'):
    if 'said_as' in open(f'{ROOT}/programs/{f}.txt').read(): bad.append((f, 'speaks in her voice'))
for b in bad: print('WRONG', *b)
print(f'{n} sentences, {len(names - used)} of them not used yet: {sorted(names - used)}. Hers have {long_} letters, plain ones {short}. {len(bad)} wrong'); sys.exit(bool(bad))
