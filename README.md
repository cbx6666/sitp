# AutoDrive-Braking

元宇宙自动驾驶制动安全距离模拟与测试系统。

本项目实现了一个可配置、可视化的自动驾驶制动模块。用户可以调节车速、路况、坡度、轮胎、天气、温度、能见度、障碍物距离等参数，系统会计算安全刹车距离，并在浏览器 2D Canvas 中展示车辆制动过程。

## 功能特性

- Python 制动计算引擎，支持多种参数组合
- 三种制动算法对比
  - `classic`：经典物理模型
  - `weighted`：多因子加权模型
  - `segmented`：分段线性数值积分模型
- FastAPI 后端接口
- 原生 HTML + CSS + JavaScript + Canvas 前端可视化
- 6 个内置典型场景
- 批量测试与算法对比表格
- `pytest` 单元测试

## 项目结构

```text
.
├── engine/
│   ├── __init__.py
│   ├── vehicle_params.py
│   ├── road_conditions.py
│   ├── braking_core.py
│   ├── utils.py
│   └── algorithms/
│       ├── __init__.py
│       ├── base.py
│       ├── classic.py
│       ├── weighted.py
│       └── segmented.py
├── api/
│   ├── __init__.py
│   ├── server.py
│   └── routes.py
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── api.js
│       ├── canvas.js
│       ├── ui.js
│       └── main.js
├── config/
│   ├── road_surfaces.json
│   ├── tire_types.json
│   └── scenarios.json
├── tests/
│   ├── test_braking.py
│   └── test_algorithms.py
├── requirements.txt
├── run.py
├── REQUIREMENTS.md
├── IMPLEMENTATION_PLAN.md
└── README.md
```

## 环境要求

- Python 3.10+

## 安装依赖

```bash
pip install -r requirements.txt
```

## 运行方式

### 方式一：一键启动

```bash
python run.py
```

启动后会：

- 启动 FastAPI 后端，默认地址：`http://127.0.0.1:8000`
- 启动前端静态文件服务，默认地址：`http://127.0.0.1:8081/index.html`
- 自动打开浏览器

### 方式二：单独启动后端

```bash
uvicorn api.server:app --reload --port 8000
```

如果你想单独访问前端，可额外启动一个静态文件服务：

```bash
python -m http.server 8081 --directory frontend
```

然后访问：

```text
http://127.0.0.1:8081/index.html
```

## 测试

运行全部测试：

```bash
python -m pytest -q
```

当前测试覆盖包括：

- 干燥路面 50 km/h 制动距离范围检查
- 冰面制动距离显著大于干燥路面
- 下坡制动距离大于平路
- 高速障碍物过近时碰撞判定
- 三种算法返回合法结果

## 内置场景

系统内置以下 6 个预设场景：

- 城市干燥
- 雨天湿滑
- 冰雪路面
- 高速紧急
- 下坡制动
- 重载货车

场景配置位于 [config/scenarios.json](/d:/sitp/config/scenarios.json)。

## API 接口

后端默认前缀为 `/api`。

### 健康检查

```http
GET /api/health
```

### 参数定义

```http
GET /api/params/schema
```

### 单算法计算

```http
POST /api/calculate
Content-Type: application/json
```

请求示例：

```json
{
  "algorithm": "classic",
  "params": {
    "velocity": 60,
    "road_condition": "wet_asphalt",
    "slope": 0,
    "tire_type": "all_season",
    "tire_wear": 20,
    "reaction_time": 0.3,
    "mass": 1500,
    "load": 100,
    "has_abs": true,
    "weather": "heavy_rain",
    "temperature": 15,
    "visibility": 200,
    "obstacle_distance": 40,
    "safety_margin": 2
  }
}
```

### 多算法对比

```http
POST /api/compare
Content-Type: application/json
```

### 场景列表

```http
GET /api/scenarios
```

### 路况配置

```http
GET /api/road-conditions
```

### 轮胎配置

```http
GET /api/tire-types
```

### 批量测试

```http
POST /api/batch-test
Content-Type: application/json
```

请求示例：

```json
{
  "algorithms": ["classic", "weighted", "segmented"],
  "scenarios": ["city_dry", "rain_wet", "ice_snow"]
}
```

## 计算模型说明

### 输入参数

核心参数包括：

- `velocity`
- `road_condition`
- `slope`
- `tire_type`
- `tire_wear`
- `reaction_time`
- `mass`
- `load`
- `has_abs`
- `weather`
- `temperature`
- `visibility`
- `obstacle_distance`
- `safety_margin`

### 输出结果

- `safe_braking_distance`
- `reaction_distance`
- `braking_distance`
- `deceleration`
- `stop_time`
- `collision`
- `risk_level`

### 风险等级

- `safe`
- `warning`
- `danger`
- `collision`

## 配置说明

- 路面摩擦系数配置：`config/road_surfaces.json`
- 轮胎路况修正配置：`config/tire_types.json`
- 场景预设配置：`config/scenarios.json`

## 前端说明

前端基于原生 Canvas 实现，主要包含：

- 左侧 2D 场景视图
- 右侧参数控制面板
- 底部实时数据栏
- 批量对比表格

动画状态机：

```text
IDLE -> RUNNING -> BRAKING -> STOPPED / COLLISION
```

## 相关文档

- 需求文档：[REQUIREMENTS.md](/d:/sitp/REQUIREMENTS.md)
- 实现计划：[IMPLEMENTATION_PLAN.md](/d:/sitp/IMPLEMENTATION_PLAN.md)

## 说明

本项目优先保证：

- 能运行
- 能展示
- 能测试

实现上保持适度简洁，便于继续扩展算法、场景和前端交互。
