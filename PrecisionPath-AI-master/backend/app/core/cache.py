"""
Cache management for database optimization
"""

import time
import functools
from typing import Dict, Any, Callable, Optional, List
import logging
import asyncio

# Cache for model instances
_instance_cache: Dict[str, Dict[str, Any]] = {}
# Cache for query results
_query_cache: Dict[str, Dict[str, Any]] = {}
# Cache expiration times
_cache_expiry: Dict[str, float] = {}

# Default TTL in seconds
DEFAULT_INSTANCE_TTL = 300  # 5 minutes
DEFAULT_QUERY_TTL = 60  # 1 minute

# Cache size limits
MAX_INSTANCE_CACHE_SIZE = 1000
MAX_QUERY_CACHE_SIZE = 500

# Lock for thread safety
_cache_lock = asyncio.Lock()

async def get_from_instance_cache(model_name: str, item_id: str) -> Optional[Dict[str, Any]]:
    """
    Get an item from the instance cache
    
    Args:
        model_name: Name of the model
        item_id: ID of the item
        
    Returns:
        Cached item or None if not found
    """
    cache_key = f"{model_name}:{item_id}"
    if cache_key not in _instance_cache:
        return None
        
    # Check if cache entry has expired
    if _cache_expiry.get(cache_key, 0) < time.time():
        # Expired - remove from cache
        async with _cache_lock:
            _instance_cache.pop(cache_key, None)
            _cache_expiry.pop(cache_key, None)
        return None
        
    # Return cached item
    return _instance_cache[cache_key]

async def set_in_instance_cache(model_name: str, item_id: str, item: Dict[str, Any], ttl: int = DEFAULT_INSTANCE_TTL) -> None:
    """
    Store an item in the instance cache
    
    Args:
        model_name: Name of the model
        item_id: ID of the item
        item: Item data to cache
        ttl: Time to live in seconds
    """
    cache_key = f"{model_name}:{item_id}"
    
    async with _cache_lock:
        # Enforce cache size limits - remove oldest entries if needed
        if len(_instance_cache) >= MAX_INSTANCE_CACHE_SIZE:
            oldest_key = min(_cache_expiry.items(), key=lambda x: x[1])[0]
            _instance_cache.pop(oldest_key, None)
            _cache_expiry.pop(oldest_key, None)
            
        _instance_cache[cache_key] = item
        _cache_expiry[cache_key] = time.time() + ttl

async def invalidate_instance(model_name: str, item_id: str) -> None:
    """
    Remove an item from the instance cache
    
    Args:
        model_name: Name of the model
        item_id: ID of the item
    """
    cache_key = f"{model_name}:{item_id}"
    
    async with _cache_lock:
        _instance_cache.pop(cache_key, None)
        _cache_expiry.pop(cache_key, None)

async def get_from_query_cache(query_key: str) -> Optional[Any]:
    """
    Get query results from cache
    
    Args:
        query_key: Key for the query
        
    Returns:
        Cached query results or None if not found
    """
    if query_key not in _query_cache:
        return None
        
    # Check if cache entry has expired
    if _cache_expiry.get(query_key, 0) < time.time():
        # Expired - remove from cache
        async with _cache_lock:
            _query_cache.pop(query_key, None)
            _cache_expiry.pop(query_key, None)
        return None
        
    # Return cached results
    return _query_cache[query_key]

async def set_in_query_cache(query_key: str, results: Any, ttl: int = DEFAULT_QUERY_TTL) -> None:
    """
    Store query results in cache
    
    Args:
        query_key: Key for the query
        results: Query results to cache
        ttl: Time to live in seconds
    """
    async with _cache_lock:
        # Enforce cache size limits - remove oldest entries if needed
        if len(_query_cache) >= MAX_QUERY_CACHE_SIZE:
            oldest_key = min(_cache_expiry.items(), key=lambda x: x[1])[0]
            _query_cache.pop(oldest_key, None)
            _cache_expiry.pop(oldest_key, None)
            
        _query_cache[query_key] = results
        _cache_expiry[query_key] = time.time() + ttl

async def invalidate_query(query_key: str) -> None:
    """
    Remove query results from cache
    
    Args:
        query_key: Key for the query
    """
    async with _cache_lock:
        _query_cache.pop(query_key, None)
        _cache_expiry.pop(query_key, None)

def cached_query(ttl: int = DEFAULT_QUERY_TTL):
    """
    Decorator for caching query results
    
    Args:
        ttl: Time to live in seconds
        
    Returns:
        Decorated function
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Try to get from cache
            cached_result = await get_from_query_cache(cache_key)
            if cached_result is not None:
                logging.debug(f"Cache hit for {cache_key}")
                return cached_result
                
            # Execute the function
            result = await func(*args, **kwargs)
            
            # Store in cache
            await set_in_query_cache(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator

def clear_all_caches() -> None:
    """Clear all caches"""
    _instance_cache.clear()
    _query_cache.clear()
    _cache_expiry.clear()
