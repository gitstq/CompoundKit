# CompoundKit

> 零依赖 · 离线优先 · 结果可复现的个人金融数学引擎

[简体中文](README.md) · [繁體中文](README_zh-TW.md) · [English](README_en.md)

---

## 🎉 介绍

**CompoundKit** 是一个用纯 Python 标准库实现的个人金融数学计算引擎。它把「算清楚钱」这件事从电子表格和在线计算器里搬回本地：不联网、不装包、不上传任何数据，每一次计算都给出逐位可复现的结果。

市面上大多数记账工具解决的是「钱花在哪」，而 CompoundKit 解决的是「钱会怎么长」——贷款的真实利息、定投的复利轨迹、NPV / IRR 背后的收益率、FIRE 需要多少本金、雪球与雪崩哪种还债策略更省钱。它是一台确定性的金融计算器，不是一个账本。

核心设计有三条底线：

- **零依赖**：核心库只导入标准库，`pip install` 不是前置条件。
- **确定性**：全程使用 `Decimal` 运算，杜绝二进制浮点误差；同一输入在任意平台得到逐位一致的输出。
- **离线优先**：无网络请求、无遥测、无隐藏数据采集。

---

## ✨ 特性

| 引擎 | 能力 | 亮点 |
| --- | --- | --- |
| 🏦 **贷款摊销** | 等额本息 / 等额本金、气球贷、任意额外还款窗口 | 生成逐期计划表，精确算出提前还款省下的利息 |
| 📈 **复利与定投** | 一次性投入、定期定额、费率与通胀调整、定投额逐年增长 | 同时输出名义与真实购买力两条轨迹 |
| 🧮 **投资指标** | NPV、IRR、XIRR（不规则现金流）、CAGR、夏普比率、回本期 | 有根区间二分法，稳健处理传统现金流 |
| 🔥 **FIRE 测算** | 安全提取率反推目标本金、逐年达成路径、Coast Number | 名义 / 真实双口径，支持储蓄增长假设 |
| 💳 **债务策略** | 雪崩（高利率优先）与雪球（低余额优先）对比 | 输出还清顺序、总利息与逐月余额轨迹 |
| 📤 **多格式报告** | 表格 / JSON / CSV / Markdown | 固定四行输出头，方便 CI 与脚本解析 |

此外还有：

- 🧪 **72 项单元测试**：覆盖正常值、边界值与异常值，全量通过。
- 📦 **单文件分发**：`build.sh` 一键产出跨平台 `compoundkit.pyz`，双击即跑。
- 🌏 **三语言文档**：简中 / 繁中 / English，均为母语撰写。

---

## 🚀 快速开始

无需安装任何依赖，克隆即可运行。

```bash
git clone https://github.com/gitstq/CompoundKit.git
cd CompoundKit

# 跑一遍测试，确认环境正常
python3 -m unittest discover -s tests

# 命令行体验：30 年期房贷，每年多还 1.2 万
python3 -m compoundkit.cli amortize \
  --principal 300000 --rate 0.049 --years 30 --extra 1000 | head -8
```

作为库使用：

```python
from compoundkit import amortize, simulate_dca, irr, project_fi

# 贷款：看额外还款省了多少利息
base = amortize(300000, 0.049, 30)
extra = amortize(300000, 0.049, 30, extra_payment=1000)
print(f"节省利息: {base.total_interest - extra.total_interest}")

# 定投：每月 1000，年化 7%，10 年
dca = simulate_dca(monthly_contribution=1000, annual_rate=0.07, years=10)
print(f"期末: {dca.final_balance}，其中收益: {dca.total_growth}")

# 收益率
print(f"IRR: {irr([-1000, 300, 400, 500]):.4%}")

# FIRE：年支出 6 万，4% 提取率
fi = project_fi(current_portfolio=100000, annual_savings=30000, annual_expense=60000)
print(f"目标 {fi.target}，预计 {fi.years_to_fi} 年达成")
```

---

## 📖 使用指南

### 🏦 贷款摊销

```python
from compoundkit import amortize, annuity_payment, remaining_balance

# 等额本息，30 年，每月额外还 1000（第 1~60 期）
loan = amortize(
    principal=300000, annual_rate=0.049, years=30,
    extra_payment=1000, extra_start_period=1, extra_end_period=60,
)
print(loan.periods)            # 实际还清期数
print(loan.total_interest)     # 总利息
for row in loan.schedule[:3]:  # 逐期明细
    print(row.period, row.payment, row.principal, row.interest, row.balance)

# 等额本金
linear = amortize(12000, 0, 1, method="linear")

# 气球贷：第 60 期一次性还 2 万
balloon = amortize(100000, 0.05, 10, balloon_period=60, balloon_payment=20000)

# 第 60 期末的剩余本金（闭式解）
print(remaining_balance(300000, 0.049, 30, 60))
```

命令行：

```bash
python3 -m compoundkit.cli amortize --principal 300000 --rate 0.049 --years 30 \
  --extra 1000 --format json > schedule.json
```

### 📈 复利与定投

