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
    if (not isinstance(values, list) or len(values) != 2 or
            any(type(n) is not int for n in values) or not 0 <= values[1] <= values[0]):
        raise ValueError("Expected two aggregate commit counts")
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
    return (*commit_totals(os.environ['PROFILE_COMMIT_TOTALS']), activity['totalPullRequestContributions'], repos, stars)

def card(commits, recent, prs, repos, stars):
    xp = commits + 5*prs + 10*repos + 2*stars
    level = 1 + xp//100
    rank = 'EDCBAS'[min(5,level//5)]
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
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 380" width="980" height="380">
<title>Le Van Toan • Level {level} • {commits} lifetime commits, {recent} in 12 months, {prs} PRs, {repos} repositories, {stars} stars</title>
<defs>
 <linearGradient id="bg" x2="1" y2=".4"><stop stop-color="#101e49"/><stop offset=".6" stop-color="#060e22"/><stop offset="1" stop-color="#201045"/></linearGradient>
 <linearGradient id="edge"><stop stop-color="#69faff"/><stop offset=".5" stop-color="#3067ff"/><stop offset="1" stop-color="#ae75ff"/></linearGradient>
 <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M0 34V0H34" fill="none" stroke="#6fafff" opacity=".09"/></pattern>
</defs>
<rect width="980" height="380" rx="12" fill="url(#bg)"/>
<rect width="980" height="380" fill="url(#grid)"/>
<path d="M12 50L50 12H930L968 50V330L930 368H50L12 330Z" fill="none" stroke="url(#edge)" stroke-width="2"/>
<path d="M14 106V52L53 14H135 M845 366H927L966 328V274" fill="none" stroke="url(#edge)" stroke-width="5"/>
<g font-family="Menlo,Consolas,monospace" fill="#edfaff">
<text x="54" y="54" fill="#6feaff" font-size="19" letter-spacing="4">[ SYSTEM STATUS ]</text>
<text x="54" y="111" font-family="Arial,sans-serif" font-weight="bold" font-size="44">LE VAN TOAN</text>
<text x="56" y="146" font-size="19" fill="#afcaff" letter-spacing="2">CLASS / SOFTWARE MAKER</text>
<text x="782" y="59" text-anchor="end" font-size="18" fill="#afcaff" letter-spacing="3">LEVEL</text>
<text x="782" y="123" text-anchor="end" font-size="62" font-weight="bold">{level:02}</text>
<g transform="translate(875 94)">
<path d="M0 -63L55 -31V31L0 63L-55 31V-31Z" stroke="#a886ff" fill="#231b56" stroke-width="2"/>
<path d="M0 -55L48 -27V27L0 55L-48 27V-27Z" stroke="#715bc5" fill="none"/>
<text text-anchor="middle" y="12" font-weight="bold" font-size="55" fill="#e0d7ff">{rank}</text>
<text text-anchor="middle" y="35" font-size="14" fill="#ccbfff">RANK</text></g>
<text x="55" y="195" font-size="19" fill="#6feaff">EXP</text>
<rect x="110" y="180" width="680" height="13" rx="2" fill="#20365d"/>
<rect x="110" y="180" width="{6.8*(xp%100):.1f}" height="13" rx="2" fill="url(#edge)"/>
<text x="925" y="195" text-anchor="end" font-size="19">{xp%100} / 100</text>
<path d="M52 218H928M215 238V338M398 238V338M581 238V338M764 238V338" stroke="#324878"/>
{rows}</g></svg>
'''

def render(text, day, values):
    version = hashlib.sha256(card(*values).encode()).hexdigest()[:16]
    clip = WEEK[day.weekday()]
    assert clip['day'] == day.strftime('%A')
    alt = escape(clip['title'], quote=True)
    block = f'''<!-- daily:start -->
<p align="center">
  <a href="{clip['source']}">
    <img src="{clip['gif']}" width="100%" alt="{alt} via Tenor">
  </a>
</p>

<a href="./scripts/README.md"><img src="https://raw.githubusercontent.com/letoan1/letoan1/main/status.svg?v={version}" width="100%" alt="GitHub stats — {values[0]:,} lifetime commits, {values[1]:,} commits and {values[2]} public pull requests in 12 months, {values[3]} public original repos and {values[4]} stars"></a>
<!-- daily:end -->'''
    updated, count = re.subn(r'<!-- daily:start -->.*?<!-- daily:end -->',lambda _:block,text,flags=re.S)
    if count != 1:
        raise ValueError('Expected one daily profile block')
    return updated

if __name__ == '__main__':
    today = datetime.now(ZONE)
    values = stats()
    readme = Path('README.md')
    updated = render(readme.read_text(), today, values)
    Path('status.svg').write_text(card(*values))
    readme.write_text(updated)
    print(today.date(), WEEK[today.weekday()]['title'], values)
