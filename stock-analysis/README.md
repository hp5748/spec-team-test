# 股票分析平台

个人股票分析平台，支持自选股管理、行情分析、新闻资讯等功能。

## 功能特性

- **自选股管理**: 添加、删除自选股，实时查看行情
- **行情分析**: K线图、技术指标（MA、MACD、RSI）
- **新闻资讯**: 市场热点新闻、股票相关新闻
- **数据管理**: 数据采集、存储、清理

## 技术栈

- Python 3.13+
- AkShare（免费数据源）
- SQLite（本地数据库）
- Streamlit（Web界面）
- Plotly（图表可视化）

## 快速开始

### 1. 安装依赖

```bash
cd stock-analysis
pip install -r requirements.txt
```

### 2. 初始化数据库

```bash
python main.py init
```

### 3. 启动 Web 界面

```bash
python main.py web
```

或直接使用 Streamlit：

```bash
streamlit run src/web/app.py
```

访问 http://localhost:8501 查看界面。

## 项目结构

```
stock-analysis/
├── config/                 # 配置文件
│   └── settings.py        # 全局配置
├── data/                   # 数据存储目录
│   └── stock_analysis.db  # SQLite 数据库
├── src/
│   ├── collectors/        # 数据采集模块
│   │   ├── stock_collector.py
│   │   └── news_collector.py
│   ├── storage/           # 数据存储模块
│   │   ├── database.py
│   │   ├── stock_repository.py
│   │   └── news_repository.py
│   ├── analyzers/         # 分析模块（待开发）
│   └── web/               # Web 界面
│       └── app.py
├── main.py                # 入口文件
└── requirements.txt       # 依赖管理
```

## 使用说明

### 自选股管理

1. 在侧边栏选择「自选股管理」
2. 搜索股票代码或名称
3. 点击添加到自选股

### 行情分析

1. 在侧边栏选择「行情分析」
2. 选择股票、K线周期、时间范围
3. 查看 K 线图和技术指标

### 数据采集

1. 在侧边栏选择「数据管理」
2. 点击相应按钮采集数据：
   - 采集股票列表：获取所有 A 股股票信息
   - 采集自选股行情：获取自选股历史数据
   - 采集新闻资讯：获取市场热点新闻

## 数据源

本项目使用以下免费数据源：

- **AkShare**: 开源财经数据接口，数据丰富、更新及时
- 数据完全免费，无需注册 API Key

## 注意事项

1. 数据采集频率建议不要太频繁，避免被限流
2. 首次使用建议先采集股票列表
3. 非交易时间部分数据可能为空

## 后续计划

- [ ] AI 新闻分析（接入大模型）
- [ ] 策略回测系统
- [ ] 微信/邮件预警推送
- [ ] 移动端支持

## License

MIT
