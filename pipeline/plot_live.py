"""raw/live_2026_11.json → 조용필 공연 주간(11/27~29) 예보 대 실측 그래프 PNG."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
plt.rcParams['font.family'] = ['Malgun Gothic', 'NanumGothic', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

d = json.load(open(ROOT / 'raw' / 'live_2026_11.json', encoding='utf-8'))
CAP = d['capacity']
days = [x for x in d['days'] if x['date'] in ('2026-11-27', '2026-11-28', '2026-11-29')]
WD = {'2026-11-27': '금', '2026-11-28': '토', '2026-11-29': '일'}
LV = ['여유', '보통', '다소 혼잡', '혼잡', '만차']
INK, FC, AG, GRID = '#1F2A26', '#1E8A5A', '#D9822B', '#C9D2CE'

fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), sharey=True, dpi=150)
for ax, x in zip(axes, days):
    h = x['hours']
    ax.axhline(CAP * 0.9, color=GRID, lw=1, ls=(0, (4, 3)))
    ax.axhline(CAP, color='#9AA5A0', lw=1)
    ax.text(22.9, CAP + 25, '정원 2,200대', fontsize=8, color='#6B7772', va='bottom', ha='right')
    ax.text(22.9, CAP * 0.9 - 25, '만차 경계 90%', fontsize=8, color='#6B7772', va='top', ha='right')
    ax.plot(h, x['forecast'], color=FC, lw=2.2, ls=(0, (5, 2)), label='하루 전 예보 (올팍타이밍)')
    ax.plot(h, x['actual'], color=INK, lw=2.4, label='실측 (기관 실시간 대수, 장기 주차 제외)')
    if x['date'] == '2026-11-28':
        v = round(CAP * 1.12) - x['phantom']
        ax.plot([17, 21], [v, v], color=AG, lw=3, solid_capstyle='butt', label='기관 예상 이용률 112% (같은 기준 환산)')
    m, dd = x['date'][5:7].lstrip('0'), x['date'][8:].lstrip('0')
    ax.set_title(f"{m}월 {dd}일({WD[x['date']]})  최대 예보 {x['peakForecast']:,} · 실측 {x['peakActual']:,}대",
                 fontsize=10.5, color=INK, loc='left')
    pr = x['probs'] or [0] * 5
    ax.text(0.02, 0.97, f"예보 등급 {LV[x['gradeForecast']]} (혼잡 이상 {round(sum(pr[3:]) * 100)}%, 만차 {round(pr[4] * 100)}%)\n실제 등급 {LV[x['gradeActual']]}",
            transform=ax.transAxes, fontsize=8.5, va='top', color='#3C4843')
    ax.set_xticks(range(8, 24, 2)); ax.set_xticklabels([f'{t}시' for t in range(8, 24, 2)], fontsize=8)
    ax.set_xlim(7, 23); ax.set_ylim(0, 2750)
    ax.grid(axis='y', color='#EEF2F0'); ax.tick_params(axis='y', labelsize=8)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
axes[0].set_ylabel('주차 대수 (동2문·남2문·북2문)', fontsize=9)
hs, ls = [], []
for ax in axes:
    for hh, ll in zip(*ax.get_legend_handles_labels()):
        if ll not in ls:
            hs.append(hh); ls.append(ll)
fig.legend(hs, ls, loc='lower center', ncol=3, fontsize=9, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'site' / 'img' / 'live_2026_11.png'
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, facecolor='white')
print('→', out)
