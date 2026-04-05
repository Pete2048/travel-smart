# -*- coding: utf-8 -*-
"""
配置管理
"""
import os
import yaml
from pathlib import Path
from loguru import logger

PROJECT_ROOT = Path(__file__).parent.parent.parent


def load_api_keys():
    """加载 API Keys"""
    config_path = PROJECT_ROOT / "config" / "api_keys.yaml"
    if not config_path.exists():
        logger.warning(f"配置文件不存在: {config_path}，使用环境变量")
        return {}
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# ---- 高德配置 ----
AMAP_KEY = os.getenv("AMAP_KEY", "") or load_api_keys().get("amap", {}).get("key", "")
AMAP_JS_KEY = os.getenv("AMAP_JS_KEY", "") or load_api_keys().get("amap", {}).get("js_key", "")
AMAP_BASE_URL = "https://restapi.amap.com/v3"

# ---- LLM 配置 ----
LLM_CONFIG = {
    "provider": os.getenv("LLM_PROVIDER", "minimax"),
    "api_key": os.getenv("MINIMAX_API_KEY", "") or load_api_keys().get("llm", {}).get("api_key", ""),
    "base_url": os.getenv("LLM_BASE_URL", "https://api.minimaxi.com"),
    "model": os.getenv("LLM_MODEL", "MiniMax-Text-01"),
}

# ---- 评分权重配置 ----
SCORING_WEIGHTS = {
    "highway": {"distance": 0.4, "rating": 0.3, "price": 0.1, "detour": 0.2},
    "hotel": {"distance": 0.2, "rating": 0.3, "price": 0.3, "next_day": 0.2},
    "taxi": {"distance": 0.5, "rating": 0.2, "price": 0.1, "next_day": 0.2},
}
