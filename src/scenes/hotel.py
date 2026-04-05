# -*- coding: utf-8 -*-
"""
场景二：途中临时找住宿
"""
from loguru import logger
from ..clients.amap import AmapClient
from ..scoring.engine import ScoreEngine


class HotelScene:
    """
    住宿推荐场景

    用户输入：当前位置、游玩目的地、次日行程、住宿偏好
    输出：推荐 3 个最优住宿点
    """

    def __init__(self, amap_client: AmapClient):
        self.amap = amap_client
        self.engine = ScoreEngine(scene="hotel")

    def search_hotels(
        self, lng: float, lat: float, radius_m: int = 10000, count: int = 20
    ) -> list:
        """
        搜索附近酒店

        高德 POI 类型 "住宿服务"（200000），但实际混了大量民宿
        用关键字 "酒店" 更精准
        """
        pois = self.amap.around_search(
            lng=lng, lat=lat, keywords="酒店", types="200000", radius=radius_m, count=count
        )
        return pois

    def score_hotel(self, hotel_poi: dict, next_day_lng: float = None, next_day_lat: float = None) -> dict:
        """对单个酒店打分"""
        if not hotel_poi.get("location"):
            return {**hotel_poi, "distance": 999999, "rating": 3.0, "price": 3.0, "next_day_distance": 999999, "score": 0}

        h_lng, h_lat = self.amap.parse_location(hotel_poi["location"])
        if h_lng is None:
            return {**hotel_poi, "distance": 999999, "rating": 3.0, "price": 3.0, "next_day_distance": 999999, "score": 0}

        dist = self.amap.haversine_meters(h_lng, h_lat, 0, 0)  # 先占位，后面从外部传入

        # 评分用高德返回的评分或默认
        # 高德普通 POI 不带评分，用设施密度估算
        rating = 3.5

        # 顺路程度（如果提供了次日目的地）
        next_dist = 999999
        if next_day_lng and next_day_lat:
            next_dist = self.amap.haversine_meters(h_lng, h_lat, next_day_lng, next_day_lat)

        return {
            **hotel_poi,
            "lng": h_lng,
            "lat": h_lat,
            "rating": rating,
            "price": 3.5,  # 价格从POI不易获取，默认中等
            "next_day_distance": round(next_dist),
            "score": 0,
        }

    def recommend(
        self,
        user_lng: float,
        user_lat: float,
        budget: int = 300,
        people: int = 2,
        next_day_lng: float = None,
        next_day_lat: float = None,
        top: int = 3,
    ) -> dict:
        """
        核心推荐逻辑

        Args:
            user_lng, user_lat: 用户当前位置
            budget: 预算（元/晚）
            people: 入住人数
            next_day_lng, next_day_lat: 次日游玩目的地坐标
        """
        logger.info(f"住宿推荐: ({user_lng},{user_lat}) 预算{budget}元 {people}人")

        hotels = self.search_hotels(user_lng, user_lat, radius_m=10000, count=30)
        logger.info(f"找到 {len(hotels)} 家酒店")

        if not hotels:
            return {"scene": "hotel", "hotels": [], "message": "附近未找到酒店"}

        scored_hotels = []
        for h in hotels:
            scored = self.score_hotel(h, next_day_lng, next_day_lat)
            scored_hotels.append(scored)

        ranked = self.engine.rank(scored_hotels, top=top)
        return {
            "scene": "hotel",
            "user_location": {"lng": user_lng, "lat": user_lat},
            "hotels": ranked,
            "total_found": len(hotels),
        }

    def format_result(self, result: dict) -> str:
        """格式化输出"""
        hotels = result.get("hotels", [])
        if not hotels:
            return "未找到合适的住宿"

        lines = ["🏨 **推荐住宿**\n"]
        for i, h in enumerate(hotels, 1):
            dist_km = h.get("distance", 0) / 1000
            next_km = h.get("next_day_distance", 999999)
            next_str = f"距次日目的地 {next_km/1000:.1f}km" if next_km < 200000 else "距次日目的地较远"
            lines.append(
                f"{i}️⃣ **{h['name']}**\n"
                f"   └ 地址：{h.get('address', '未知')}\n"
                f"   └ 距你：{dist_km:.1f}km\n"
                f"   └ {next_str}\n"
                f"   └ 综合得分：{h['score']}分\n"
            )

        lines.append(f"\n💡 推荐【{hotels[0]['name']}】（综合得分最高）")
        return "\n".join(lines)
