import json
import redis
from typing import Optional, Dict, List, Any

class RedisClient:
    def __init__(self, host: str = '127.0.0.1', port: int = 6379, db: int = 0):
        self.client = redis.Redis(
            host=host,
            port=port,
            db=db,
            decode_responses=True
        )
    
    def set(self, key: str, value: Any, ex: int = 300) -> bool:
        """设置缓存
        
        Args:
            key: 缓存键
            value: 缓存值
            ex: 过期时间（秒）
            
        Returns:
            bool: 是否设置成功
        """
        try:
            if not isinstance(value, (str, bytes, int, float)):
                value = json.dumps(value)
            return self.client.set(key, value, ex=ex)
        except Exception as e:
            print(f"Redis set error: {e}")
            return False
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存
        
        Args:
            key: 缓存键
            
        Returns:
            Any: 缓存值，不存在返回None
        """
        try:
            value = self.client.get(key)
            if value:
                try:
                    return json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    return value
            return None
        except Exception as e:
            print(f"Redis get error: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 是否删除成功
        """
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            print(f"Redis delete error: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """检查键是否存在
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 是否存在
        """
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            print(f"Redis exists error: {e}")
            return False

# 全局Redis客户端实例
redis_client = RedisClient()
