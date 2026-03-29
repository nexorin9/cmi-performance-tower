# 科间绩效横向比较塔（CMI校准版）

基于 CMI（病例组合指数）校准的科室绩效横向比较系统。

## 项目简介

解决不同科室收治病例难度不同导致的绩效不可比问题，输出标准化 KPI 矩阵、热力图和科室"健康档案"。帮助院长/绩效办横向比科室真实贡献，而不是被绝对数字误导。

## 核心功能

### CMI 计算与校准
- 计算每个科室的病例组合指数（CMI）
- 基于 CMI 对 KPI 进行校准，消除病例难度差异
- 生成可横向比较的标准化指标

### KPI 指标体系
- 平均住院日（LOS）
- 药占比、耗占比
- 手术率
- 例均费用

### 科室健康档案
- 自动识别科室优势指标
- 自动识别科室劣势指标
- 生成对标科室推荐

### 异常检测
- CMI 异常检测
- 住院日异常检测
- 药占比异常检测
- 病例数过少预警

### 报告与可视化
- Markdown 全院绩效报告
- HTML 交互式报告
- Matplotlib 静态图表
- Plotly 交互式热力图

## 安装

### 环境要求
- Python 3.10+

### 安装步骤

```bash
# 克隆项目
git clone <repository-url>
cd cmi-performance-tower

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 快速开始

### 1. 准备数据

在 `data/` 目录下准备以下 CSV 文件：

- `departments.csv` - 科室数据
- `cases.csv` - 病案首页数据
- `drg_weights.csv` - DRG 权重表

或使用示例数据进行测试：

```bash
python scripts/generate_mock_data.py
```

### 2. 运行分析

```bash
# 使用示例数据进行分析
cmi analyze --data-dir ./data --output-dir ./output

# 指定配置文件
cmi analyze --data-dir ./data --output-dir ./output --config config.yaml

# 生成单个科室报告
cmi report --dept-code D001 --data-dir ./data

# 科室对比
cmi compare --depts D001 D002 D003 --data-dir ./data
```

### 3. 导出报告

```bash
# 导出全院报告
cmi export --format markdown --output-dir ./output
cmi export --format html --output-dir ./output
```

## 示例输出

### KPI 矩阵表示例

运行分析后，Markdown 报告中包含如下格式的 KPI 矩阵表：

| 科室 | CMI | 排名 | 校准后住院日 | 药占比 | 耗占比 | 手术率 | 例均费用 |
|------|-----|------|-------------|--------|--------|--------|----------|
| ICU | 3.5241 | 1 | 14.2天 | 45.0% | 18.2% | 40.0% | ¥38250 |
| 骨科 | 2.2312 | 2 | 12.1天 | 22.0% | 25.1% | 85.0% | ¥25800 |
| 心内科 | 1.8123 | 3 | 9.5天 | 35.0% | 8.2% | 5.0% | ¥18200 |
| ... | ... | ... | ... | ... | ... | ... | ... |

### 科室详细档案示例

每个科室会生成详细的绩效档案，包含：
- **基本信息**：科室代码、类型、病例数、CMI 及全院排名
- **绩效指标**：原始值与 CMI 校准后值对比
- **优势/劣势指标**：自动识别的绩效亮点与待改进项
- **对标科室**：同类型科室中绩效最接近的前 3 个
- **异常预警**：ALERT（红色）、WARNING（橙色）、INFO（蓝色）分级预警

```bash
# 导出全院报告
cmi export --format markdown --output-dir ./output
cmi export --format html --output-dir ./output
```

## 配置说明

参考 `config.yaml.example` 文件进行配置：

```yaml
hospital_name: "XX医院"
data_dir: "./data"
output_dir: "./output"
cmi_adjustment_enabled: true

anomaly_thresholds:
  cmi_std_dev: 2.0
  los_diff_ratio: 0.3
  drug_ratio_diff: 0.1

dept_type_mapping:
 内科: ["心内科", "呼吸科", "消化科", "神经内科"]
 外科: ["骨科", "普外科", "泌尿外科"]
  ICU: ["ICU"]
  急诊: ["急诊内科"]
```

## 输出文件说明

运行分析后会生成以下文件：

- `hospital_performance_YYYYMMDD.md` - 全院绩效 Markdown 报告
- `hospital_performance_YYYYMMDD.html` - 全院绩效 HTML 交互式报告
- `figures/` - 图表目录
  - `cmi_bar.png` - 科室 CMI 柱状图
  - `kpi_heatmap.png` - KPI 热力图
  - `los_comparison.png` - 住院日对比图
  - `drug_ratio.png` - 药占比排名图
- `*_heatmap.html` - Plotly 交互式热力图

## 项目结构

```
cmi-performance-tower/
├── README.md
├── requirements.txt
├── pyproject.toml
├── config.yaml.example
├── .gitignore
├── buymeacoffee.png
├── data/
│   ├── README.md
│   ├── mock_departments.csv
│   ├── mock_cases.csv
│   └── mock_drg_weights.csv
├── templates/
│   └── report_template.html
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── loaders.py
│   ├── engines.py
│   ├── analyzers.py
│   ├── reporters.py
│   ├── visualizers.py
│   ├── cli.py
│   └── main.py
├── scripts/
│   └── generate_mock_data.py
└── tests/
    ├── test_engines.py
    ├── test_analyzers.py
    └── test_loaders.py
```

## 使用示例

### 示例：分析心内科绩效

```python
from src.loaders import CSVLoader
from src.engines import CMIEngine, KPIEngine, KPICalibrator
from src.analyzers import DepartmentProfiler, AnomalyDetector

# 加载数据
loader = CSVLoader()
depts = loader.load_departments('data/mock_departments.csv')
cases = loader.load_cases('data/mock_cases.csv')
drg_weights = loader.load_drg_weights('data/mock_drg_weights.csv')

# 计算 CMI
cmi_engine = CMIEngine(drg_weights)
dept_cmis = cmi_engine.calculate_all_cmis(cases)
hospital_cmi = cmi_engine.get_hospital_cmi(cases)

# 计算 KPI
kpi_engine = KPIEngine()
dept_kpis = kpi_engine.calculate_all_kpis(cases)

# 校准 KPI
calibrator = KPICalibrator()
calibrated = calibrator.get_calibrated_matrix(dept_kpis, dept_cmis, hospital_cmi)

# 检测异常
anomaly_detector = AnomalyDetector()
anomalies = anomaly_detector.detect_all_anomalies(dept_reports)

# 生成科室档案
profiler = DepartmentProfiler()
report = profiler.profile_department(dept_code, cases, kpis, calibrated, cmi_rank, anomalies)
```

## 依赖说明

- `pandas` - 数据处理
- `openpyxl` - Excel 文件读取
- `matplotlib` - 静态图表
- `plotly` - 交互式图表
- `jinja2` - HTML 模板渲染
- `click` / `typer` - CLI 框架
- `pyyaml` - YAML 配置解析
- `python-dotenv` - 环境变量管理

## 注意事项

1. 数据质量：确保输入数据的完整性和准确性
2. 病例数：病例数过少的科室统计结果可能不可靠（系统会自动预警）
3. CMI 校准：仅适用于病例数足够的科室
4. 数据安全：请勿在生产环境中使用真实患者数据

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
