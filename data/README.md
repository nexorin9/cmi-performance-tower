# 数据目录

本目录用于存放医院绩效分析所需的数据文件。

## 目录结构

- `raw/` - 原始数据文件（从医院信息系统导出的数据）
- `output/` - 分析结果输出文件

## 数据文件说明

### 科室数据 (departments.csv)
| 字段 | 说明 |
|------|------|
| dept_code | 科室代码 |
| dept_name | 科室名称 |
| dept_type | 科室类型（内科/外科/ICU/急诊等） |

### 病案首页数据 (cases.csv)
| 字段 | 说明 |
|------|------|
| case_id | 病例ID |
| dept_code | 科室代码 |
| drg_code | DRG分组代码 |
| rw | 相对权重 |
| age | 年龄 |
| gender | 性别 |
| los | 住院天数 |
| cost | 总费用 |
| drug_cost | 药品费用 |
| material_cost | 耗材费用 |
| surgery_flag | 手术标志 |

### DRG权重表 (drg_weights.csv)
| 字段 | 说明 |
|------|------|
| drg_code | DRG分组代码 |
| drg_name | DRG分组名称 |
| rw | 标准相对权重 |

## 模拟数据

`mock_departments.csv`、`mock_cases.csv`、`mock_drg_weights.csv` 为示例数据，用于演示系统功能。
