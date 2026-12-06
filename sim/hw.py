"""Hardwood Wire data layer: exports the running game as a Basketball-GM-style league file (so the site needs no import), plus odds and advanced stats."""
import math
from sim import ref as R, adv as ADV, dprops as DP
YEAR = 2027
POT = {'A+': 9, 'A': 7, 'A-': 5, 'B+': 4, 'B': 3, 'B-': 2, 'C+': 1, 'C': 0, 'C-': 0}
ADVK = ('ts', 'efg', 'usg', 'ast_pct', 'tov_pct', 'trb_pct', 'stl_pct', 'blk_pct', 'ftr', 'tpar', 'gmsc36', 'ortg_ind', 'drtg_ind', 'ws', 'ws48', 'onoff', 'pm100', 'obpm', 'dbpm', 'bpm', 'vorp', 'mpg', 'gp')
def _n(v, d=50):
    try: return int(v)
    except Exception: return d
def league_raw(L, S, C):
    tids = {a: i for i, a in enumerate(sorted(L['teams']))}; pn = {p: i + 1 for i, p in enumerate(sorted(L['players']))}
    divs = [{'did': i, 'cid': 0 if L['teams'][v[0]]['conf'] == 'East' else 1, 'name': k} for i, (k, v) in enumerate(L['divs'].items())]; did = {a: i for i, (k, v) in enumerate(L['divs'].items()) for a in v}
    teams = []
    for a, t in L['teams'].items():
        r = S.rec.get(a) if S else None; w, l = (r['w'], r['l']) if r else (0, 0); city, _, nick = t['name'].rpartition(' ')
        teams.append(dict(tid=tids[a], cid=0 if t['conf'] == 'East' else 1, did=did.get(a, 0), region=city, name=nick, abbrev=a, colors=[t['color']], seasons=[dict(season=YEAR, won=w, lost=l)]))
    stats = {}; groups = {}
    if S:
        for pid, rows in S.glog.items():
            if pid not in pn: continue
            for r in rows:
                tm = r[20] if len(r) > 20 else L['players'][pid]['team']; k = bool(r[19]); a = stats.setdefault(pid, {}).setdefault((tm, k), dict(gp=0, min=0, fg=0, fga=0, tp=0, tpa=0, ft=0, fta=0, drb=0, ast=0, tov=0, stl=0, blk=0, pf=0, pts=0))
                a['gp'] += 1; a['min'] += r[4]; a['pts'] += r[5]; a['drb'] += r[6]; a['ast'] += r[7]; a['stl'] += r[8]; a['blk'] += r[9]; a['tov'] += r[10]; a['pf'] += r[11]; a['fg'] += r[12]; a['fga'] += r[13]; a['tp'] += r[14]; a['tpa'] += r[15]; a['ft'] += r[16]; a['fta'] += r[17]
                h, aw = (tm, r[1]) if r[2] else (r[1], tm); groups.setdefault((k, r[0], h, aw), {}).setdefault(tm, []).append((pid, r))
    players = []
    for pid, p in L['players'].items():
        rt = p['ratings']; ov = _n(p['ovr']); pot = p.get('pot'); pot = _n(pot, None) if not isinstance(pot, str) or pot.isdigit() else min(99, ov + POT.get(pot, 2))
        rating = dict(season=YEAR, ovr=ov, pot=pot or ov, pos=p['pos'], skills=[], hgt=round(max(0, min(100, (p['ht'] - 66) / 24 * 100))), stre=rt.get('str', 50), spd=rt.get('spd', 50), jmp=rt.get('vert', 50), endu=rt.get('stam', 60), ins=rt.get('fin', 50), dnk=rt.get('dunk', rt.get('vert', 50)),
                      ft=rt.get('ft', 50), fg=rt.get('mid', 50), tp=rt.get('three', 50), oiq=rt.get('iq', 50), diq=rt.get('perd', rt.get('iq', 50)), drb=rt.get('hand', rt.get('creat', 50)), pss=rt.get('pass', 50), reb=(rt.get('orb', 50) + rt.get('drb', 50)) // 2)
        st = []
        for (tm, po), a in stats.get(pid, {}).items(): st.append(dict(season=YEAR, tid=tids[tm], playoffs=po, gs=0, trb=a['drb'], orb=0, **a))
        for h in p.get('hist', []) or []:
            try:
                gp = h[2]; st.append(dict(season=int(str(h[0])[:4]) + 1, tid=tids.get(h[1], -1), playoffs=False, gp=gp, gs=0, min=h[3] * gp, pts=h[4] * gp, trb=h[5] * gp, drb=h[5] * gp, orb=0, ast=h[6] * gp, stl=h[7] * gp, blk=h[8] * gp, tov=h[9] * gp, pf=0, fga=(h[19] if len(h) > 19 else 0) * gp, fg=0, tp=0, tpa=0, ft=0, fta=0))
            except Exception: pass
        inj = S.out.get(pid) if S else None; inj = inj if isinstance(inj, int) else (inj or {}).get('games', 0) if isinstance(inj, dict) else 0
        players.append(dict(pid=pn[pid], tid=tids[p['team']], name=p['name'], pos=p['pos'], ratings=[rating], born=dict(year=YEAR - (p.get('age') or 25)), hgt=p['ht'], weight=p['wt'], jerseyNumber=p['num'], stats=st, injury=dict(type='Injured' if inj else 'Healthy', gamesRemaining=inj),
                            contract=p.get('contract') if isinstance(p.get('contract'), dict) and 'amount' in (p.get('contract') or {}) else None))
    games = []; off = (len(S.sched) + 3) if S else 0; sc = {}
    if S:
        for lg, po in ((S.log, False), (S.po_log, True)):
            for x in lg: sc[(po, x[0], x[1], x[2])] = x
    for gid, (k, g) in enumerate(sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1])), 1):
        po, d, h, a = k; x = sc.get(k); tl = []
        for tm in (h, a):
            rows = sorted(g.get(tm, []), key=lambda t: -t[1][4]); pls = []
            for i, (pid, r) in enumerate(rows): pls.append(dict(pid=pn[pid], name=L['players'][pid]['name'], pos=L['players'][pid]['pos'], gs=i < 5, pm=r[18], min=r[4], fg=r[12], fga=r[13], tp=r[14], tpa=r[15], ft=r[16], fta=r[17], orb=0, drb=r[6], trb=r[6], ast=r[7], tov=r[10], stl=r[8], blk=r[9], pf=r[11], pts=r[5]))
            tl.append(dict(tid=tids[tm], pts=(x[3] if tm == h else x[4]) if x else sum(p['pts'] for p in pls), players=pls))
        games.append(dict(gid=gid, season=YEAR, day=d + (off if po else 0), playoffs=po, overtimes=1 if x and x[5] else 0, teams=tl))
    ev = []
    if S:
        for i, j in enumerate(S.injlog[-80:]): ev.append(dict(eid=i + 1, type='injured', season=YEAR, text='%s (%s) is out %s games with %s' % (L['players'][j['pid']]['name'], L['players'][j['pid']]['team'], j['games'], j['injury']), tids=[tids[L['players'][j['pid']]['team']]], pids=[pn[j['pid']]]))
    if C:
        for i, t in enumerate((C.trades + C.cpu_trades)[-60:]): ev.append(dict(eid=1000 + i, type='trade', season=YEAR, text='%s acquire %s from %s' % (t.get('team_name') or '?', ', '.join(map(str, t.get('got', []))) or 'assets', t.get('my_name') or '?'), tids=[], pids=[]))
    adv = {}; tadv = {}
    if S:
        try:
            for r in ADV.player_table(S, 1): adv[pn[r['pid']]] = {k: r[k] for k in ADVK if r.get(k) is not None}
            for a, r in ADV.team_table(S)[0].items(): tadv[tids[a]] = {k: v for k, v in r.items() if isinstance(v, (int, float))}
        except Exception: pass
    return dict(meta=dict(name='GM Lab', phaseText='%s · %s' % (YEAR, S.phase if S else 'preseason')), gameAttributes=dict(season=YEAR, phase=1 if not S or S.phase == 'regular' else 3, userTid=tids.get(S.my, 0) if S else 0, confs=[dict(cid=0, name='East'), dict(cid=1, name='West')], divs=divs, leagueName='GM Lab'),
                teams=teams, players=players, games=games, events=ev, adv=adv, tadv=tadv, season=bool(S))
