"""Render the daily profile. Run from the repository root."""
import hashlib
import json
import re
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from html import escape

WEEK = json.loads(Path('scripts/week.json').read_text())
ZONE = ZoneInfo('Asia/Ho_Chi_Minh')
QUERY = """
query($cursor:String) {
  user(login:"letoan1") {
    contributionsCollection {
      totalPullRequestContributions
    }
    repositories(privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false,
                 first:100, after:$cursor) {
      pageInfo {hasNextPage endCursor}
      nodes {stargazerCount}
    }
  }
}
"""

def commit_totals(raw):
    values = json.loads(raw)
    if (not isinstance(values, list) or len(values) != 4 or
            any(type(n) is not int for n in values) or not all(0 <= n <= values[0] for n in values[1:])):
        raise ValueError("Expected four aggregate counts")
    return tuple(values)

def stats():
    stars = repos = 0
    args = ['gh','api','graphql','-f','query='+QUERY]
    page = []
    while True:
        response = json.loads(subprocess.check_output(args+page,timeout=30))
        user = response['data']['user']
        items = user['repositories']
        repos += len(items['nodes'])
        stars += sum(r['stargazerCount'] for r in items['nodes'])
        if not items['pageInfo']['hasNextPage']:
            break
        page = ['-f','cursor='+items['pageInfo']['endCursor']]
    activity = user['contributionsCollection']
    total, recent, streak, nights = commit_totals(os.environ['PROFILE_COMMIT_TOTALS'])
    return total, recent, activity['totalPullRequestContributions'], repos, stars, streak, nights

RANKS = [
    (1, 'E', 'Awakened', '#c4d1e7'),
    (10, 'D', 'Hunter', '#57efb0'),
    (20, 'C', 'Elite Hunter', '#58cbff'),
    (35, 'B', 'Knight', '#c395ff'),
    (50, 'A', 'High Knight', '#ffb560'),
    (75, 'S', 'National Hunter', '#ff637e'),
    (100, 'SS', 'Shadow Commander', '#fb83ef'),
    (150, 'SSS', 'Monarch', '#ffe678'),
    (200, 'EX', 'Shadow Monarch', '#f4fbff'),
]

def rank_for(level):
    return next(row for row in reversed(RANKS) if level >= row[0])

BADGES = [
    ('First Blood',100,'commits','M0 -17C-3 -9 -12 -2 -12 4A12 12 0 1 0 12 4C12 -2 3 -9 0 -17ZM-6 4Q-6 9 -1 10'),
    ('Unstoppable',30,'days','M2 -17Q5 -9 -1 -4L-7 -10Q-22 12 0 16Q18 15 12 -6L8 -2Q9 -10 2 -17ZM0 14Q-8 10 1 2Q8 11 0 14Z'),
    ('Night Hunter',100,'night commits','M3 -15A15 15 0 1 0 15 5A13 13 0 0 1 3 -15ZM11 -13V-5M7 -9H15'),
    ('Shadow Army',50,'repos','M0 -14L17 -6L0 2L-17 -6ZM-17 1L0 9L17 1M-17 8L0 16L17 8'),
    ('Rising Star',100,'stars','M0 -16L5 -5L16 -4L8 4L10 15L0 9L-10 15L-8 4L-16 -4L-5 -5Z'),
    ('No Life',10000,'commits','M0 -13C-16 -13 -19 5 -9 9V15H9V9C19 5 16 -13 0 -13ZM-8 -1L-4 2M8 -1L4 2M-3 15V10M3 15V10'),
]

def achievements(counts, previous):
    earned = set(previous)
    panels = ''
    for i, ((name, goal, unit, icon), value) in enumerate(zip(BADGES, counts, strict=True)):
        if value >= goal:
            earned.add(name)
        done = name in earned
        color = '#6dfadd' if done else '#91a6ce'
        stroke = '#2a897f' if done else '#34466b'
        fill = '#0a2c37' if done else '#101a35'
        label = f'{goal:,} {unit}' if done else f'{value:,} / {goal:,} {unit}'
        panels += f'''<g transform="translate({44+300*(i%3)} {424+94*(i//3)})">
<rect width="290" height="82" rx="9" fill="{fill}" stroke="{stroke}"/>
<g transform="translate(34 41)" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="{icon}"/></g>
<text x="65" y="32" font-size="20" font-weight="bold" fill="{'#ecfffa' if done else '#c5d2ee'}">{name}</text>
<text x="65" y="59" font-size="15" fill="{color}">{label}</text>
<path transform="translate(260 25)" d="{'M-7 0L-2 5L8 -6' if done else 'M-6 -1H6V8H-6ZM-4 -1V-4A4 4 0 0 1 4 -4V-1'}" fill="none" stroke="{color}" stroke-width="2.3" stroke-linecap="round"/>
</g>'''
    return earned,panels


