"""程序主入口.

整合数据加载→分析→报告生成全流程。
"""

from datetime import datetime
from pathlib import Path
from typing import Optional

from src.analyzers import AnomalyDetector, DepartmentProfiler
from src.engines import CMIEngine, KPICalibrator, KPIEngine
from src.loaders import CSVLoader
from src.models import (
    AnalysisResult,
    DepartmentReport,
)
from src.reporters import HTMLReporter, MarkdownReporter
from src.visualizers import MatplotlibVisualizer, PlotlyVisualizer


def validate_config(config: dict) -> None:
    """校验必要参数.

    Args:
        config: 配置字典

    Raises:
        ValueError: 配置参数不完整
    """
    required_keys = ["data_dir", "output_dir"]
    for key in required_keys:
        if key not in config:
            raise ValueError(f"配置缺少必要参数: {key}")


def run_full_analysis(config: dict) -> AnalysisResult:
    """运行全院分析.

    Args:
        config: 配置字典，包含 data_dir、output_dir 等

    Returns:
        AnalysisResult 全院分析结果
    """
    validate_config(config)

    data_dir = Path(config["data_dir"])
    output_dir = Path(config["output_dir"])
    hospital_name = config.get("hospital_name", "医院")
    cmi_adjustment_enabled = config.get("cmi_adjustment_enabled", True)

    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = output_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    # 加载数据
    csv_loader = CSVLoader()

    departments = []
    cases = []
    drg_weights = []

    # 读取科室数据
    dept_csv = data_dir / "mock_departments.csv"
    if dept_csv.exists():
        departments = csv_loader.load_departments(str(dept_csv))

    # 读取病例数据
    cases_csv = data_dir / "mock_cases.csv"
    if cases_csv.exists():
        cases = csv_loader.load_cases(str(cases_csv))

    # 读取DRG权重
    drg_csv = data_dir / "mock_drg_weights.csv"
    if drg_csv.exists():
        drg_weights = csv_loader.load_drg_weights(str(drg_csv))

    if not departments or not cases:
        raise ValueError("数据加载失败：请检查数据目录中的文件")

    # 按科室分组病例
    dept_cases_dict = {}
    for case in cases:
        if case.dept_code not in dept_cases_dict:
            dept_cases_dict[case.dept_code] = []
        dept_cases_dict[case.dept_code].append(case)

    # 创建科室信息映射
    dept_info_dict = {d.dept_code: d for d in departments}

    # 计算CMI
    cmi_engine = CMIEngine()
    all_dept_cmis = cmi_engine.calculate_all_cmis(dept_cases_dict)
    hospital_cmi = cmi_engine.get_hospital_cmi(cases)
    cmi_ranks = cmi_engine.get_cmi_rank(all_dept_cmis)

    # 计算KPI
    kpi_engine = KPIEngine()
    all_dept_kpis = kpi_engine.calculate_all_kpis(dept_cases_dict)

    # 校准KPI
    calibrator = KPICalibrator(cmi_adjustment_enabled=cmi_adjustment_enabled)
    calibrated_matrix = calibrator.get_calibrated_matrix(
        all_dept_kpis, all_dept_cmis, hospital_cmi
    )

    # 检测异常
    anomaly_detector = AnomalyDetector()

    # 生成科室档案
    profiler = DepartmentProfiler()
    all_dept_reports = []

    for dept_code, cases_list in dept_cases_dict.items():
        if dept_code not in dept_info_dict:
            continue

        kpis = all_dept_kpis.get(dept_code)
        calibrated = calibrated_matrix.get(dept_code)
        if not kpis or not calibrated:
            continue

        # 检测该科室异常
        dept_anomalies = []
        for a in anomaly_detector.detect_all_anomalies(
            [DepartmentReport(
                dept_info=dept_info_dict[dept_code],
                cases_count=len(cases_list),
                cmi=all_dept_cmis.get(dept_code, 0),
                cmi_rank=cmi_ranks.get(dept_code, 0),
                avg_los=kpis.avg_los,
                drug_ratio=kpis.drug_ratio,
                material_ratio=kpis.material_ratio,
                surgery_rate=kpis.surgery_rate,
                cost_per_case=kpis.cost_per_case,
                calibrated_los=calibrated.calibrated_los,
                calibrated_cost=calibrated.calibrated_cost,
                calibrated_drug_ratio=calibrated.calibrated_drug_ratio,
            )]
        ):
            a.dept_code = dept_code
            dept_anomalies.append(a)

        report = profiler.profile_department(
            dept_info=dept_info_dict[dept_code],
            cases=cases_list,
            kpis=kpis,
            calibrated_kpis=calibrated,
            cmi_rank=cmi_ranks.get(dept_code, 0),
            anomalies=dept_anomalies,
        )
        all_dept_reports.append(report)

    # 汇总异常
    all_anomalies = anomaly_detector.detect_all_anomalies(all_dept_reports)

    # 生成报告
    report_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data_period = "最近一个月"  # TODO: 从配置或数据中获取

    md_reporter = MarkdownReporter(hospital_name=hospital_name)
    html_reporter = HTMLReporter(hospital_name=hospital_name)

    # 生成Markdown报告
    md_content = md_reporter.generate_header(report_date, data_period)
    md_content += md_reporter.generate_executive_summary(all_dept_reports, hospital_cmi)
    md_content += md_reporter.generate_kpi_matrix_table(all_dept_reports)
    md_content += md_reporter.generate_anomaly_summary(all_anomalies)
    for report in all_dept_reports:
        md_content += md_reporter.generate_dept_section(report)

    md_reporter.write_report(
        md_content,
        str(output_dir / "hospital_performance_report.md")
    )

    # 生成HTML报告
    html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{hospital_name} - 科室绩效横向比较报告</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@4.6.2/dist/css/bootstrap.min.css">
    <style>
        body {{ padding: 20px; }}
        .card {{ margin-bottom: 20px; }}
        .table-danger {{ background-color: #f8d7da; }}
        .table-warning {{ background-color: #fff3cd; }}
    </style>
</head>
<body>
<div class="container-fluid">
    <h1 class="text-center mb-4">{hospital_name} - 科室绩效横向比较报告</h1>
    <p class="text-center text-muted">报告日期: {report_date} | 数据周期: {data_period}</p>

    <h2>执行摘要</h2>
    <div class="row mb-4">
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">全院CMI</h5>
                    <p class="card-text display-4">{hospital_cmi:.4f}</p>
                </div>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">总病例数</h5>
                    <p class="card-text display-4">{len(cases)}</p>
                </div>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">科室数量</h5>
                    <p class="card-text display-4">{len(all_dept_reports)}</p>
                </div>
            </div>
        </div>
    </div>

    <h2>KPI矩阵表</h2>
    <table class="table table-striped table-bordered">
        <thead class="thead-dark">
            <tr>
                <th>科室</th>
                <th>CMI</th>
                <th>排名</th>
                <th>校准后住院日</th>
                <th>药占比</th>
                <th>耗占比</th>
                <th>手术率</th>
                <th>例均费用</th>
            </tr>
        </thead>
        <tbody>
            {html_reporter.render_kpi_matrix_table(sorted(all_dept_reports, key=lambda r: r.cmi_rank))}
        </tbody>
    </table>

    <h2>异常预警</h2>
    {html_reporter.render_anomaly_alerts(all_anomalies)}

    <h2>科室详细档案</h2>
    <div class="row">
        {html_reporter.render_dept_cards(all_dept_reports)}
    </div>

    {html_reporter.render_footer("CMI Performance Tower", report_date)}
</div>
<script src="https://cdn.jsdelivr.net/npm/jquery@3.5.1/dist/jquery.slim.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@4.6.2/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""
    html_reporter.write_report(
        html_content,
        str(output_dir / "hospital_performance_report.html")
    )

    # 生成Matplotlib图表
    mpl_visualizer = MatplotlibVisualizer()

    raw_los_dict = {code: kpis.raw_avg_los for code, kpis in all_dept_kpis.items()}
    calibrated_los_dict = {code: calib.calibrated_los for code, calib in calibrated_matrix.items()}

    mpl_visualizer.plot_cmi_bar_chart(
        all_dept_cmis,
        str(figures_dir / "cmi_bar_chart.png"),
        hospital_avg_cmi=hospital_cmi,
    )
    mpl_visualizer.plot_kpi_heatmap(
        all_dept_reports,
        str(figures_dir / "kpi_heatmap.png"),
    )
    mpl_visualizer.plot_los_comparison(
        raw_los_dict,
        calibrated_los_dict,
        str(figures_dir / "los_comparison.png"),
    )
    mpl_visualizer.plot_drug_ratio_trend(
        all_dept_reports,
        str(figures_dir / "drug_ratio_trend.png"),
    )

    # 生成Plotly交互图表
    plotly_visualizer = PlotlyVisualizer()
    plotly_visualizer.plot_interactive_heatmap(
        all_dept_reports,
        str(figures_dir / "kpi_heatmap_interactive.html"),
    )
    plotly_visualizer.plot_cmi_distribution(
        cases,
        str(figures_dir / "cmi_distribution.html"),
    )
    plotly_visualizer.plot_anomaly_timeline(
        all_anomalies,
        str(figures_dir / "anomaly_timeline.html"),
    )

    return AnalysisResult(
        hospital_name=hospital_name,
        hospital_cmi=hospital_cmi,
        total_cases=len(cases),
        report_date=report_date,
        data_period=data_period,
        all_dept_reports=all_dept_reports,
        anomalies=all_anomalies,
        all_dept_cmis=all_dept_cmis,
    )


def run_dept_report(dept_code: str, config: dict) -> Optional[DepartmentReport]:
    """生成单个科室详细报告.

    Args:
        dept_code: 科室代码
        config: 配置字典

    Returns:
        DepartmentReport 或 None
    """
    # 复用 run_full_analysis 的逻辑，但返回单个科室报告
    try:
        result = run_full_analysis(config)
        for report in result.all_dept_reports:
            if report.dept_info.dept_code == dept_code:
                return report
        return None
    except Exception:
        return None


def run_comparison(dept_codes: list[str], config: dict) -> Optional[AnalysisResult]:
    """生成多科室对比报告.

    Args:
        dept_codes: 科室代码列表
        config: 配置字典

    Returns:
        AnalysisResult 或 None
    """
    try:
        result = run_full_analysis(config)
        # 过滤出需要对比的科室
        result.all_dept_reports = [
            r for r in result.all_dept_reports
            if r.dept_info.dept_code in dept_codes
        ]
        return result
    except Exception:
        return None


def print_summary(result: AnalysisResult) -> None:
    """打印简要摘要.

    Args:
        result: 分析结果
    """
    print("\n" + "=" * 60)
    print(f"{result.hospital_name} - 科室绩效横向比较报告")
    print("=" * 60)
    print(f"全院CMI: {result.hospital_cmi:.4f}")
    print(f"总病例数: {result.total_cases}")
    print(f"科室数量: {len(result.all_dept_reports)}")
    print(f"异常数量: {len(result.anomalies)}")
    print("\n科室KPI摘要:")
    print("-" * 60)
    print(f"{'科室':<12} {'CMI':<8} {'排名':<6} {'校准住院日':<10} {'药占比':<10}")
    print("-" * 60)
    for r in sorted(result.all_dept_reports, key=lambda x: x.cmi_rank):
        print(
            f"{r.dept_info.dept_name:<12} "
            f"{r.cmi:<8.4f} "
            f"{r.cmi_rank:<6} "
            f"{r.calibrated_los:<10.1f} "
            f"{r.drug_ratio*100:<10.1f}%"
        )
    print("-" * 60)


if __name__ == "__main__":
    import typer

    from src.cli import app
    typer.run(app)
