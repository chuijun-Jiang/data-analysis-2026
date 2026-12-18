# 数据分析转型工作区（2026）

零售经营分析方向 · 12 周自学项目。仓库只放**代码、SQL、笔记、最终交付物**，原始数据一律不入库。

## 目录

| 目录 | 放什么 | 入库 |
|---|---|---|
| `data/` | 原始数据、中间宽表（csv / xlsx / parquet / sqlite） | 否，见 `.gitignore` |
| `notebooks/` | Jupyter 探索笔记本，命名 `01_xxx.ipynb` 按顺序 | 是 |
| `sql/` | 取数与指标 SQL，按主题分文件 | 是 |
| `projects/` | 成型的分析项目（每个项目一个子目录，含脚本 + README） | 是 |
| `reports/` | 最终交付物（HTML / PDF / 图表），中间件不进 | 是 |

## 环境

```powershell
conda activate da_ai
jupyter lab
```

环境清单见 `environment.yml`（conda 包 + pip 包全部锁定版本）。换机重建：

```powershell
conda env create -f environment.yml
```

## 工作流

```powershell
git status              # 看改了什么
git add -A
git commit -m "feat: xxx"
git push
```

## 约定

- 提交信息用中文写清楚"改了什么、为什么"
- 一个功能一次提交，别攒一星期再提交
- 数据文件永远不进仓库；需要复现时用 SQL 脚本 + 数据字典描述来源
