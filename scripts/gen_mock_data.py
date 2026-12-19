# -*- coding: utf-8 -*-
"""
零售模拟数据集生成器（2026-09-01 ~ 2026-11-30，91 天）

输出（data/raw/ 下，已被 .gitignore 忽略，可随时重跑覆盖）：
  sales_2026Q4.csv      销售明细（会故意注入脏数据）
  inventory_2026Q4.csv  周库存快照（干净）

用法：
  直接跑   python scripts/gen_mock_data.py
  改参数   改下面 SEED / START / DAYS / 门店权重 / SKU 表

设计说明见文件末尾注释。
"""

import numpy as np
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

# ============ 可调参数 ============
SEED = 20261219           # 随机种子，改了就换一套数据
START = date(2026, 9, 1)  # 起始日期
DAYS = 91                 # 天数
OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# 门店及规模权重（1.0 = 最大店）
STORES = {
    "鼓楼店": 1.00,
    "台江店": 0.80,
    "仓山店": 0.70,
    "晋安店": 0.55,
    "闽侯店": 0.40,
}

# 各店品类偏好（真实门店的客群不一样，卖的东西就不一样）
STORE_CAT_PREF = {
    "鼓楼店": {"乳品": 1.00, "烘焙": 0.95, "饮料": 1.45, "零食": 0.95},  # 写字楼：咖啡饮料强
    "台江店": {"乳品": 0.90, "烘焙": 1.35, "饮料": 1.10, "零食": 1.00},  # 商圈：下午茶烘焙强
    "仓山店": {"乳品": 1.10, "烘焙": 0.90, "饮料": 0.90, "零食": 1.15},  # 社区：日常刚需
    "晋安店": {"乳品": 1.25, "烘焙": 0.80, "饮料": 0.90, "零食": 1.00},  # 居民区：乳品为主
    "闽侯店": {"乳品": 1.30, "烘焙": 0.60, "饮料": 0.80, "零食": 1.20},  # 郊区：低价刚需品
}

# 各店定价执行差异（郊区打折多、价格敏感）
STORE_PRICE_FACTOR = {
    "鼓楼店": 1.00,
    "台江店": 1.00,
    "仓山店": 1.00,
    "晋安店": 0.98,
    "闽侯店": 0.95,
}

# 各店不经营的 SKU（高价低频品只在主力店上架）
STORE_SKU_EXCLUDE = {
    "闽侯店": {"SKU104", "SKU106", "SKU403"},
    "晋安店": {"SKU403"},
}

# SKU: 编码, 名称, 品类, 单价, 成本价, 单店单日基础销量
SKUS = [
    ("SKU101", "低温鲜奶950ml", "乳品", 15.8, 11.10, 7),
    ("SKU102", "常温纯牛奶250ml", "乳品", 3.50, 2.40, 9),
    ("SKU103", "原味酸奶200g", "乳品", 6.50, 4.50, 7),
    ("SKU104", "芝士片200g", "乳品", 18.00, 13.20, 2),
    ("SKU105", "乳酸菌饮料340ml", "乳品", 8.50, 6.00, 4),
    ("SKU106", "淡奶油250ml", "乳品", 12.00, 8.80, 2),
    ("SKU201", "吐司面包", "烘焙", 9.90, 5.90, 8),
    ("SKU202", "黄油可颂", "烘焙", 7.50, 4.30, 6),
    ("SKU203", "奶油蛋糕", "烘焙", 15.00, 9.00, 3),
    ("SKU204", "原味面包", "烘焙", 4.50, 2.70, 7),
    ("SKU205", "蛋挞", "烘焙", 5.00, 2.90, 5),
    ("SKU206", "曲奇饼干", "烘焙", 12.00, 7.00, 2),
    ("SKU301", "矿泉水550ml", "饮料", 2.50, 1.40, 12),
    ("SKU302", "可乐330ml", "饮料", 3.50, 2.00, 10),
    ("SKU303", "橙汁500ml", "饮料", 7.50, 4.20, 5),
    ("SKU304", "冰美式", "饮料", 9.00, 5.00, 4),
    ("SKU305", "茉莉茶饮", "饮料", 5.50, 3.00, 6),
    ("SKU306", "气泡水480ml", "饮料", 6.00, 3.40, 4),
    ("SKU401", "原味薯片", "零食", 8.50, 5.50, 5),
    ("SKU402", "黑巧克力", "零食", 15.00, 10.00, 3),
    ("SKU403", "混合坚果", "零食", 20.00, 13.50, 2),
    ("SKU404", "果冻杯", "零食", 6.00, 3.80, 5),
    ("SKU405", "饼干条", "零食", 5.00, 3.20, 4),
    ("SKU406", "五香肉干", "零食", 18.00, 12.00, 2),
]