def card(commits, recent, prs, repos, stars, streak, nights, previous=()):
    xp = commits + 5*prs + 10*repos + 2*stars
    level = 1 + xp//100
    _, rank, title, accent = rank_for(level)
    earned, panels = achievements((commits,streak,nights,repos,stars,commits),previous)
    next_rank = next((f'{r} AT LV {n}' for n,r,*_ in RANKS if n > level), 'MAX RANK')
    labels = ['COMMITS','COMMITS','PULL REQUESTS','REPOSITORIES','STARS']
    icons = [
        'M-16 0H-7M7 0H16M7 0A7 7 0 1 0 -7 0A7 7 0 1 0 7 0',
        'M-9 -7V7M9 7V-5Q9 -10 4 -10H0L4 -14M0 -10L4 -6M-6 -10A3 3 0 1 1 -12 -10A3 3 0 1 1 -6 -10M-6 10A3 3 0 1 1 -12 10A3 3 0 1 1 -6 10M12 10A3 3 0 1 1 6 10A3 3 0 1 1 12 10',
        'M-11 9V-10Q-11 -13 -7 -13H10V13H-7Q-15 13 -10 6H10M-5 -8V0',
        'M0 -15L4 -5L15 -4L7 3L9 14L0 9L-9 14L-7 3L-15 -4L-4 -5Z']
    icons.insert(1, 'M-12 -9H12V13H-12ZM-12 -2H12M-6 -13V-6M6 -13V-6M-5 5H5')
    captions = ['ALL TIME','LAST 12 MONTHS','LAST 12 MONTHS','PUBLIC · NON-FORK','PUBLIC · NON-FORK']
    rows = ''
    for i,(name,n,path) in enumerate(zip(labels,[commits,recent,prs,repos,stars],icons)):
        x = 57 + 183*i
        rows += f'''<g transform="translate({x} 250)">
          <path d="{path}" fill="none" stroke="#61eaff" stroke-width="2.6" stroke-linejoin="round"/>
          <text x="23" y="6" font-size="16" fill="#b4d3fc">{name}</text>
          <text x="-12" y="60" font-size="40" font-weight="bold">{n:,}</text>
          <text x="-10" y="87" font-size="14" fill="#94abd4">{captions[i]}</text>
        </g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 640" width="980" height="640">
<title>Le Van Toan • Level {level} • Rank {rank} · {title} • {len(earned)}/6 achievements • {commits} lifetime commits, {recent} in 12 months, {prs} PRs, {repos} repositories, {stars} stars</title>
<defs>
 <linearGradient id="bg" x2="1" y2=".4"><stop stop-color="#101e49"/><stop offset=".6" stop-color="#060e22"/><stop offset="1" stop-color="#201045"/></linearGradient>
 <linearGradient id="edge"><stop stop-color="#69faff"/><stop offset=".5" stop-color="#3067ff"/><stop offset="1" stop-color="{accent}"/></linearGradient>
 <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M0 34V0H34" fill="none" stroke="#6fafff" opacity=".09"/></pattern>
</defs>
<rect width="980" height="640" rx="12" fill="url(#bg)"/>
<rect width="980" height="640" fill="url(#grid)"/>
<path d="M12 50L50 12H930L968 50V590L930 628H50L12 590Z" fill="none" stroke="url(#edge)" stroke-width="2"/>
<path d="M14 106V52L53 14H135 M845 626H927L966 588V534" fill="none" stroke="url(#edge)" stroke-width="5"/>
<g font-family="Menlo,Consolas,monospace" fill="#edfaff">
<text x="54" y="54" fill="#6feaff" font-size="19" letter-spacing="4">[ SYSTEM STATUS ]</text>
<text x="54" y="111" font-family="Arial,sans-serif" font-weight="bold" font-size="44">LE VAN TOAN</text>
<text x="56" y="146" font-size="19" fill="#afcaff" letter-spacing="1.2" fill-opacity=".95">{title.upper()}  ·  SOFTWARE MAKER</text>
<text x="782" y="59" text-anchor="end" font-size="18" fill="#afcaff" letter-spacing="3">LEVEL</text>
<text x="782" y="123" text-anchor="end" font-size="62" font-weight="bold">{level:02}</text>
<g transform="translate(875 94)">
<path d="M0 -63L55 -31V31L0 63L-55 31V-31Z" stroke="{accent}" fill="#14213f" stroke-width="2"/>
<path d="M0 -55L48 -27V27L0 55L-48 27V-27Z" stroke="{accent}" fill="none"/>
<text text-anchor="middle" y="12" font-weight="bold" font-size="{55 if len(rank)==1 else 38}" fill="{accent}">{rank}</text>
<text text-anchor="middle" y="35" font-size="14" fill="#ccbfff">RANK</text></g>
<text x="55" y="195" font-size="19" fill="#6feaff">EXP</text>
<rect x="110" y="180" width="680" height="13" rx="2" fill="#20365d"/>
<rect x="110" y="180" width="{6.8*(xp%100):.1f}" height="13" rx="2" fill="url(#edge)"/>
<text x="925" y="195" text-anchor="end" font-size="19">{xp%100} / 100</text>
<path d="M52 218H928M215 238V338M398 238V338M581 238V338M764 238V338" stroke="#324878"/>
{rows}
<path d="M50 361H930" stroke="#324878"/>
<text x="46" y="399" font-size="19" fill="{accent}" letter-spacing="2">[ ACHIEVEMENTS ]  {len(earned)} / 6</text>
<text x="932" y="399" font-size="17" fill="#a8bde4" text-anchor="end">{'NEXT RANK / ' if next_rank != 'MAX RANK' else ''}{next_rank}</text>
{panels}</g></svg>
'''

