"""2026년 11월 실측 검증: 하루 전 예보(git 이력의 forecast.json)와 기관 공개 실시간 주차 대수를 비교한다.

실시간 대수에는 밤에도 빠지지 않는 장기 주차 약 1,000대가 들어 있다. 그날 0~5시 최솟값에서
예보의 새벽 값을 뺀 만큼을 장기 주차로 보고 덜어 내, 예보와 같은 기준(24시간 미만 체류)으로 맞춘다.

사용: python pipeline/validate_live.py realtime.csv  →  raw/live_2026_11.json
realtime.csv는 "YYYY-MM-DD HH:MM,대수" 줄로 된 30분 간격 기록이다.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAP = 2200


def snapshots():
    """forecast.json을 바꾼 커밋마다 (생성 시각, 내용)."""
    out = subprocess.run(['git', 'log', '--format=%h', '--', 'site/data/forecast.json'],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    snaps = []
    for h in out:
        try:
            d = json.loads(subprocess.run(['git', 'show', f'{h}:site/data/forecast.json'], cwd=ROOT,
                                          capture_output=True, check=True).stdout.decode('utf-8'))
            snaps.append((datetime.strptime(d['generated'][:16], '%Y-%m-%d %H:%M'), h, d))
        except Exception:
            pass
    return sorted(snaps, key=lambda x: x[0])


def day_ahead(snaps, day):
    """그날 0시 전에 만든 마지막 예보."""
    cut = datetime.combine(day, datetime.min.time())
    prev = [s for s in snaps if s[0] < cut and any(x['date'] == day.isoformat() for x in s[2]['days'])]
    return prev[-1] if prev else None


def main(csv):
    r = pd.read_csv(csv, names=['t', 'n'], parse_dates=['t']).dropna()
    r = r[pd.to_numeric(r.n, errors='coerce').notna()]
    r['n'] = r.n.astype(int)
    snaps = snapshots()
    res = []
    for day, g in r.groupby(r.t.dt.date):
        g = g.set_index('t').n
        night = g[(g.index.hour < 5)]
        if len(night) < 6 or g.index.hour.max() < 23:
            continue   # 하루가 온전하지 않은 날은 뺀다
        s = day_ahead(snaps, day)
        if s is None:
            continue
        x = next(v for v in s[2]['days'] if v['date'] == day.isoformat())
        fc = x['hours']
        phantom = int(night.min() - min(fc[0:5]))
        hourly = g.groupby(g.index.hour).mean() - phantom        # 시간대별 실측(장기 주차 제외)
        hrs = [h for h in range(7, 24) if h in hourly.index]
        act = [round(float(hourly[h])) for h in hrs]
        pk_a, pk_f = int(max(act)), int(x['peak'])
        lvl = lambda v: sum(v >= CAP * p for p in (0.3, 0.5, 0.7, 0.9))
        res.append({
            'date': day.isoformat(), 'issued': s[0].strftime('%m/%d %H:%M'),
            'dome': any(e.get('place') == 'KSPO DOME' for e in x.get('events', [])),
            'events': [e['title'] for e in x.get('events', []) if e.get('big')],
            'phantom': phantom, 'hours': hrs, 'actual': act, 'forecast': [fc[h] for h in hrs],
            'rawPeak': int(g.max()), 'peakActual': pk_a, 'peakForecast': pk_f,
            'peakErr': round((pk_f - pk_a) / pk_a, 3),
            'mae': round(sum(abs(a - fc[h]) for a, h in zip(act, hrs)) / len(hrs)),
            'gradeActual': lvl(pk_a), 'gradeForecast': x.get('grade'), 'probs': x.get('probs'),
            'busy': x.get('busy'), 'risk': x.get('risk'),
        })
        print(day, s[0], f"장기 {phantom} 실측최대 {pk_a} 예보최대 {pk_f} 오차 {res[-1]['peakErr']:+.0%} "
              f"MAE {res[-1]['mae']} 등급 실측 {lvl(pk_a)} 예보 {x.get('grade')} 확률 {x.get('probs')}")
    out = ROOT / 'raw' / 'live_2026_11.json'
    json.dump({'source': '기관 홈페이지 주차장 예상 이용률 안내의 실시간 주차 대수(30분 간격 기록)',
               'capacity': CAP, 'days': res}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('→', out)


if __name__ == '__main__':
    main(sys.argv[1])
