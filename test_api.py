import urllib.request
import json

try:
    req = urllib.request.Request('http://localhost:8000/api/dashboard/overview')
    res = urllib.request.urlopen(req)
    data = json.loads(res.read())['data']
    print("Trend:", data['trendData'])
    print("Price:", data['priceDistribution'])
    print("Platform:", data['platformRatio'])
except Exception as e:
    print("Error:", e)