def anime(day):
    clip = WEEK[day.weekday()]
    assert clip['day'] == day.strftime('%A')
    alt = escape(clip['title'], quote=True)
    return f'''<!-- daily:start -->
<p align="center">
  <a href="{clip['source']}">
    <img src="{clip['gif']}" width="100%" alt="{alt} via Tenor">
  </a>
</p>'''


def rotate_only(text, day):
    updated, count = re.subn(r'<!-- daily:start -->.*?</p>', lambda _: anime(day), text, flags=re.S)
    if count != 1:
        raise ValueError('Expected one anime block')
    return updated


def render(text, day, values, stats_only=False):
    if stats_only:
        current = re.findall(r'<!-- daily:start -->.*?</p>', text, flags=re.S)
        if len(current) != 1:
            raise ValueError('Missing or duplicate anime block')
        header = current[0]
    else:
        header = anime(day)
    version = hashlib.sha256(card(*values).encode()).hexdigest()[:16]
    block = f'''{header}

<a href="./scripts/README.md"><img src="https://raw.githubusercontent.com/letoan1/letoan1/main/status.svg?v={version}" width="100%" alt="GitHub stats — {values[0]:,} lifetime commits, {values[1]:,} commits and {values[2]} public pull requests in 12 months, {values[3]} public original repos and {values[4]} stars"></a>
<!-- daily:end -->'''
    updated, count = re.subn(r'<!-- daily:start -->.*?<!-- daily:end -->',lambda _:block,text,flags=re.S)
    if count != 1:
        raise ValueError('Expected one daily profile block')
    return updated

if __name__ == '__main__':
    today = datetime.now(ZONE)
    stats_only = os.environ.get('STATS_ONLY') == '1'
    if not os.environ.get('PROFILE_COMMIT_TOTALS'):
        if stats_only:
            raise SystemExit('Missing aggregate snapshot')
        path = Path('README.md')
        path.write_text(rotate_only(path.read_text(), today))
        print("Kept the last verified stats card.")
        raise SystemExit(0)
    current = stats()
    state = Path('scripts/unlocked.json')
    previous = set(json.loads(state.read_text())) if state.exists() else set()
    if not previous.issubset({row[0] for row in BADGES}):
        raise ValueError("Unknown achievement")
    total, _, _, repos, stars, streak, nights = current
    earned, _ = achievements((total,streak,nights,repos,stars,total),previous)
    values = (*current, sorted(earned))
    readme = Path('README.md')
    updated = render(readme.read_text(), today, values, stats_only=stats_only)
    Path('status.svg').write_text(card(*values))
    state.write_text(json.dumps(sorted(earned)) + "\n")
    readme.write_text(updated)
    print(today.date(), 'Stats only' if stats_only else WEEK[today.weekday()]['title'], len(earned), 'achievements')
