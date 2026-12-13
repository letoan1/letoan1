from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree
from update import ZONE, WEEK, card, render, commit_totals

start = datetime(2026,12,6,17,tzinfo=timezone.utc).astimezone(ZONE)
assert start.hour == 0 and start.weekday() == 0
assert len({item['gif'] for item in WEEK}) == 7
for index in range(7):
    day = start + timedelta(days=index)
    values = (120, 60, 55, 16, 7, 3, 6)
    text = render('Header\n<!-- daily:start --><!-- daily:end -->\nEnd',day,values)
    assert WEEK[index]['gif'] in text and text.startswith('Header') and text.endswith('End')
    assert text == render(text,day,values)
    assert text == render(text,day+timedelta(days=7),values)
    assert WEEK[index-1]['gif'] in render(text,day-timedelta(seconds=1),values)
for values in [(0,0,0,0),(99,0,0,0),(100,0,0,0),(5000,678,127,12345)]:
    ElementTree.fromstring(card(values[0], 0, *values[1:], 0, 0))
print('Passed weekly rotation, midnight boundaries, repeatability and SVG checks')

assert commit_totals('[1234, 567, 11, 23]') == (1234,567,11,23)
for bad in ('[]','[1,2,0,0]','[true,0,0,0]','[1,0,0,-1]','[1,2]','[1,-1]','[true,0]','[2,1,"extra"]','{"total":2}', '["repo",0]'):
    try:
        commit_totals(bad)
    except ValueError:
        continue
    raise AssertionError('Invalid input accepted')
sample = card(2500,1250,31,21,6,12,101)
assert '2,500' in sample and '1,250' in sample
assert 'Level 29' in sample and '>77 / 100<' in sample and '>C<' in sample
assert 'Level 29' in card(2500,0,31,21,6,12,101)
print("Passed aggregate validation and lifetime XP checks")

values = (120, 60, 55, 16, 7, 3, 6)
def image_url(numbers):
    doc = render(text, start, numbers)
    return doc.split('src="')[-1].split('"')[0]

assert 'status.svg?v=' in image_url(values)
assert image_url(values) != image_url((values[0]+1, *values[1:]))
print("Passed stats URL versioning checks")

from update import achievements, rank_for, BADGES
for i, (floor, rank) in enumerate(zip([1,10,20,35,50,75,100,150,200],
                                     ['E','D','C','B','A','S','SS','SSS','EX'], strict=True)):
    assert rank_for(floor)[1] == rank
    if i:
        assert rank_for(floor-1)[1] != rank
    ElementTree.fromstring(card(100*(floor-1),0,0,0,0,0,0))
limits = [100,30,100,50,100,10000]
assert not achievements([n-1 for n in limits],[])[0]
for i in range(6):
    counts = [0]*6
    counts[i] = limits[i]
    assert achievements(counts,[])[0] == {BADGES[i][0]}
all_badges = achievements(limits,[])[0]
assert len(all_badges) == 6
assert achievements([0]*6,all_badges)[0] == all_badges
assert image_url(values) != image_url((*values[:5], 30, 6))
print("Passed 9 ranks, 6 unlock thresholds and persistent unlocks")

from update import rotate_only
before = render(text, start, values)
after = rotate_only(before, start+timedelta(days=1))
assert WEEK[1]['gif'] in after
assert before.split('</p>')[1] == after.split('</p>')[1]

tomorrow = start + timedelta(days=1)
new_values = (values[0]+1, *values[1:])
refreshed = render(before, tomorrow, new_values)
assert refreshed.split('</p>')[0] == after.split('</p>')[0]
assert refreshed.split('</p>')[1] != before.split('</p>')[1]
assert render(refreshed, tomorrow, new_values) == refreshed
assert render(before, tomorrow, values) == after
assert render(before, start, new_values).split('</p>')[0] == before.split('</p>')[0]
print("Passed missed rotation recovery with changed and unchanged stats, and same-day refresh")