def _ml(p): p = min(.94, max(.06, p * 1.045)); return int(round(-100 * p / (1 - p))) if p >= .5 else int(round(100 * (1 - p) / p))
def _mg(p): return math.log(p / (1 - p)) / 0.145
def odds(L, S):
    bd = DP.board(S) if S and S.phase == 'regular' and S.day < len(S.sched) else None
    if not bd: return dict(games=[])
    N = S.night; live = {(o['h'], o['a']): o for o in N['games'].values()} if N else {}; out = []
    for g in bd['games']:
        h, a = g['home'], g['away']; p = min(.97, max(.03, g['p_home'])); sp = round(_mg(p) * 2) / 2
        gp = [S.rec[t]['w'] + S.rec[t]['l'] for t in (h, a)]; tot = round((sum((S.rec[t]['pf'] + S.rec[t]['pa']) / max(1, n) for t, n in zip((h, a), gp)) / 2 if all(gp) else 224) * 2) / 2
        d = dict(home=h, away=a, ml_h=_ml(p), ml_a=_ml(1 - p), spread_h=-sp, total=tot, p_home=round(p, 3), rec_home=g['rec_home'], rec_away=g['rec_away'], live=False)
        o = live.get((h, a))
        if o:
            v = R.rtview(S, o['g']) if N.get('rt') else dict(pre=False, over=o['g'].over, score=o['g'].snapshot()['score'], q=o['g'].q, clock=o['g'].snapshot()['clock'])
            if not v.get('pre') and not v.get('over'):
                el = R._gel(o['g']) if not N.get('rt') else (v['q'] - 1) * 720 + 720 - R._sec(v['clock']) if v['q'] <= 4 else 2880 + (v['q'] - 5) * 300 + 300 - R._sec(v['clock']); rem = max(60, 2880 - el)
                diff = v['score']['H'] - v['score']['A']; z = (diff + _mg(p) * rem / 2880) / (1.73 * math.sqrt(rem / 60)); pl = min(.99, max(.01, .5 * (1 + math.erf(z / math.sqrt(2)))))
                cur = v['score']['H'] + v['score']['A']; d.update(live=True, ml_h=_ml(pl), ml_a=_ml(1 - pl), p_home=round(pl, 3), score=v['score'], q=v['q'], clock=v['clock'], total=round((cur + tot * rem / 2880) * 2) / 2, spread_h=-round((diff + _mg(p) * rem / 2880) * 2) / 2)
        out.append(d)
    return dict(games=out, date=R.dt(S.day))
def handle(path, q, L, S, C):
    p = path[len('/api/hw/'):]
    if p == 'league': return league_raw(L, S, C)
    if p == 'odds': return odds(L, S) if S else dict(games=[])
    raise KeyError(p)
