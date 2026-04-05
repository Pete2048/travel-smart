# -*- coding: utf-8 -*-
"""
场景一：高速堵车 → 推荐最佳下高速出口
"""
import math
from typing import Optional
from loguru import logger
from ..clients.amap import AmapClient
from ..scoring.engine import ScoreEngine


class HighwayScene:
    """
    高速出口推荐场景

    用户输入：当前高速名 + 大概位置（公里牌/出口名）+ 目的地
    输出：推荐 3 个最优下高速出口
    """

    def __init__(self, amap_client: AmapClient):
        self.amap = amap_client
        self.engine = ScoreEngine(scene="highway")

    def get_exits_near_point(self, lng: float, lat: float, radius_m: int = 50000) -> list:
        """
        获取指定坐标附近的高速出口

        高德没有"高速出口"专门分类，用 "150500"（出口）类型搜索
        实际使用中用"高速公路出口"关键字更准
        """
        pois = self.amap.around_search(
            lng=lng,
            lat=lat,
            keywords="高速公路出口",
            radius=radius_m,
            count=30,
        )
        return pois

    def score_exit(self, exit_poi: dict, user_lng: float, user_lat: float) -> dict:
        """
        对单个出口打分
        """
        if not exit_poi.get("location"):
            return {**exit_poi, "distance": 999999, "rating": 3.0, "detour": 0, "score": 0}

        exit_lng, exit_lat = self.amap.parse_location(exit_poi["location"])
        if exit_lng is None:
            return {**exit_poi, "distance": 999999, "rating": 3.0, "detour": 0, "score": 0}

        dist = self.amap.haversine_meters(user_lng, user_lat, exit_lng, exit_lat)

        # 获取出口附近餐饮评分
        dining = self.amap.around_search(exit_lng, exit_lat, keywords="餐饮", radius=3000, count=5)
        avg_rating = 3.5
        if dining:
            # 高德不直接返回评分，用数量和质量估算
            avg_rating = min(5.0, 3.0 + len(dining) * 0.2)

        # 绕行估算：假设出口到主路需要绕行 2-5km
        detour = dist * 0.3

        return {
            **exit_poi,
            "distance": round(dist),
            "rating": avg_rating,
            "detour": round(detour),
            "exit_lng": exit_lng,
            "exit_lat": exit_lat,
        }

    def recommend(
        self,
        highway_name: str,
        user_lng: float,
        user_lat: float,
        destination: str = "",
        top: int = 3,
    ) -> dict:
        """
        核心推荐逻辑

        Args:
            highway_name: 高速名，如 "G4"
            user_lng, user_lat: 用户当前位置坐标
            destination: 用户目的地（用于计算顺路程度）
            top: 返回前几名

        Returns:
            {
                "scene": "highway",
                "exits": [exit1, exit2, exit3],
                "message": "..."
            }
        """
        logger.info(f"高速出口推荐: {highway_name} 附近({user_lng},{user_lat})")

        # 1. 搜索附近出口
        exits = self.get_exits_near_point(user_lng, user_lat, radius_m=50000)
        logger.info(f"找到 {len(exits)} 个出口")

        if not exits:
            return {"scene": "highway", "exits": [], "message": "未找到附近的高速出口"}

        # 2. 对每个出口打分
        scored_exits = []
        for exit_poi in exits:
            scored = self.score_exit(exit_poi, user_lng, user_lat)
            scored_exits.append(scored)

        # 3. 排序取 Top
        ranked = self.engine.rank(scored_exits, top=top)

        return {
            "scene": "highway",
            "highway": highway_name,
            "user_location": {"lng": user_lng, "lat": user_lat},
            "exits": ranked,
            "total_found": len(exits),
        }

    def format_result(self, result: dict) -> str:
        """格式化为友好文字输出"""
        exits = result.get("exits", [])
        if not exits:
            return "未找到合适的下高速出口"

        lines = ["🚗 **推荐下高速出口**\n"]
        for i, e in enumerate(exits, 1):
            dist_km = e["distance"] / 1000
            detour_km = e["detour"] / 1000
            lines.append(
                f"{i}️⃣ **{e['name']}**（距你 {dist_km:.1f}km）\n"
                f"   └ 绕行约 {detour_km:.1f}km\n"
                f"   └ 餐饮评分：⭐ {e['rating']:.1f}\n"
                f"   └ 地址：{e.get('address', '未知')}\n"
                f"   └ 综合得分：{e['score']}分\n"
            )

        lines.append(f"\n💡 推荐选择【{exits[0]['name']}】，综合得分最高")
        return "\n".join(lines)
