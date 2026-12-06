"""Read-only data layer for the browser reference site (static/ref.html, served at /ref). Pure functions over LEAGUE/SEASON/CAREER/GAMES."""
import datetime, time
from sim import adv as ADV, recap as RC, dprops as DP
from sim.props import PropBook, LABEL
_ADV = {}
def dt(d): return (datetime.date(2026, 10, 20) + datetime.timedelta(days=d)).strftime('%a %b %d')
def meta(L): return {a: dict(name=t['name'], color=t['color'], conf=t['conf'], city=t.get('city', '')) for a, t in L['teams'].items()}
def gl(L, pid, r, S):
    t = r[20] if len(r) > 20 else L['players'][pid]['team']; h, a = (t, r[1]) if r[2] else (r[1], t)
    return dict(pid=pid, name=L['players'][pid]['name'], team=t, opp=r[1], home=bool(r[2]), won=bool(r[3]), day=r[0], po=bool(r[19]), min=r[4], pts=r[5], reb=r[6], ast=r[7], stl=r[8], blk=r[9], tov=r[10], pf=r[11],
                fg='%d-%d' % (r[12], r[13]), tp='%d-%d' % (r[14], r[15]), ft='%d-%d' % (r[16], r[17]), pm=r[18], h=h, a=a, tpm=r[14])
def score_of(S, d, h, a, po):
    g = next((x for x in (S.po_log if po else S.log) if x[0] == d and x[1] == h and x[2] == a), None); return '%s %d, %s %d' % (h, g[3], a, g[4]) if g else ''
def perfs(L, S, n=40):
    out = []
    for pid, rows in S.glog.items():
        if pid not in L['players']: continue
        for r in rows:
            if (not r[19] and r[0] < S.day - 6) or (r[19] and r[0] < S.po_day - 4): continue
            p, rb, a, s, b, tp = r[5], r[6], r[7], r[8], r[9], r[14]; td = sum(x >= 10 for x in (p, rb, a, s, b))
            tag = 'TRIPLE-DOUBLE' if td >= 3 else '40-POINT GAME' if p >= 40 else '15+ ASSISTS' if a >= 15 else '18+ REBOUNDS' if rb >= 18 else '6+ BLOCKS' if b >= 6 else '6+ STEALS' if s >= 6 else '8 THREES' if tp >= 8 else None
            if not tag: continue
            g = gl(L, pid, r, S); gm = p + .7 * a + .7 * rb + s + b
            out.append(dict(type='perf', tag=tag, ts=(r[0] + (500 if r[19] else 0)) * 1000 + int(gm), day=r[0], po=g['po'], team=g['team'], pid=pid, title='%s: %d PTS, %d REB, %d AST' % (g['name'], p, rb, a),
                            body='%s %s %s (%s). %s FG, %s 3PT, %d STL, %d BLK in %d min.' % (g['name'], 'led' if g['won'] else 'fell short of', g['opp'] if g['home'] else '@ ' + g['opp'], score_of(S, r[0], g['h'], g['a'], g['po']), g['fg'], g['tp'], s, b, r[4]), date=dt(r[0])))
    out.sort(key=lambda x: -x['ts']); return out[:n]
def _sec(c):
    if isinstance(c, str) and ':' in c: m, s = c.split(':'); return int(m) * 60 + float(s)
    return float(c)
def _eel(e): q = e['q']; c = _sec(e['clock']); return (q - 1) * 720 + 720 - c if q <= 4 else 2880 + (q - 5) * 300 + 300 - c
def _gel(g):
    """game-clock seconds elapsed. The engine bumps q at the buzzer but leaves clock at 0 until the next period starts, so count that as the end of the previous period."""
    q, c = g.q, g.clock
    if getattr(g, 'period_pending', False) and c <= 0.01: q -= 1; c = 0
    return (q - 1) * 720 + 720 - c if q <= 4 else 2880 + (q - 5) * 300 + 300 - c
