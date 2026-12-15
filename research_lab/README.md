# Quant Lab · 独立回测

打开 Docker Desktop，双击 `run.bat`，成功后自动打开最新报告。需要 Python 3.11、已安装的 `freqtradeorg/freqtrade:stable` 和交易所公共接口网络。无须填密钥。

PowerShell：

```powershell
cd D:\freqtrade-gate\research_lab
python lab.py
python lab.py --exchange binance --start 20261001 --end 20261212 --walk
```

默认 Gate 20261001 至 20261212，日期为 UTC 零点边界。仅复制本地 BTC、ETH 永续的 15m、1h、4h、1d、标记价格与资金费率数据，不下载行情。Gate ETH 日线在默认起点前不足 80 天，注意报告预热警告。命令只运行 backtesting，容器只挂载单次实验目录，不接入实盘账户或人工方向。每次运行占用独立磁盘空间。

原策略采用机械方向；NoTilt 取消配权；FreshTilt 每次重新计算配权；TrendER 仅过滤 4h 20 根效率低于 0.25 的趋势入场。新增对照需在 variants.py 定义并注册到 lab.py 的 MODELS。

滚动模式训练 28 天，按净收益率减最大回撤率选第一名，测试未来 14 天，再前移 14 天。尾部不足整窗跳过。各窗重新初始化 100 USDT，不拼接资金曲线；曾被研究过的历史区间不能视为最终盲测。当前不含未来函数审计。压力测试基于原交易绝对盈亏，额外成本按双边名义仓位近似，不模拟重新下单或复利。

`runs/时间戳/` 保留 config、策略与行情副本、SHA256 清单、镜像 ID、各窗命令、日志、ZIP、summary.csv 和 report.html。latest.html 仅在报告成功生成时更新。可用 `python report.py runs/时间戳` 重新生成完整实验报告。排错先看对应窗口 run.log。
