"""Compares store/doom/actors.txt with the tables that a real port holds in its memory (dumped with gdb, see tests/doom.py): states, things, names.
usage: doom_tables.py DUMP.json"""
import json, sys, re, os
D = json.load(open(sys.argv[1])); HERE = os.path.dirname(os.path.abspath(__file__))
S = [[0, 0, -1, '', 0] for _ in range(967)]; seen = set(); bad = 0
NAME = {'light0': 'Light0', 'light1': 'Light1', 'light2': 'Light2', 'ready': 'WeaponReady', 'lower': 'Lower', 'raise': 'Raise', 'punch': 'Punch', 'refire': 'ReFire', 'pistol': 'FirePistol', 'shotgun': 'FireShotgun', 'supershotgun': 'FireShotgun2', 'checkreload': 'CheckReload', 'open2': 'OpenShotgun2', 'load2': 'LoadShotgun2', 'close2': 'CloseShotgun2', 'chaingun': 'FireCGun', 'flash': 'GunFlash', 'rocket': 'FireMissile', 'saw': 'Saw', 'plasma': 'FirePlasma', 'bfgsound': 'BFGsound', 'bfg': 'FireBFG', 'spray': 'BFGSpray', 'face': 'FaceTarget', 'onebullet': 'PosAttack', 'threebullets': 'SPosAttack', 'chainbullet': 'CPosAttack', 'chainrefire': 'CPosRefire', 'bite': 'SargAttack', 'bruiserattack': 'BruisAttack', 'spiderrefire': 'SpidRefire', 'babyattack': 'BspiAttack'}
T = {}
for l in open(HERE + '/../store/doom/actors.txt'):
    w = l.split()
    if l.startswith('states '):
        n = int(w[2])
        for p in w[3:]:
            m = re.fullmatch(r'([A-Z\[\\\]]+)(\*?)(-?\d+)([a-z]\w*?)?(?:>(\d+))?', p); assert m, p
            for i, c in enumerate(m[1]):
                assert n not in seen, n; seen.add(n); last = i == len(m[1]) - 1; tics = int(m[3])
                S[n] = [D['sprnames'].index(w[1]), ord(c) - 65 | (32768 if m[2] else 0), tics, m[4] or '', int(m[5]) if last and m[5] else (0 if tics < 0 else n + 1)]; n += 1
    if l.startswith('thing '): T[int(w[1])] = [x.split() for x in l.split('|')]
print('states missing:', [n for n in range(1, 967) if n not in seen])
for n in range(967):
    a = S[n]; b = D['states'][n]; act = b[3].replace('A_', '')
    want = NAME.get(a[3], a[3]).lower()
    # frames that the patch in the WAD changes are not compared
    if n in (47, 48): b[2] = {47: 5, 48: 4}[n]
    if n in (36, 185, 419, 685, 687, 689): b[1] = a[1]
    if [a[0], a[1], a[2], want, a[4] if a[2] >= 0 else b[4]] != [b[0], b[1], b[2], act.lower(), b[4]]: bad += 1; print('state', n, a, b)
F = {'special': 1, 'solid': 2, 'target': 4, 'nosector': 8, 'noblock': 16, 'deaf': 32, 'ceiling': 256, 'flies': 512, 'drops': 1024, 'picksup': 2048, 'ghost': 4096, 'floats': 0x4000, 'missile': 0x10000, 'fuzzy': 0x40000, 'noblood': 0x80000, 'kill': 0x400000, 'item': 0x800000, 'nodm': 0x2000000}
I = {f: i for i, f in enumerate(D['fields'])}
for n in range(137):
    h, st, nu, fl, so = T[n]; b = D['mobjinfo'][n]; g = lambda f: b[I[f]]
    sp = nu[1]; speed = int(sp[:-1]) << 16 if sp.endswith('f') else int(sp)
    A = dict(zip(('spawnstate', 'seestate', 'painstate', 'meleestate', 'missilestate', 'deathstate', 'xdeathstate', 'raisestate'), map(int, st)))
    A |= dict(doomednum=int(h[3]), spawnhealth=int(nu[0]), speed=speed, radius=int(nu[2]) << 16, height=int(nu[3]) << 16, mass=int(nu[4]), painchance=int(nu[5]), damage=int(nu[6]), reactiontime=int(nu[7]), flags=sum(F[x] for x in fl))
    A |= {k: 0 if v == '-' else D['sfx'].index(v) for k, v in zip(('seesound', 'attacksound', 'painsound', 'deathsound', 'activesound'), so)}
    d = {k: (v, g(k)) for k, v in A.items() if v != (g(k) & 0x3ffffff if k == 'flags' else g(k))}      # the two highest flags are inventions of that port
    if d: bad += 1; print('thing', n, h[2], d)
print(bad, 'wrong')