def _dq(g, s): return s['q'] - 1 if getattr(g, 'period_pending', False) and s['sec'] <= .01 and not g.over else s['q']
def orow(S, g):
    N = S.night if S else None
    return next((o for o in N['games'].values() if o['g'] is g), None) if N else None
def rtview(S, g, now=None):
    """True Time: what a viewer sees right now = the game state as of the real clock (events revealed by their game-time stamp)."""
    N = S.night; o = orow(S, g); v = ((now or time.time()) - N['t0']) * N['speed'] - o['tip']; sp = N['speed']
    if v < 0: return dict(pre=True, tip_in=-v / sp, q=1, clock='12:00', score=dict(H=0, A=0), over=False, vis=0)
    vis = sum(1 for e in g.events if _eel(e) <= v); end = _gel(g) if g.over else 1e9; over = g.over and v >= end; v = min(v, end)
    q = 1 + int(v // 720) if v < 2880 else 5 + int((v - 2880) // 300); cs = 720 - v % 720 if v < 2880 else 300 - (v - 2880) % 300
    if over: q = g.q; cs = 0
    sc = g.events[vis - 1]['score'] if vis else (0, 0)
    return dict(pre=False, tip_in=0, q=q, clock='%d:%02d' % (cs // 60, cs % 60), score=dict(H=sc[SCH], A=sc[1 - SCH]), over=over, vis=vis)
SCH = 0
def live_list(L, GAMES, S=None):
    out = []; N = S.night if S else None; ids = {id(o['g']) for o in N['games'].values()} if N else set(); main = S.live['g'] if S and S.live else None
    for gid, g in GAMES.items():
        if g.over and id(g) not in ids: continue
        if g.over and N and N.get('rt') and rtview(S, g)['over'] is None: continue
        rt = bool(N and N.get('rt') and id(g) in ids)
        if rt: v = rtview(S, g); s = dict(score=v['score'], q=v['q'], clock=v['clock']); ov = v['over']; tip = v['tip_in']
        else: s = g.snapshot(); s['q'] = _dq(g, s); ov = g.over; tip = 0
        out.append(dict(id=gid, home=g.sides['H'].abbr, away=g.sides['A'].abbr, hs=s['score']['H'], as_=s['score']['A'], q=s['q'], clock=s['clock'], over=ov, n=len(g.events), main=g is main, night=id(g) in ids, rt=rt, tip_in=tip))
    return out
def news(L, S, C, GAMES, n=60):
    items = []
    for gid, g in GAMES.items():
        if g.over: continue
        sn = g.snapshot()
        for pid, p in sn['players'].items():
            st = p['st']; td = sum(st[k] >= 10 for k in ('pts', 'reb', 'ast', 'stl', 'blk'))
            if st['pts'] >= 30 or td >= 3: items.append(dict(type='live', tag='LIVE', ts=10**9, team=p['team'], pid=pid, gid=gid, title='%s has %d PTS, %d REB, %d AST in Q%d' % (p['name'], st['pts'], st['reb'], st['ast'], sn['q']), body='Game in progress: %s %d, %s %d (%s).' % (sn['teams']['H']['abbr'], sn['score']['H'], sn['teams']['A']['abbr'], sn['score']['A'], sn['clock'])))
    if C:
        for t in (C.trades + C.cpu_trades)[-30:]:
            gv = ', '.join(map(str, t.get('gave', []))) or 'assets'; gt = ', '.join(map(str, t.get('got', []))) or 'assets'; d = t.get('day')
            items.append(dict(type='trade', tag='TRADE', ts=(d or 0) * 1000 + 900 if d is not None else t.get('idx', 0) * 10**6, team=t.get('a') or C.my, title='%s acquire %s from %s' % (t.get('team_name') or '?', gt, t.get('my_name') or 'trade partner'), body='%s receive %s. %s' % (t.get('my_name', ''), gv, t.get('season', '')), date=dt(d) if d is not None else ''))
    if S:
        items += perfs(L, S)
        for i in S.injlog[-14:]: items.append(dict(type='injury', tag='INJURY', ts=i['day'] * 1000 + 600, pid=i['pid'], team=L['players'][i['pid']]['team'], title='%s out %s games (%s)' % (L['players'][i['pid']]['name'], i['games'], i['injury']), body='Severity: %s.' % i.get('severity', ''), date=dt(i['day'])))
        for d, h, a, hs, as_, ot in S.log[-60:]:
            if d >= S.day - 4 and (abs(hs - as_) >= 30 or ot): items.append(dict(type='result', tag='OT THRILLER' if ot else 'BLOWOUT', ts=d * 1000 + 400, team=h if hs > as_ else a, title='%s %d, %s %d%s' % (h, hs, a, as_, ' (OT)' if ot else ''), body='%s %s by %d.' % (h if hs > as_ else a, 'survived in overtime' if ot else 'cruised', abs(hs - as_)), date=dt(d)))
    items.sort(key=lambda x: -x['ts']); return items[:n]
def scoreboard(L, S, day=None, po=None):
    if not S: return dict(noseason=True, games=[])
    po = (S.phase != 'regular' and bool(S.po_log)) if po is None else po
    last = (S.po_day if po else S.day) - 1; d = last if day is None else int(day); lg = S.po_log if po else S.log
    recs = {} if po else {t: '%d-%d' % tuple(v) for t, v in RC._records(S, d + 1).items()}
    top = {}
    for pid, rows in S.glog.items():
        for r in rows:
            if r[0] == d and bool(r[19]) == po:
                g = gl(L, pid, r, S); k = (g['h'], g['a']); c = top.setdefault(k, {}).get(g['team'])
                if not c or g['pts'] > c['pts']: top[k][g['team']] = dict(name=g['name'], pid=pid, pts=g['pts'], reb=g['reb'], ast=g['ast'])
    games = [dict(day=x[0], home=x[1], away=x[2], hs=x[3], as_=x[4], ot=bool(x[5]), top=top.get((x[1], x[2]), {}), hr=recs.get(x[1]), ar=recs.get(x[2])) for x in lg if x[0] == d]
    days = sorted({x[0] for x in lg}); return dict(day=d, date=dt(d + (len(S.sched) + 3 if po else 0)), po=po, games=games, days=[dict(day=i, date=dt(i + (len(S.sched) + 3 if po else 0))) for i in days][-60:], phase=S.phase)
def tonight(L, S):
    if not S or S.live or S.night: return None
    try:
        if S.phase == 'regular':
            if S.day >= len(S.sched): return None
            return dict(date=dt(S.day), day=S.day, games=[dict(home=h, away=a, mine=S.my in (h, a)) for h, a in S.sched[S.day]])
        it = S.po_today(); return dict(date='Playoffs', day=S.po_day, games=[dict(home=i['home'], away=i['away'], mine=S.my in (i['home'], i['away'])) for i in it]) if it else None
    except Exception: return None
def livegame(L, GAMES, gid, since, S=None):
    g = GAMES[gid]; s = g.snapshot(); s['q'] = _dq(g, s); rows = {}; rt = None
    if S and S.night and S.night.get('rt') and orow(S, g): rt = rtview(S, g); s.update(q=rt['q'], clock=rt['clock'], score=rt['score'])
    for side, tm in g.sides.items():
        rows[side] = sorted([dict(id=p.id, name=p.name, pos=p.pos, num=p.num, on=p.on, **g.pstat(p)) for p in tm.roster if p.sec or p.on], key=lambda x: (-x['on'], -x['min']))
    vis = rt['vis'] if rt else len(g.events)
    return dict(id=gid, rt=bool(rt), tip_in=rt['tip_in'] if rt else 0, q=s['q'], clock=s['clock'], over=rt['over'] if rt else g.over, score=s['score'], teams={k: dict(abbr=v['abbr'], name=v['name'], color=v['color'], to=v['timeouts'], bonus=v['bonus']) for k, v in s['teams'].items()}, rows=rows, qs=s['qscores'],
                events=[dict(i=e['i'], q=e['q'], clock=e['clock'], kind=e['kind'], text=e['text'], score=e['score'], team=e['team'], pts=e['pts']) for e in g.events[since:vis]], next=max(since, vis), totals=g.team_totals())
def advt(S):
    k = (id(S), S.gid)
    if _ADV.get('k') != k: _ADV.update(k=k, players={x['pid']: x for x in ADV.player_table(S, 1)})
    return _ADV['players']
def player(L, S, C, pid):
    p = L['players'][pid]; t = L['teams'].get(p['team'], {}); d = dict(id=pid, name=p['name'], team=p['team'], team_name=t.get('name', ''), color=t.get('color', '#444'), num=p['num'], pos=p['pos'], sec=p.get('sec_pos', ''), ht=p['ht'], wt=p['wt'], age=p.get('age'), ovr=p['ovr'], ovr_2k=p.get('ovr_2k'), arch=p.get('archetype', ''), badges=p.get('badges', ''), pot=p.get('pot_grade') or p.get('pot'),
                                                                 ratings=p['ratings'], base=p.get('line'), mpg=p.get('mpg'), contract=p.get('contract'), career=p.get('hist', []), honors=p.get('honors', []), season=None)
    if S:
        c = S.player_card(pid); gms = [gl(L, pid, r, S) for r in S.glog.get(pid, [])][::-1]
        for g in gms: g['score'] = score_of(S, g['day'], g['h'], g['a'], g['po'])
        sp = {k: [0, 0] for k in ('Home', 'Away', 'Wins', 'Losses')}; tot = {k: [0, 0, 0, 0] for k in sp}
        for g in gms:
            if g['po']: continue
            for k in (('Home' if g['home'] else 'Away'), ('Wins' if g['won'] else 'Losses')): tot[k][0] += 1; tot[k][1] += g['pts']; tot[k][2] += g['reb']; tot[k][3] += g['ast']
        d['season'] = dict(card=c, log=gms[:82], splits={k: dict(gp=v[0], pts=round(v[1] / v[0], 1), reb=round(v[2] / v[0], 1), ast=round(v[3] / v[0], 1)) for k, v in tot.items() if v[0]}, adv=advt(S).get(pid), date=dt(S.day))
    return d
def team(L, S, C, ab):
    t = L['teams'][ab]; d = dict(abbr=ab, name=t['name'], color=t['color'], conf=t['conf'], coach=t['coach'], notes=t.get('notes', []), identity=t['identity'], div=next((k for k, v in L['divs'].items() if ab in v), ''), rec=t['record'], roster=[], results=[], upcoming=[], standing=None)
    st = S.team_players(ab) if S else []; sm = {x['pid']: x for x in st}
    for pid in t['players']:
        p = L['players'][pid]; d['roster'].append(dict(id=pid, name=p['name'], num=p['num'], pos=p['pos'], ht=p['ht'], wt=p['wt'], age=p.get('age'), ovr=p['ovr'], st=sm.get(pid), contract=p.get('contract'), starter=pid in t['starters']))
    d['roster'].sort(key=lambda x: -(x['st']['min'] if x['st'] else x['ovr']))
    if S:
        r = S.rec[ab]; gp = r['w'] + r['l']; d['rec'] = '%d-%d' % (r['w'], r['l']); d['ppg'] = round(r['pf'] / gp, 1) if gp else 0; d['opp'] = round(r['pa'] / gp, 1) if gp else 0
        d['results'] = [dict(day=x[0], date=dt(x[0]), home=x[1], away=x[2], hs=x[3], as_=x[4], ot=bool(x[5])) for x in S.log if ab in (x[1], x[2])][::-1]
        d['upcoming'] = [dict(day=i, date=dt(i), home=h, away=a) for i in range(S.day, len(S.sched)) for h, a in S.sched[i] if ab in (h, a)][:8]
        d['standing'] = next(('#%d in %s' % (x['seed'], k) for k, rows in S.standings().items() for x in rows if x['team'] == ab), None)
    return d
def search(L, q):
    q = q.lower().strip(); out = []
    if len(q) < 2: return out
    for a, t in L['teams'].items():
        if q in t['name'].lower() or q == a.lower(): out.append(dict(k='team', id=a, name=t['name'], sub=t['conf'], color=t['color']))
    for pid, p in L['players'].items():
        if q in p['name'].lower(): out.append(dict(k='player', id=pid, name=p['name'], sub='%s · %s' % (p['team'], p['pos']), color=L['teams'].get(p['team'], {}).get('color', '#444')))
    return out[:12]
_PB = {}; IDX = dict(pts=5, reb=6, ast=7, tpm=14)
def _form(S, pid, stat):
    rows = [x for x in S.glog.get(pid, []) if not x[19]][-5:]
    return sum((x[5] + x[6] + x[7]) if stat == 'pra' else x[IDX[stat]] for x in rows) / len(rows) if rows else None
def _defrank(S):
    t = {a: (v['pa'] / (v['w'] + v['l'])) for a, v in S.rec.items() if v['w'] + v['l']}; o = sorted(t, key=t.get); return {a: (o.index(a) + 1, round(t[a], 1)) for a in o}
def livelines(L, S, o, pre):
    g = o['g']; pb = _PB.get(o['gid'])
    if not pb: pb = _PB[o['gid']] = PropBook(L, o['h'], o['a'], n=80, seed=g.seed % 9973 + 1, lineups={tm.abbr: dict(starters=[p.id for p in tm.starters]) for tm in g.sides.values()})
    rows = []
    for pid in sorted(pb.base, key=lambda i: -pb.base[i]['min'])[:8]:
        for k in ('pts', 'reb', 'ast'):
            q = pb.live(g, pid, k)
            if q: rows.append(dict(pid=pid, name=pb.base[pid]['_name'], team=pb.base[pid]['_team'], stat=k, label=LABEL[k], line=q['line'], pre=pre.get((pid, k)), cur=q.get('cur'), over=q['over'], under=q['under']))
    return rows
def props_hub(L, S):
    """analysis only (no wallet): per-game prop angles written up as short articles, plus slate-wide strategy pieces. Lines come from the same model the game uses; angles blend season mean, last-5 form, opponent defence and injury usage bumps."""
    if not S: return dict(noseason=True)
    bd = DP.board(S); N = S.night; nm = {a: t['name'] for a, t in L['teams'].items()}; rk = _defrank(S); games = []; allp = []
    live = {(o['h'], o['a']): o for o in N['games'].values()} if N else {}
    out = {t: [pid for pid, n in S.out.items() if L['players'][pid]['team'] == t and (L['players'][pid].get('tmin') or 0) >= 24] for t in L['teams']}
    pre = {}
    for p in (bd['props'] if bd else []): pre[(p['pid'], p['stat'])] = p['line']
    gm = {(g['home'], g['away']): g for g in bd['games']} if bd else {}
    for (h, a), g in list(gm.items()) + [(k, None) for k in live if k not in gm]:
        o = live.get((h, a)); st = 'pre'; tip = 0
        if o:
            v = rtview(S, o['g']) if N.get('rt') else dict(pre=False, over=o['g'].over, tip_in=0)
            st = 'final' if v['over'] else ('pre' if v.get('pre') else 'live'); tip = v.get('tip_in', 0)
        picks = []
        for p in (bd['props'] if bd and g else []):
            if p['gi'] != g['gi']: continue
            f = _form(S, p['pid'], p['stat']); base = p['mean'] if f is None else .6 * p['mean'] + .4 * f; mf = ((rk.get(p['opp'], (15.5,))[0] - 15.5) / 15.5) * .05
            ob = min(.08, .04 * len([x for x in out.get(p['team'], []) if x != p['pid']])); base *= 1 + mf + ob; z = (base - p['line']) / max(1.0, (p['mean'] * 1.6)) ** .5
            side = 'OVER' if z > 0 else 'UNDER'; why = '%s is at %.1f %s per game%s; the line is %.1f. ' % (p['name'], p['mean'], p['label'].lower(), '' if f is None else ' and %.1f over his last five' % f, p['line'])
            if p['opp'] in rk: why += '%s allow %.1f points a game (#%d defence). ' % (nm[p['opp']].split()[-1], rk[p['opp']][1], rk[p['opp']][0])
            if ob: why += 'With %s out, extra usage is likely. ' % ', '.join(L['players'][x]['name'] for x in out[p['team']] if x != p['pid'])
            picks.append(dict(pid=p['pid'], name=p['name'], team=p['team'], stat=p['stat'], label=p['label'], line=p['line'], side=side, z=round(z, 2), conf=min(99, int(50 + abs(z) * 55)), tier='STRONG' if abs(z) >= .5 else 'LEAN' if abs(z) >= .25 else 'PASS', why=why.strip(), opp=p['opp'], form=None if f is None else round(f, 1), mean=p['mean']))
        picks.sort(key=lambda x: -abs(x['z'])); best = [x for x in picks if x['tier'] != 'PASS'][:4]; allp += [dict(x, game='%s @ %s' % (a, h)) for x in best]
        art = None
        if g:
            fav, pf = (h, g['p_home']) if g['p_home'] >= .5 else (a, 1 - g['p_home']); fb = max((x for x in bd['first'] if x['gi'] == g['gi']), key=lambda x: x['p'], default=None)
            ps = ['%s (%s) host %s (%s). Our model makes %s a %d%% favourite on team ratings of %s to %s.' % (nm[h], g['rec_home'], nm[a], g['rec_away'], nm[fav], round(pf * 100), g['rating_home'], g['rating_away'])]
            if best: ps.append('Best angles: ' + ' '.join('%s %s %.1f %s (%s).' % (x['name'], x['side'], x['line'], x['label'], x['tier'].lower()) for x in best[:3]))
            fade = next((x for x in reversed(picks) if x['tier'] != 'PASS' and x['side'] == 'UNDER' and x not in best[:3]), None)
            if fade: ps.append('Fade candidate: %s UNDER %.1f %s. %s' % (fade['name'], fade['line'], fade['label'], fade['why']))
            if fb: ps.append('First basket: %s is the likeliest scorer at %d%%, since starters take the first shots.' % (fb['name'], round(fb['p'] * 100)))
            art = dict(title='%s at %s: %s' % (a, h, ('%s %s %.1f %s leads the board' % (best[0]['name'], best[0]['side'].lower(), best[0]['line'], best[0]['label'].lower())) if best else 'no clear edge, a pass-heavy slate'), body=ps, first=fb and dict(name=fb['name'], pid=fb['pid'], p=fb['p']))
        games.append(dict(home=h, away=a, status=st, tip_in=tip, article=art, picks=best, more=[x for x in picks if x not in best][:6], live=livelines(L, S, o, pre) if o and st == 'live' else []))
    strat = []
    if allp: allp.sort(key=lambda x: -abs(x['z'])); strat.append(dict(title="Today's top plays", body=['The strongest angles across the slate, ranked by model edge (season mean, recent form, opponent defence, usage bumps):'] + ['%s %s %.1f %s (%s, %s).' % (x['name'], x['side'], x['line'], x['label'], x['game'], x['tier'].lower()) for x in allp[:6]]))
    if bd:
        pace = sorted(bd['games'], key=lambda g: -(sum(S.rec[t]['pf'] + S.rec[t]['pa'] for t in (g['home'], g['away'])) / max(1, sum(S.rec[t]['w'] + S.rec[t]['l'] for t in (g['home'], g['away']))))); top = pace[:3]
        if top and S.rec[top[0]['home']]['w'] + S.rec[top[0]['home']]['l']: strat.append(dict(title='Strategy: hunt the shootouts', body=['Games where both teams score and allow a lot give every starter extra possessions. Target points and PRA overs here: ' + ', '.join('%s @ %s' % (g['away'], g['home']) for g in top) + '. Avoid unders on stars in these spots.']))
        inj = [(t, x) for t, x in out.items() if x and any(t in (g['home'], g['away']) for g in bd['games'])]
        if inj: strat.append(dict(title='Strategy: the injury ripple', body=['When a high-minute player sits, his shots and assists are redistributed. Look at his team-mates: ' + '; '.join('%s without %s' % (nm[t], ', '.join(L['players'][i]['name'] for i in x)) for t, x in inj[:4]) + '. Lines are built from season averages, so they lag the new roles.']))
        hot = sorted([x for x in (dict(name=p['name'], pid=p['pid'], stat=p['label'], mean=p['mean'], f=_form(S, p['pid'], p['stat'])) for p in bd['props'] if p['stat'] == 'pts') if x['f'] is not None], key=lambda x: x['f'] - x['mean'])
        if len(hot) > 6: strat.append(dict(title='Strategy: hot hands and cold streaks', body=['Form matters but regresses. Streakiest scorers right now (last five vs season): ' + '; '.join('%s %.1f vs %.1f' % (x['name'], x['f'], x['mean']) for x in hot[-3:][::-1]) + '. Coldest: ' + '; '.join('%s %.1f vs %.1f' % (x['name'], x['f'], x['mean']) for x in hot[:3]) + '. Back a rebound for the cold shooters, not an automatic under.']))
        fb = sorted(bd['first'], key=lambda x: -x['p'])[:5]; strat.append(dict(title='Strategy: first basket value', body=['First-basket odds follow shot volume among starters. Top five: ' + ', '.join('%s (%s, %d%%)' % (x['name'], x['team'], round(x['p'] * 100)) for x in fb) + '. Longer prices on second options hold the value; the favourite is rarely worth the premium.']))
    strat.append(dict(title='How to read these picks', body=['Confidence comes from the gap between our blended projection and the posted line. STRONG is a gap over half a standard-deviation unit; LEAN is smaller. Lines are priced from the same engine that simulates the games, so edges are thin and variance is large. Use these as angles, not guarantees.']))
    return dict(day=S.day, date=dt(S.day), games=games, strategy=strat)
TT = {}
def ttinfo(S):
    N = S.night if S else None; run = bool(N and N.get('rt'))
    return dict(on=TT.get('on', False), auto=TT.get('auto', True), gap=TT.get('gap', 300), paused=TT.get('paused', False), speed=TT.get('speed', 1), running=run, next_in=max(0, TT.get('next_at', 0) - time.time()) if TT.get('on') and not N and not TT.get('paused') and TT.get('auto') else None)
def handle(path, q, L, S, C, GAMES, avail=False):
    p = path[len('/api/ref/'):]
    sig = [S.gid, S.day, S.po_games, S.phase, len(S.injlog)] if S else [0]
    if C: sig.append(len(C.trades) + len(C.cpu_trades))
    sig.append([(k, g.over) for k, g in GAMES.items()])
    if p == 'pulse': return dict(sig=sig, live=live_list(L, GAMES, S), season=bool(S), tonight=tonight(L, S), tt=ttinfo(S), career=bool(C) or avail, day=(dt(S.day) if S else None), phase=S.phase if S else None)
    if p == 'boot': return dict(teams=meta(L), divs=L['divs'], season=bool(S), my=S.my if S else None)
    if p == 'scores': return scoreboard(L, S, q.get('day'), (q['po'] == '1') if 'po' in q else None)
    if p == 'game': return S.box(int(q['day']), q['home'], q['away'], q.get('po') == '1')
    if p == 'live': return livegame(L, GAMES, q['id'], int(q.get('since', 0)), S)
    if p == 'news': return dict(items=news(L, S, C, GAMES))
    if p == 'standings': return dict(st=S.standings(), series=S.series, playin=S.playin, champion=S.champion, phase=S.phase) if S else dict(noseason=True)
    if p == 'team': return team(L, S, C, q['abbr'])
    if p == 'player': return player(L, S, C, q['id'])
    if p == 'props': return props_hub(L, S)
    if p == 'search': return search(L, q.get('q', ''))
    if p == 'leaders': return dict(cats={k: S.leaders(k, 10) for k in ('pts', 'reb', 'ast', 'stl', 'blk', 'fg%', '3p%', 'ts')}) if S else dict(noseason=True)
    if p == 'awards': return S.awards() if S else dict(noseason=True)
    raise KeyError(p)
