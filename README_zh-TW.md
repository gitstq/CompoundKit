# CompoundKit

> 零依賴 · 離線優先 · 結果可重現的個人金融數學引擎

[简体中文](README.md) · [繁體中文](README_zh-TW.md) · [English](README_en.md)

---

## 🎉 介紹

**CompoundKit** 是一個以純 Python 標準庫打造的個人金融數學計算引擎。它把「把帳算清楚」這件事，從試算表與線上計算機搬回本機：不連網、不裝套件、不上傳任何資料，每一次計算都給出逐位可重現的結果。

市面上多數記帳工具處理的是「錢花到哪裡去」，CompoundKit 處理的則是「錢會怎麼長」——貸款的真實利息、定期定額的複利軌跡、NPV / IRR 背後的報酬率、財務自由需要多少本金、雪球法與雪崩法哪種還債策略更省錢。它是一台確定性的金融計算器，不是一本帳。

核心設計堅守三條底線：

- **零依賴**：核心函式庫只匯入標準庫，`pip install` 不是必要條件。
- **確定性**：全程使用 `Decimal` 運算，杜絕二進位浮點誤差；相同輸入在任何平台都得到逐位一致的輸出。
- **離線優先**：無網路請求、無遙測、無隱藏資料蒐集。

---

## ✨ 特性

| 引擎 | 能力 | 亮點 |
| --- | --- | --- |
| 🏦 **貸款攤銷** | 等額本息／等額本金、氣球貸、任意額外還款區間 | 產生逐期計畫表，精確算提前還款省下多少利息 |
| 📈 **複利與定期定額** | 一次投入、定期投入、手續費與通膨調整、投入額逐年成長 | 同時輸出名目與實質購買力兩條軌跡 |
| 🧮 **投資指標** | NPV、IRR、XIRR（不規則現金流）、CAGR、夏普比率、回本週期 | 有根區間二分法，穩健處理傳統現金流 |
| 🔥 **FIRE 測算** | 安全提領率反推目標本金、逐年達成路徑、Coast Number | 名目／實質雙口徑，支援儲蓄成長假設 |
| 💳 **債務策略** | 雪崩（高利率優先）與雪球（低餘額優先）比較 | 輸出還清順序、總利息與每月餘額軌跡 |
| 📤 **多格式報告** | 表格／JSON／CSV／Markdown | 固定四行輸出標頭，方便 CI 與腳本解析 |

另外還有：

- 🧪 **72 項單元測試**：涵蓋正常值、邊界值與異常值，全數通過。
- 📦 **單檔分發**：`build.sh` 一鍵產出跨平台的 `compoundkit.pyz`，拿去就能跑。
- 🌏 **三語言文件**：簡中／繁中／英文，皆為母語撰寫。

---

## 🚀 快速開始

無需安裝任何依賴，複製即可執行。

```bash
git clone https://github.com/gitstq/CompoundKit.git
cd CompoundKit

# 先跑一次測試，確認環境正常
python3 -m unittest discover -s tests

# 指令列體驗：30 年期房貸，每年多還 1.2 萬
python3 -m compoundkit.cli amortize \
  --principal 300000 --rate 0.049 --years 30 --extra 1000 | head -8
```

作為函式庫使用：

```python
from compoundkit import amortize, simulate_dca, irr, project_fi

# 貸款：看額外還款省了多少利息
base = amortize(300000, 0.049, 30)
extra = amortize(300000, 0.049, 30, extra_payment=1000)
print(f"節省利息: {base.total_interest - extra.total_interest}")

# 定期定額：每月 1000，年化 7%，10 年
dca = simulate_dca(monthly_contribution=1000, annual_rate=0.07, years=10)
print(f"期末: {dca.final_balance}，其中收益: {dca.total_growth}")

# 報酬率
print(f"IRR: {irr([-1000, 300, 400, 500]):.4%}")

# FIRE：年支出 6 萬，4% 提領率
fi = project_fi(current_portfolio=100000, annual_savings=30000, annual_expense=60000)
print(f"目標 {fi.target}，預計 {fi.years_to_fi} 年達成")
```

---

## 📖 使用指南

### 🏦 貸款攤銷

```python
from compoundkit import amortize, annuity_payment, remaining_balance

# 等額本息，30 年，每月額外還 1000（第 1~60 期）
loan = amortize(
    principal=300000, annual_rate=0.049, years=30,
    extra_payment=1000, extra_start_period=1, extra_end_period=60,
)
print(loan.periods)            # 實際還清期數
print(loan.total_interest)     # 總利息
for row in loan.schedule[:3]:  # 逐期明細
    print(row.period, row.payment, row.principal, row.interest, row.balance)

# 等額本金
linear = amortize(12000, 0, 1, method="linear")

# 氣球貸：第 60 期一次還 2 萬
balloon = amortize(100000, 0.05, 10, balloon_period=60, balloon_payment=20000)

# 第 60 期末的剩餘本金（閉式解）
print(remaining_balance(300000, 0.049, 30, 60))
```

指令列：

```bash
python3 -m compoundkit.cli amortize --principal 300000 --rate 0.049 --years 30 \
  --extra 1000 --format json > schedule.json
```

### 📈 複利與定期定額

