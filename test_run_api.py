import urllib.request
import json
import time

try:
    print("Triggering run...")
    req = urllib.request.Request('http://localhost:8000/api/crawler/run', method='POST')
    res = urllib.request.urlopen(req)
    print("Trigger Response:", res.read())

    print("Waiting 15 seconds for background task to finish...")
    time.sleep(15)

    print("Fetching overview...")
    req = urllib.request.Request('http://localhost:8000/api/dashboard/overview')
    res = urllib.request.urlopen(req)
    data = json.loads(res.read())['data']
    print("Trend:", data.get('trendData'))
    print("Price:", data.get('priceDistribution'))
    print("Platform:", data.get('platformRatio'))
except Exception as e:
    print("Error:", e)
