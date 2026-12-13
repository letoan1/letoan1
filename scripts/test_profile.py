from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree
from update import ZONE, WEEK, card, render

start = datetime(2026,12,6,17,tzinfo=timezone.utc).astimezone(ZONE)
assert start.hour == 0 and start.weekday() == 0
assert len({item['gif'] for item in WEEK}) == 7
for index in range(7):
    day = start + timedelta(days=index)
    values = (120, 55, 16, 7)
    text = render('Header\n<!-- daily:start --><!-- daily:end -->\nEnd',day,values)
    assert WEEK[index]['gif'] in text and text.startswith('Header') and text.endswith('End')
    assert text == render(text,day,values)
    assert text == render(text,day+timedelta(days=7),values)
    assert WEEK[index-1]['gif'] in render(text,day-timedelta(seconds=1),values)
for values in [(0,0,0,0),(99,0,0,0),(100,0,0,0),(5000,678,127,12345)]:
    ElementTree.fromstring(card(*values))
print('Passed weekly rotation, midnight boundaries, repeatability and SVG checks')
