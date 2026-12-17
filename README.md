# Quant Bias Engine（人机协同多周期量化交易与研究系统）

基于 **Freqtrade + Gate.io 永续合约** 构建的金融量化研究与实盘执行系统，采用 **Human-in-the-Loop（人工大方向 + 机器多周期执行）** 与 **双体制自适应（趋势长线 + 全天候箱体横盘）** 架构。

## 核心架构

```text
[人工宏观/大周期方向判断] -> (:18081 大方向与层数控制台) -> user_data/bias.json
                                                               │
                                                               ▼
[Freqtrade 策略引擎 (:18080 FreqUI)] ── 监控 BTC / ETH / 黄金(XAU) ── 全局组合总仓位 <= 10 层
  ├── 引擎 1（主趋势长线）：15m 精准入场 + 4H 横盘筹码箱体 / EMA20&52 / MACD / 斐波那契多重共振 + 4H 结构移动止损
  └── 引擎 2（全天候箱体）：1H ADX < 22 + 15m CHOP > 55 + 触边共识箱体 -> 0.3 层宽止损快止盈高抛低吸
```

## 仓位「层数（Layer）」定义

* **1 层** = `1 × 账户总本金` 的名义仓位（等效杠杆 `1x`）
* **0.5 层** = `0.5 × 账户总本金`（用于防踏空破位先遣单、4H 强共振加仓）
* **0.3 层** = `0.3 × 账户总本金`（用于全天候确认横盘箱体高抛低吸）
* **组合级风控**：`BTC + ETH + XAU` 三标的合计名义仓位严格不超过 `_global.max_total_layers`（默认 `10.0` 层）。

## 快速启动

```bash
# 1. 复制脱敏模板并填入真实子账户 APIv4 密钥
cp .env.example .env

# 2. 启动实盘/模拟盘与大方向控制面板
docker compose up -d

# 3. 离线回测（示例：近 60 天三标的组合）
docker compose run --rm freqtrade backtesting \
  --config /freqtrade/user_data/config.json \
  --strategy HumanBiasExecutionStrategy \
  --timeframe 15m --timerange 20261015-20261214
```

## 研究与迭代记录

所有策略版本的改动动机、回测数据对比与归因分析均记录在 [`RESEARCH_LOG.md`](./RESEARCH_LOG.md) 中。

## 安全规范

* `.env`、交易数据库 `*.sqlite`、运行日志 `user_data/logs/`、历史数据缓存 `user_data/data/` 均已加入 `.gitignore`，严禁提交至 Git 仓库。
* 实盘建议始终使用交易所隔离**子账户**，API Key 仅授予「永续合约读写」权限，严禁开启提现或划转。

---

## 📱 客户端共建与设计规范（Android APK & Desktop Web）

本项目前后端完全解耦（统一网关 `:18080` / `:18081`，含完整实时行情、持仓、净值曲线、策略控盘、波浪与 DeepSeek 研报接口），欢迎社区开发者、UI 设计师及 **AI Coding Agents** 共建：

* **Android APK 客户端（已合并 PR #3，见 `mobile_app/`）**：设计规范 [`docs/MOBILE_APP_SPEC.md`](docs/MOBILE_APP_SPEC.md)，GitHub Actions 自动构建 `.apk`。
* **桌面端 React 交易驾驶舱（招募 PR，目录 `web_client/`）**：完整 Apple HIG × Linear 暗黑规范、5 大视图蓝图与全量 API 契约详见 [`docs/WEB_COCKPIT_SPEC.md`](docs/WEB_COCKPIT_SPEC.md)。
* **合规红线**：严格禁止任何 GPL / AGPL / SSPL 依赖（仅允许 MIT / Apache-2.0 / BSD / ISC / MPL-2.0）。
