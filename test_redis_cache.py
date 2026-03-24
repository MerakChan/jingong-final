import asyncio
from backend.utils.redis_client import redis_client
from backend.services import dashboard_service

async def test_redis_cache():
    print("=== 测试Redis缓存功能 ===")
    
    # 1. 清空缓存
    redis_client.delete("dashboard")
    redis_client.delete("trend")
    print("1. 缓存已清空")
    
    # 2. 第一次调用 - 应该从数据库获取
    print("\n2. 第一次调用 get_dashboard_overview()")
    import time
    start_time = time.time()
    dashboard_data = await dashboard_service.get_dashboard_overview()
    end_time = time.time()
    print(f"   耗时: {end_time - start_time:.3f}秒")
    print(f"   数据: {dashboard_data.keys()}")
    
    # 3. 第二次调用 - 应该从缓存获取
    print("\n3. 第二次调用 get_dashboard_overview()")
    start_time = time.time()
    cached_dashboard = await dashboard_service.get_dashboard_overview()
    end_time = time.time()
    print(f"   耗时: {end_time - start_time:.3f}秒")
    print(f"   数据: {cached_dashboard.keys()}")
    
    # 4. 测试trend数据
    print("\n4. 第一次调用 get_trend_data()")
    start_time = time.time()
    trend_data = await dashboard_service.get_trend_data()
    end_time = time.time()
    print(f"   耗时: {end_time - start_time:.3f}秒")
    print(f"   数据: {trend_data}")
    
    # 5. 第二次调用trend数据 - 应该从缓存获取
    print("\n5. 第二次调用 get_trend_data()")
    start_time = time.time()
    cached_trend = await dashboard_service.get_trend_data()
    end_time = time.time()
    print(f"   耗时: {end_time - start_time:.3f}秒")
    print(f"   数据: {cached_trend}")
    
    # 6. 检查Redis中的key
    print("\n6. 检查Redis中的key")
    import redis
    r = redis.Redis(host='127.0.0.1', port=6379, db=0, decode_responses=True)
    keys = r.keys('*')
    print(f"   Redis中的key: {keys}")
    
    if 'dashboard' in keys:
        print("   dashboard 缓存存在")
    if 'trend' in keys:
        print("   trend 缓存存在")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    asyncio.run(test_redis_cache())
