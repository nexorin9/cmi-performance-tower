"""CLI入口.

使用typer实现命令行界面。
"""

from pathlib import Path
from typing import Optional

import typer
import yaml

from src.main import run_comparison, run_dept_report, run_full_analysis

app = typer.Typer(
    name="cmi",
    help="科间绩效横向比较塔 - 基于CMI校准的科室绩效横向比较系统",
    add_completion=False,
)


def load_config(config_path: Optional[str] = None) -> dict:
    """加载配置文件.

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    default_config = {
        "hospital_name": "医院",
        "data_dir": "./data",
        "output_dir": "./output",
        "cmi_adjustment_enabled": True,
        "anomaly_thresholds": {
            "cmi_std_dev": 2.0,
            "los_change": 0.2,
            "drug_ratio_change": 0.15,
            "low_volume_threshold": 30,
        },
        "dept_type_mapping": {},
    }

    if config_path and Path(config_path).exists():
        with open(config_path, encoding="utf-8") as f:
            user_config = yaml.safe_load(f) or {}
        default_config.update(user_config)

    return default_config


@app.command()
def analyze(
    data_dir: str = typer.Option("./data", help="数据目录路径"),
    output_dir: str = typer.Option("./output", help="输出目录路径"),
    format: str = typer.Option("both", help="报告格式: csv/excel/both"),
    config: Optional[str] = typer.Option(None, help="YAML配置文件路径"),
    verbose: bool = typer.Option(False, help="显示详细日志"),
    hospital_name: Optional[str] = typer.Option(None, help="医院名称"),
) -> None:
    """全院科室绩效分析.

    分析所有科室的绩效数据，生成KPI矩阵、热力图和科室档案。
    """
    config_dict = load_config(config)

    if hospital_name:
        config_dict["hospital_name"] = hospital_name

    config_dict["data_dir"] = data_dir
    config_dict["output_dir"] = output_dir
    config_dict["verbose"] = verbose

    if verbose:
        typer.echo("开始全院分析...")
        typer.echo(f"数据目录: {data_dir}")
        typer.echo(f"输出目录: {output_dir}")

    result = run_full_analysis(config_dict)

    if verbose:
        typer.echo("\n分析完成！")
        typer.echo(f"全院CMI: {result.hospital_cmi:.4f}")
        typer.echo(f"总病例数: {result.total_cases}")
        typer.echo(f"科室数量: {len(result.all_dept_reports)}")
        typer.echo(f"异常数量: {len(result.anomalies)}")

    typer.echo("\n报告已生成:")
    typer.echo(f"  - {output_dir}/hospital_performance_report.md")
    typer.echo(f"  - {output_dir}/hospital_performance_report.html")
    typer.echo(f"  - {output_dir}/figures/")


@app.command()
def report(
    dept_code: str = typer.Option(..., help="科室代码"),
    data_dir: str = typer.Option("./data", help="数据目录路径"),
    output_dir: str = typer.Option("./output", help="输出目录路径"),
    format: str = typer.Option("markdown", help="报告格式: markdown/html"),
    config: Optional[str] = typer.Option(None, help="YAML配置文件路径"),
    verbose: bool = typer.Option(False, help="显示详细日志"),
) -> None:
    """生成单个科室详细报告.

    生成指定科室的详细绩效档案，包含KPI指标、异常预警和对标分析。
    """
    config_dict = load_config(config)
    config_dict["data_dir"] = data_dir
    config_dict["output_dir"] = output_dir
    config_dict["verbose"] = verbose

    if verbose:
        typer.echo(f"生成科室 {dept_code} 的详细报告...")

    result = run_dept_report(dept_code, config_dict)

    if result is None:
        typer.echo(f"错误: 找不到科室 {dept_code}", err=True)
        raise typer.Exit(code=1)

    typer.echo("\n科室报告已生成:")
    typer.echo(f"  - {output_dir}/dept_{dept_code}_report.md")


@app.command()
def compare(
    dept_codes: str = typer.Option(..., help="科室代码列表，逗号分隔"),
    data_dir: str = typer.Option("./data", help="数据目录路径"),
    output_dir: str = typer.Option("./output", help="输出目录路径"),
    config: Optional[str] = typer.Option(None, help="YAML配置文件路径"),
    verbose: bool = typer.Option(False, help="显示详细日志"),
) -> None:
    """多科室对比报告.

    对比多个科室的绩效指标，生成对比分析报告。
    """
    config_dict = load_config(config)
    config_dict["data_dir"] = data_dir
    config_dict["output_dir"] = output_dir
    config_dict["verbose"] = verbose

    dept_list = [d.strip() for d in dept_codes.split(",")]

    if verbose:
        typer.echo(f"对比科室: {', '.join(dept_list)}")

    result = run_comparison(dept_list, config_dict)

    if result is None:
        typer.echo("错误: 无法生成对比报告", err=True)
        raise typer.Exit(code=1)

    typer.echo("\n对比报告已生成:")
    typer.echo(f"  - {output_dir}/comparison_report.md")
    typer.echo(f"  - {output_dir}/comparison_radar.png")


@app.command()
def export(
    format: str = typer.Option("markdown", help="导出格式: markdown/html/pdf"),
    output_dir: str = typer.Option("./output", help="输出目录路径"),
    data_dir: str = typer.Option("./data", help="数据目录路径"),
    config: Optional[str] = typer.Option(None, help="YAML配置文件路径"),
    verbose: bool = typer.Option(False, help="显示详细日志"),
) -> None:
    """导出全院报告.

    导出全院绩效比较报告为指定格式。
    """
    config_dict = load_config(config)
    config_dict["data_dir"] = data_dir
    config_dict["output_dir"] = output_dir
    config_dict["verbose"] = verbose

    if verbose:
        typer.echo(f"导出全院报告 ({format})...")

    result = run_full_analysis(config_dict)

    typer.echo(f"\n报告已导出到: {output_dir}")


if __name__ == "__main__":
    app()