```python
from compoundkit import fv_lump_sum, fv_annuity, simulate_dca, real_value

fv_lump_sum(10000, 0.07, 10)          # 一次性投入的终值
fv_annuity(1000, 0.05, 10, due=True)  # 期初投入的年金终值

# 定投：年化 7%、通胀 2%、每笔申购费 0.1%、投入额每年涨 3%
r = simulate_dca(
    initial=10000, monthly_contribution=1000,
    annual_rate=0.07, years=10,
    inflation_rate=0.02, fee_rate=0.001, contribution_growth=0.03,
)
print(r.final_balance)       # 名义终值
print(r.final_real_balance)  # 折合今日购买力
r.to_rows()                  # 逐年快照，可直接喂给 render_table
```

### 🧮 投资指标

```python
from compoundkit import npv, irr, xirr, cagr, sharpe_ratio, payback_period

flows = [-1000, 300, 400, 500]
npv(0.1, flows)   # 净现值
irr(flows)        # 内部收益率（二分法求根）

# 不规则日期现金流
xirr([("2024-01-01", -1000), ("2025-03-15", 600), ("2026-06-01", 700)])

cagr(100, 150, 5)                       # 年化复合增长率
sharpe_ratio([0.01, 0.03, 0.02, 0.04])  # 夏普比率
payback_period([-1000, 500, 600])       # 回本期（1.83 期）
```

### 🔥 FIRE 测算

```python
from compoundkit import fi_number, project_fi, coast_number

fi_number(60000, 0.04)   # 4% 法则：150 万

fi = project_fi(
    current_portfolio=100000, annual_savings=30000,
    annual_expense=60000, annual_return=0.05,
    inflation_rate=0.02, safe_withdrawal_rate=0.04,
)
print(fi.years_to_fi, fi.reached)
for row in fi.trajectory:
    print(row["year"], row["balance"], row["real_balance"])

coast_number(0, annual_return=0.05, inflation_rate=0.02,
             years_to_retirement=20, annual_expense=60000)
```

### 💳 债务策略

```python
from compoundkit import Debt, simulate_payoff, compare_strategies

debts = [
    Debt("信用卡", 5000, 0.18, 100),
    Debt("车贷", 15000, 0.06, 200),
]

result = simulate_payoff(debts, monthly_budget=1000, strategy="avalanche")
print(result.months, result.total_interest, result.payoff_order)

# 雪崩 vs 雪球，一次性对比
both = compare_strategies(debts, 1000)
print(both["avalanche"].total_interest, both["snowball"].total_interest)
```

### 📤 输出格式

所有 CLI 子命令都支持 `--format table|json|csv|md`，并在正文前固定输出四行元信息：

```text
engine: amortize
format: json
rows: 157
total_interest=106953.83 total_paid=406953.83 periods=157 method=annuity
```

这让「跑一次、存结果、比差异」的自动化流程变得非常直接。

---

## 💡 设计迭代

### 为什么另起炉灶

已有的个人财务工具大多围绕**记账**展开——账户、流水、预算、导入导出、行情看板。它们回答「钱去哪了」，却不回答「这些钱未来会怎样」。CompoundKit 把定位放在**数学计算引擎**：输入假设，输出可审计的数字轨迹。两者产品逻辑不同，不是同一类工具的复刻。

### 关键取舍

| 维度 | 常见做法 | CompoundKit 的选择 | 收益 |
| --- | --- | --- | --- |
| 数值精度 | `float` | 全链路 `Decimal` | 消除 0.1+0.2 类误差，跨平台逐位一致 |
| IRR 求根 | 牛顿迭代 | 有根区间二分法 | 对非常规现金流更稳健，不会因导数趋零发散 |
| 通胀处理 | 名义值一条线 | 名义 + 真实双轨 | 购买力一目了然 |
| 分发方式 | pip 安装 | 单文件 `.pyz` | 拷到任何有 Python 的机器即可运行 |
| 依赖 | 第三方库 | 零依赖 | 无供应链风险，离线可用 |

### 迭代路线

- **v1.0.0**（当前）：五大引擎 + 四格式报告 + CLI + 三语言文档。
- **v1.1.0**（规划）：税后收益率、汇率与多币种、蒙特卡洛模拟。
- **v1.2.0**（规划）：HTML 交互报告、情景对比看板。

---

## 📦 打包部署

### 一键构建单文件

```bash
./build.sh
```

脚本会依次执行：全量测试 → 清理旧产物 → 生成 `compoundkit.pyz` → 打印 SHA256 校验和。产物跨平台，只要有 Python 3.9+ 即可：

```bash
./compoundkit.pyz --help
./compoundkit.pyz fire --expense 60000 --savings 30000
```

### 作为库集成

```bash
pip install .
```

`pyproject.toml` 声明 `dependencies = []`，安装过程不拉取任何第三方包。也可直接把 `compoundkit/` 目录拷进项目——它就是全部运行时。

### 校验和发布

每次 Release 附带 `SHA256SUMS.txt`，包含 `compoundkit.pyz` 与源码归档的哈希：

```bash
sha256sum -c SHA256SUMS.txt
```

---

## 🤝 贡献

欢迎任何规模的改进——新增引擎、修复边界条件、完善某一种语言的表达。提交前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，并遵守 Angular 提交规范（`feat` / `fix` / `docs` / `refactor` / `test` / `chore`）。

三条底线请在 PR 中保持：**零依赖**、**全链路 Decimal**、**测试全绿**。

---

## 📄 协议

本项目采用 [MIT License](LICENSE)。你可以自由使用、修改、分发，包括商业用途，只需保留版权声明。

> ⚠️ 免责声明：本项目仅用于数学计算与教育目的，不构成投资、税务或法律建议。实际决策请咨询持牌专业人士。
