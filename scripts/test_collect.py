from datetime import date, datetime
from unittest.mock import patch
from collect import history, summarize, ZONE

today = date(2026, 12, 13)
stamps = ['2025-12-13T02:00:00Z','2026-12-10T17:00:00Z','2026-12-11T22:59:00Z',
          '2026-12-11T23:00:00Z','2026-12-13T01:00:00Z']
rows = [[1,str(i),t,i==1] for i,t in enumerate(stamps)]
with patch('collect.page',return_value={'n':5,'items':rows}):
    merged = history('one') | history('two')
    assert summarize(merged,today,5) == [5,4,3,2]
for data, minimum in [(merged,6),({k:(v[0],False) for k,v in merged.items()},1)]:
    try:
        summarize(data,today,minimum)
    except RuntimeError:
        continue
    raise AssertionError("Incomplete search accepted")
with patch('collect.page',return_value={'n':6,'items':rows}):
    try:
        history('test')
    except RuntimeError:
        pass
    else:
        raise AssertionError("Unexpected page size accepted")
print('Passed timezone boundaries, duplicate tokens, incomplete access and pagination checks')
