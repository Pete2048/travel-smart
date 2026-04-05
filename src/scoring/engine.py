# -*- coding: utf-8 -*-
"""
推荐评分引擎
"""
import math
from typing import List
from ..config.settings import SCORING_WEIGHTS


class ScoreEngine:
    """
    多因子加权评分引擎

    支持场景：
    - highway：高速出口推荐
    - hotel：住宿推荐
    - taxi：打车点推荐
    """

    def __init__(self, scene: str = "highway"):
        self.weights = SCORING_WEIGHTS.get(scene, SCORING_WEIGHTS["highway"])

    def score(self, item: dict) -> float:
        """
        对单个候选项打分，返回 0-100 分

        Args:
            item: {
                "distance": float,      # 距当前位置距离（米）
                "rating": float,         # 评分（1-5）
                "price": float,          # 价格得分（1-5，越便宜越高）
                "detour": float,         # 绕行距离（米）
                "next_day_distance": float,  # 距次日目的地距离（米）
            }
        Returns: 0-100 分
        """
        w = self.weights

        # 距离得分：距离越近分越高，用指数衰减
        dist = item.get("distance", 999999)
        dist_score = 100 * math.exp(-dist / 30000) if dist < 100000 else 0

        # 评分得分：直接映射到 0-100
        rating = item.get("rating", 3.0)
        rating_score = (rating / 5.0) * 100

        # 价格得分：越便宜越高
        price = item.get("price", 3.0)
        price_score = (price / 5.0) * 100

        # 绕行得分：绕行越少越好
        detour = item.get("detour", 0)
        detour_score = 100 * math.exp(-detour / 15000) if detour < 50000 else 0

        # 顺路程度：距次日目的地越近越好
        next_dist = item.get("next_day_distance", 999999)
        next_score = 100 * math.exp(-next_dist / 50000) if next_dist < 200000 else 0

        total = (
            w.get("distance", 0.4) * dist_score
            + w.get("rating", 0.3) * rating_score
            + w.get("price", 0.1) * price_score
            + w.get("detour", 0.2) * detour_score
            + w.get("next_day", 0.2) * next_score
        )

        return round(total, 1)

    def rank(self, items: List[dict], top: int = 3) -> List[dict]:
        """
        对候选项列表打分并排序

        Args:
            items: 候选项列表
            top: 返回前几名

        Returns: 排序后的列表（包含 score 字段）
        """
        scored = []
        for item in items:
            s = self.score(item)
            scored.append({**item, "score": s})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top]