# ============ 生成销售明细 ============
rng = np.random.default_rng(SEED)
rows = []

# 促销计划：随机 8% 的 (SKU, 日期) 组合打 8 折
promo_set = set()
for sku in SKUS:
    n = rng.integers(2, 6)  # 每个 SKU 在 91 天里做 2~5 天促销
    days = rng.choice(DAYS, size=n, replace=False)
    for d in days:
        promo_set.add((sku[0], int(d)))


def season_factor(d: date) -> float:
    """季节/节假日/周末系数"""
    f = 1.0
    if d.weekday() >= 5:            # 周六周日
        f *= 1.40
    if date(2026, 10, 1) <= d <= date(2026, 10, 7):   # 国庆
        f *= 1.80
    if date(2026, 11, 10) <= d <= date(2026, 11, 12): # 双11
        f *= 2.00
    if d.month == 10:
        f *= 1.05
    elif d.month == 11:
        f *= 1.12
    return f


for i in range(DAYS):
    d = START + timedelta(days=i)
    sf = season_factor(d)
    for store, sw in STORES.items():
        pref = STORE_CAT_PREF[store]
        pf = STORE_PRICE_FACTOR[store]
        skip = STORE_SKU_EXCLUDE.get(store, set())
        for code, name, cat, price, cost, base in SKUS:
            if code in skip:
                continue
            promo = (code, i) in promo_set
            mult = 1.5 if promo else 1.0
            qty = base * sw * pref[cat] * sf * mult * rng.normal(1.0, 0.25)
            qty = int(round(max(0.0, qty)))
            if qty == 0:
                continue
            unit = round(price * pf * (0.8 if promo else 1.0), 2)
            rows.append({
                "日期": d.isoformat(),
                "门店": store,
                "品类": cat,
                "SKU": code,
                "商品名称": name,
                "数量": qty,
                "单价": unit,
                "成本价": cost,
                "促销": 1 if promo else 0,
            })

sales = pd.DataFrame(rows)

# ============ 注入脏数据（模拟真实系统导出的毛病） ============
n = len(sales)
idx = rng.choice(n, size=max(1, int(n * 0.010)), replace=False)   # 1% 重复行
dups = sales.iloc[idx].copy()
sales = pd.concat([sales, dups], ignore_index=True)

idx = rng.choice(len(sales), size=30, replace=False)             # 30 行退货（负数量）
sales.loc[idx, "数量"] = -sales.loc[idx, "数量"]

idx = rng.choice(len(sales), size=15, replace=False)             # 15 行单价缺失
sales.loc[idx, "单价"] = np.nan

# 门店名两种写法混用
for store, short in [("鼓楼店", "鼓楼"), ("台江店", "台江")]:
    mask = (sales["门店"] == store)
    pos = sales[mask].index.to_numpy()
    pick = rng.choice(pos, size=int(len(pos) * 0.02), replace=False)
    sales.loc[pick, "门店"] = short

# 少量日期写成斜杠格式
idx = rng.choice(len(sales), size=25, replace=False)
mask = ~sales.loc[idx, "日期"].str.contains("/")
flash = sales.loc[idx][mask].index
for j in flash:
    sales.loc[j, "日期"] = sales.loc[j, "日期"].replace("-", "/")

sales = sales.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
sales["数量"] = sales["数量"].astype(int)
sales["单价"] = sales["单价"].astype(float).round(2)

