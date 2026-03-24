import urllib.request
import json
import traceback

try:
    req = urllib.request.Request(
        'http://localhost:8000/api/report/generate',
        method='POST',
        headers={'Content-Type': 'application/json'},
        data=b'{"reportType": "daily"}'
    )
    res = urllib.request.urlopen(req).read().decode('utf-8')
    print("SUCCESS", res)
    with open('report_out.txt', 'w', encoding='utf-8') as f:
        f.write(res)
except Exception as e:
    print("ERROR")
    traceback.print_exc()