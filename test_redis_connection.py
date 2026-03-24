import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

import asyncio
import redis

# 测试Redis连接
def test_redis_connection():
    print("=== 测试Redis连接 ===")
    try:
        r = redis.Redis(host='127.0.0.1', port=6379, db=0, decode_responses=True)
        r.ping()
        print("✓ Redis连接成功")
        
        # 测试设置和获取
        r.set('test_key', 'test_value', ex=60)
        value = r.get('test_key')
        print(f"✓ 设置并获取值: {value}")
        
        # 测试删除
        r.delete('test_key')
        value = r.get('test_key')
        print(f"✓ 删除后值: {value}")
        
        # 查看所有key
        keys = r.keys('*')
        print(f"✓ Redis中的key: {keys}")
        
    except Exception as e:
        print(f"✗ Redis连接失败: {e}")

if __name__ == "__main__":
    test_redis_connection()
