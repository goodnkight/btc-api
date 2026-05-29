# BTC Donchian 趋势策略

BTCUSDT 永续合约（U本位），20倍杠杆，Donchian 通道突破多空双向策略。

---

## 策略逻辑

| 要素 | 说明 |
|------|------|
| 交易对 | BTCUSDT 永续合约 |
| 周期 | 1 小时 K 线 |
| 入场 | 收盘价突破 20 期最高价 → 做多；跌破 20 期最低价 → 做空 |
| 出场 | 收盘价触碰 10 期反向通道；或出现反向突破信号（立即反手） |
| 止损 | 入场价 ± 2×ATR（挂 STOP_MARKET 委托） |
| 仓位 | 每笔最大亏损 = 账户净值 5%；保证金上限 = 账户余额 80% |
| 杠杆 | 20x |

---

## 文件结构

```
btc/
├── config.py       ← API Key、所有可调参数
├── exchange.py     ← 币安期货 API 封装
├── strategy.py     ← Donchian 信号计算
├── risk.py         ← 仓位 / 止损计算
├── main.py         ← 主循环（每小时 :01 触发）
├── backtest.py     ← 历史回测
└── requirements.txt
```

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

编辑 `config.py`：

```python
API_KEY    = "你的 API Key"
API_SECRET = "你的 API Secret"
TESTNET    = True   # 先用测试网！
```

> 币安合约测试网：https://testnet.binancefuture.com
> 申请测试网 Key：注册后在该网站的 API Management 页面生成。

### 3. 先跑回测，确认策略表现

```bash
python backtest.py
```

输出示例：

```
=======================================================
  回测结果 | BTCUSDT 1h | 1 Jan 2023 ~ now
=======================================================
  初始资金        : 1000.00 USDT
  最终资金        : 3842.17 USDT
  总收益率        : +284.22%
  总交易次数      : 87
  胜率            : 41.4%
  盈亏比          : 3.21
  夏普比率 (年化) : 1.88
  最大回撤        : 23.6%
=======================================================
```

### 4. 测试网试运行

确认 `TESTNET = True`，然后：

```bash
python main.py
```

日志同时输出到终端和 `btc_strategy.log`。

### 5. 切换真实账户

确认测试网运行无误后，修改 `config.py`：

```python
TESTNET = False
```

---

## 可调参数（config.py）

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `DONCHIAN_PERIOD` | 20 | 入场通道周期（越大越少交易，趋势更强） |
| `EXIT_PERIOD` | 10 | 出场通道周期 |
| `ATR_PERIOD` | 14 | ATR 计算周期 |
| `ATR_MULTIPLIER` | 2.0 | 止损距离倍数（越大止损越宽松） |
| `LEVERAGE` | 20 | 杠杆（谨慎调高） |
| `RISK_PER_TRADE` | 0.05 | 每笔最大亏损比例（5%） |
| `KLINE_INTERVAL` | 1h | 可改 `4h` 降低交易频率 |

---

## 风险提示

- **20倍杠杆极度危险**，单笔亏损5%意味着保证金损失约25%
- 策略回测表现不代表未来收益，加密货币市场波动剧烈
- 建议先用小额资金（≤500U）验证运行，稳定后再加仓
- 保持服务器网络稳定，断网期间止损委托仍在交易所挂单生效
- **请勿投入不能承受损失的资金**