```python
from compoundkit import fv_lump_sum, fv_annuity, simulate_dca, real_value

fv_lump_sum(10000, 0.07, 10)          # 一次投入的終值
fv_annuity(1000, 0.05, 10, due=True)  # 期初投入的年金終值

# 定期定額：年化 7%、通膨 2%、每筆申購費 0.1%、投入額每年成長 3%
r = simulate_dca(
    initial=10000, monthly_contribution=1000,
    annual_rate=0.07, years=10,
    inflation_rate=0.02, fee_rate=0.001, contribution_growth=0.03,
)
print(r.final_balance)       # 名目終值
print(r.final_real_balance)  # 折合今日購買力
r.to_rows()                  # 逐年快照，可直接餵給 render_table
```

### 🧮 投資指標

```python
from compoundkit import npv, irr, xirr, cagr, sharpe_ratio, payback_period

flows = [-1000, 300, 400, 500]
npv(0.1, flows)   # 淨現值
irr(flows)        # 內部報酬率（二分法求根）

# 不規則日期現金流
xirr([("2024-01-01", -1000), ("2025-03-15", 600), ("2026-06-01", 700)])

cagr(100, 150, 5)                       # 年化複合成長率
sharpe_ratio([0.01, 0.03, 0.02, 0.04])  # 夏普比率
payback_period([-1000, 500, 600])       # 回本週期（1.83 期）
```

### 🔥 FIRE 測算

```python
from compoundkit import fi_number, project_fi, coast_number

fi_number(60000, 0.04)   # 4% 法則：150 萬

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

### 💳 債務策略

```python
from compoundkit import Debt, simulate_payoff, compare_strategies

debts = [
    Debt("信用卡", 5000, 0.18, 100),
    Debt("車貸", 15000, 0.06, 200),
]

result = simulate_payoff(debts, monthly_budget=1000, strategy="avalanche")
print(result.months, result.total_interest, result.payoff_order)

# 雪崩 vs 雪球，一次比較
both = compare_strategies(debts, 1000)
print(both["avalanche"].total_interest, both["snowball"].total_interest)
```

### 📤 輸出格式

所有 CLI 子命令都支援 `--format table|json|csv|md`，並在本文前固定輸出四行中繼資訊：

```text
engine: amortize
format: json
rows: 157
total_interest=106953.83 total_paid=406953.83 periods=157 method=annuity
```

這讓「跑一次、存結果、比差異」的自動化流程變得非常直接。

---

## 💡 設計迭代

### 為什麼另起爐灶

既有個人財務工具多圍繞**記帳**展開——帳戶、流水、預算、匯入匯出、行情看板。它們回答「錢去哪了」，卻不回答「這些錢未來會怎樣」。CompoundKit 把定位放在**數學計算引擎**：輸入假設，輸出可稽核的數字軌跡。兩者產品邏輯不同，不是同類工具的複刻。

### 關鍵取捨

| 維度 | 常見做法 | CompoundKit 的選擇 | 效益 |
| --- | --- | --- | --- |
| 數值精度 | `float` | 全链路 `Decimal` | 消除 0.1+0.2 類誤差，跨平台逐位一致 |
| IRR 求根 | 牛頓迭代 | 有根區間二分法 | 對非常規現金流更穩健，不會因導數趨零發散 |
| 通膨處理 | 名目值一條線 | 名目＋實質雙軌 | 購買力一目了然 |
| 分發方式 | pip 安裝 | 單檔 `.pyz` | 拷到任何有 Python 的機器就能跑 |
| 依賴 | 第三方套件 | 零依賴 | 無供應鏈風險，離線可用 |

### 迭代路線

- **v1.0.0**（目前）：五大引擎 ＋ 四格式報告 ＋ CLI ＋ 三語言文件。
- **v1.1.0**（規劃）：稅後報酬率、匯率與多幣別、蒙地卡羅模擬。
- **v1.2.0**（規劃）：HTML 互動報告、情境比較看板。

---

## 📦 打包部署

### 一鍵建置單檔

```bash
./build.sh
```

腳本會依序執行：全量測試 → 清理舊產物 → 產生 `compoundkit.pyz` → 印出 SHA256 校驗和。產物跨平台，只要有 Python 3.9+ 即可：

```bash
./compoundkit.pyz --help
./compoundkit.pyz fire --expense 60000 --savings 30000
```

### 作為函式庫整合

```bash
pip install .
```

`pyproject.toml` 宣告 `dependencies = []`，安裝過程不拉取任何第三方套件。也可直接把 `compoundkit/` 目錄拷進專案——它就是全部執行環境。

### 校驗和發布

每次 Release 都附上 `SHA256SUMS.txt`，內含 `compoundkit.pyz` 與原始碼封存的雜湊：

```bash
sha256sum -c SHA256SUMS.txt
```

---

## 🤝 貢獻

歡迎任何規模的改進——新增引擎、修正邊界條件、完善某一語言的表達。提交前請閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)，並遵守 Angular 提交規範（`feat` / `fix` / `docs` / `refactor` / `test` / `chore`）。

三條底線請在 PR 中維持：**零依賴**、**全链路 Decimal**、**測試全綠**。

---

## 📄 授權

本專案採用 [MIT License](LICENSE)。你可自由使用、修改、散發，包含商業用途，只需保留版權宣告。

> ⚠️ 免責聲明：本專案僅供數學計算與教育目的，不構成投資、稅務或法律建議。實際決策請諮詢持牌專業人士。
