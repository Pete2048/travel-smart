# TravelSmart - 智能出行决策助手

自驾途中的「第二大脑」。遇到堵车不知该不该下高速？临时找住宿不知道哪最合适？景点太堵不知道在哪打车？告诉 TravelSmart，它给你一个带理由的最优推荐。

## 核心场景

1. **高速堵车 → 最佳下高速出口推荐**：离当前最近、餐饮/景点评分最高的出口
2. **途中临时找住宿**：支持次日行程、价格、停车场等多因素决策
3. **景点拥堵 → 最佳打车点推荐**：距目的地最近、最易停车的打车点

## 技术栈

- **LLM**：MiniMax / GLM（决策+自然语言生成）
- **地图数据**：高德地图 Web API
- **POI 数据**：高德地图 Web API（餐饮/酒店/景点）
- **框架**：Python + OpenClaw Agent

## 快速开始

### 前置依赖

1. **高德地图 Key**：https://lbs.amap.com/（个人免费申请）
2. **Python 3.10+**
3. **MiniMax API Key**（用于 LLM 推理）

### 安装

```bash
git clone https://github.com/yourname/travel-smart.git
cd travel-smart
pip install -r requirements.txt
```

### 配置

创建 `config/api_keys.yaml`：

```yaml
amap:
  key: "your_amap_web_api_key"
  js_key: "your_amap_js_api_key"

llm:
  provider: "minimax"
  api_key: "your_minimax_api_key"
  base_url: "https://api.minimaxi.com"
  model: "MiniMax-Text-01"
```

### 运行

```bash
# 场景一：高速出口推荐
python src/main.py --scene highway --highway G4 --km 100 --destination 北京

# 场景二：住宿推荐
python src/main.py --scene hotel --location "北京朝阳区" --budget 300 --people 2

# 场景三：打车点推荐
python src/main.py --scene taxi --location "故宫博物院" --destination "天安门广场"
```

### 交互模式（飞书对话）

集成到 OpenClaw 大管家，通过飞书直接对话使用。

## 项目结构

```
travel-smart/
├── docs/
│   └── PRD.md              # 产品需求文档
├── src/
│   ├── __init__.py
│   ├── main.py             # 主入口
│   ├── config/
│   │   └── settings.py     # 配置管理
│   ├── agents/
│   │   ├── router.py       # LLM 路由 Agent
│   │   └── formatter.py    # 结果格式化
│   ├── clients/
│   │   ├── amap.py         # 高德地图 API 封装
│   │   └── poi.py          # POI 数据客户端
│   ├── scoring/
│   │   └── engine.py        # 评分引擎
│   └── scenes/
│       ├── highway.py      # 高速出口场景
│       ├── hotel.py        # 住宿推荐场景
│       └── taxi.py         # 打车点场景
├── tests/
├── config/
│   └── api_keys.yaml.example  # 配置示例
└── requirements.txt
```

## 开源协议

MIT License

## 讨论

产品设计讨论、功能需求、bug 反馈，欢迎提 Issue。