# ============ 生成周库存快照 ============
# 每周一快照，覆盖整个区间，共 14 个快照点
sales_clean = sales[(sales["数量"] > 0) & sales["单价"].notna()].copy()
sales_clean = sales_clean.drop_duplicates()
sales_clean["日期"] = pd.to_datetime(sales_clean["日期"].str.replace("/", "-", regex=False))

inv_rows = []
last_week_end = {}
week_starts = []
cur = START
while cur <= START + timedelta(days=DAYS - 1):
    week_starts.append(cur)
    cur += timedelta(days=7)

for w, ws in enumerate(week_starts):
    we = min(ws + timedelta(days=6), START + timedelta(days=DAYS - 1))
    wk_sales = sales_clean[(sales_clean["日期"].dt.date >= ws) &
                           (sales_clean["日期"].dt.date <= we)]
    sold = wk_sales.groupby(["门店", "SKU"])["数量"].sum()

    for store in STORES:
        skip = STORE_SKU_EXCLUDE.get(store, set())
        for code, name, cat, price, cost, base in SKUS:
            if code in skip:
                continue
            key = (store, code)
            sold_qty = int(sold.get(key, 0))
            if w == 0:
                begin = int(round(sold_qty * rng.uniform(1.1, 1.6))) + rng.integers(3, 12)
                replenish = 0
            else:
                begin = int(last_week_end.get(key, 0))
                if rng.random() < 0.06:      # 6% 概率这周没补货 → 容易缺货
                    replenish = 0
                else:
                    replenish = int(round(sold_qty * rng.uniform(0.9, 1.3)))
            stock_in = begin + replenish
            end = max(0, stock_in - sold_qty)
            last_week_end[key] = end
            inv_rows.append({
                "快照日期": ws.isoformat(),
                "门店": store,
                "SKU": code,
                "期初库存": begin,
                "补货量": replenish,
                "本期销量": sold_qty,
                "期末库存": end,
            })

inventory = pd.DataFrame(inv_rows)

# ============ 落盘 ============
OUT_DIR.mkdir(parents=True, exist_ok=True)
sales_path = OUT_DIR / "sales_2026Q4.csv"
inv_path = OUT_DIR / "inventory_2026Q4.csv"
sales.to_csv(sales_path, index=False, encoding="utf-8-sig")
inventory.to_csv(inv_path, index=False, encoding="utf-8-sig")

print("=" * 46)
print("销售明细", sales_path)
print("  行数", len(sales), "| 列", len(sales.columns))
print("  日期范围", sales["日期"].min(), "~", sales["日期"].max())
print("  门店", sales["门店"].nunique(), "种写法 |", sorted(sales["门店"].unique()))
print("  SKU", sales["SKU"].nunique(), "| 品类", sales["品类"].nunique())
print()
print("库存快照", inv_path)
print("  行数", len(inventory), "| 快照周数", inventory["快照日期"].nunique())
print("  期末库存为 0（缺货）的行数", int((inventory["期末库存"] == 0).sum()))
print("=" * 46)

# ============ 设计说明 ============
"""
为什么这样设计：

1. 时间跨度 91 天（一个季度）
   能看出月趋势、周末效应、国庆和双11 两个峰值。一两天的数据做不出趋势。

2. 5 家门店、权重不同
   鼓楼店是主力店，闽侯店只有它 40% 的规模。这样毛利率的结构差异才有戏可看。

3. 24 个 SKU、4 个品类
   高频低价（水、可乐）和高价低频（坚果、芝士）混在一起，
   才能做 ABC 分类、价格带分析、动销率。

4. 促销标记 + 8 折
   能回答"促销到底带了多少量、牺牲了多少毛利"这类真实问题。

5. 第二张表是库存快照
   没有库存表，售罄率、动销率、周转天数、GMROI 全都算不了。
   这些正是零售经营分析岗 JD 里必写的指标。

6. 销售表故意埋了 5 类脏数据
   重复行 / 退货负数 / 单价缺失 / 门店名两种写法 / 日期斜杠格式。
   这不是偷懒，真实系统导出就长这样。洗不干净，后面所有指标都是错的。
"""
