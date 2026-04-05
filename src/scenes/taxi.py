# -*- coding: utf-8 -*-
"""
场景三：景点拥堵 → 推荐最佳打车点
"""
from loguru import logger
from ..clients.amap import AmapClient
from ..scoring.engine import ScoreEngine


class TaxiScene:
    """
    打车点推荐场景

    用户输入：当前位置（堵车点）、目的地（景点名）
    输出：推荐 3 个最优打车点
    """

    def __init__(self, amap_client: AmapClient):
        self.amap = amap_client
        self.engine = ScoreEngine(scene="taxi")

    def find_pickup_points(self, lng: float, lat: float, radius_m: int = 3000) -> list:
        """
        查找适合作为打车点的位置

        优先找：停车场、商场、路边适合停车的地方
        """
        pois = self.amap.around_search(
            lng=lng,
            lat=lat,
            keywords="停车场|商场|酒店|医院",
            radius=radius_m,
            count=30,
        )
        # 过滤出适合打车点（可以停车的）
        parking_keywords = ["停车场", "停车", "parking"]
        pickup_points = []
        for p in pois:
            if any(k in p.get("name", "") or k in p.get("type", "") for k in parking_keywords):
                pickup_points.append(p)
        # 补充其他POI作为备选
        pickup_points.extend([p for p in pois if p not in pickup_points][:10])
        return pickup_points

    def score_pickup_point(
        self, poi: dict, user_lng: float, user_lat: float, dest_lng: float, dest_lat: float
    ) -> dict:
        """对打车点打分"""
        if not poi.get("location"):
            return {**poi, "distance": 999999, "dest_dist": 0, "score": 0}

        p_lng, p_lat = self.amap.parse_location(poi["location"])
        if p_lng is None:
            return {**poi, "distance": 999999, "dest_dist": 0, "score": 0}

        # 用户到打车点的距离
        dist_from_user = self.amap.haversine_meters(user_lng, user_lat, p_lng, p_lat)
        # 打车点到目的地的距离
        dist_to_dest = self.amap.haversine_meters(p_lng, p_lat, dest_lng, dest_lat)

        return {
            **poi,
            "lng": p_lng,
            "lat": p_lat,
            "distance": round(dist_from_user),
            "dest_distance": round(dist_to_dest),
            "score": 0,
        }

    def recommend(
        self,
        user_lng: float,
        user_lat: float,
        destination_lng: float,
        destination_lat: float,
        top: int = 3,
    ) -> dict:
        """
        核心推荐逻辑
        """
        logger.info(f"打车点推荐: ({user_lng},{user_lat}) → ({destination_lng},{destination_lat})")

        points = self.find_pickup_points(user_lng, user_lat, radius_m=3000)
        logger.info(f"找到 {len(points)} 个候选打车点")

        if not points:
            return {"scene": "taxi", "points": [], "message": "附近未找到合适的打车点"}

        scored = []
        for p in points:
            scored.append(self.score_pickup_point(p, user_lng, user_lat, destination_lng, destination_lat))

        ranked = self.engine.rank(scored, top=top)
        return {
            "scene": "taxi",
            "user_location": {"lng": user_lng, "lat": user_lat},
            "destination": {"lng": destination_lng, "lat": destination_lat},
            "points": ranked,
            "total_found": len(points),
        }

    def format_result(self, result: dict) -> str:
        """格式化输出"""
        points = result.get("points", [])
        if not points:
            return "未找到合适的打车点"

        lines = ["🚕 **推荐打车点**\n"]
        for i, p in enumerate(points, 1):
            dist_km = p["distance"] / 1000
            dest_km = p["dest_distance"] / 1000
            lines.append(
                f"{i}️⃣ **{p['name']}**\n"
                f"   └ 距你：步行 {dist_km:.1f}km\n"
                f"   └ 距目的地：打车 {dest_km:.1f}km\n"
                f"   └ 地址：{p.get('address', '未知')}\n"
                f"   └ 综合得分：{p['score']}分\n"
            )

        lines.append(f"\n💡 推荐【{points[0]['name']}】，步行距离最短")
        return "\n".join(lines)
