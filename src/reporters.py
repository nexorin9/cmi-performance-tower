"""报告生成器.

提供Markdown和HTML格式的报告生成功能。
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.models import Anomaly, DepartmentReport


class MarkdownReporter:
    """Markdown格式报告生成器."""

    def __init__(self, hospital_name: str = "医院"):
        """初始化Markdown报告生成器.

        Args:
            hospital_name: 医院名称
        """
        self.hospital_name = hospital_name

    def generate_header(
        self, report_date: str, data_period: str
    ) -> str:
        """生成报告头部.

        Args:
            report_date: 报告日期
            data_period: 数据周期

        Returns:
            Markdown格式的报告头部
        """
        return f"""# {self.hospital_name} 科室绩效横向比较报告

**报告日期**: {report_date}
**数据周期**: {data_period}

---
"""

    def generate_executive_summary(
        self, all_dept_reports: list[DepartmentReport], hospital_cmi: float
    ) -> str:
        """生成全院摘要.

        Args:
            all_dept_reports: 所有科室报告
            hospital_cmi: 全院CMI

        Returns:
            Markdown格式的全院摘要
        """
        total_cases = sum(r.cases_count for r in all_dept_reports)
        alert_depts = [
            r.dept_info.dept_name
            for r in all_dept_reports
            if any(a.severity == "ALERT" for a in r.anomalies)
        ]
        warning_depts = [
            r.dept_info.dept_name
            for r in all_dept_reports
            if any(a.severity == "WARNING" for a in r.anomalies)
        ]

        summary = f"""## 执行摘要

| 指标 | 数值 |
|------|------|
| 全院CMI | {hospital_cmi:.4f} |
| 总病例数 | {total_cases} |
| 科室数量 | {len(all_dept_reports)} |

"""
        if alert_depts:
            summary += "### 🚨 需要重点关注（ALERT）\n\n- " + "\n- ".join(alert_depts) + "\n\n"
        if warning_depts:
            summary += "### ⚠️ 需要关注（WARNING）\n\n- " + "\n- ".join(warning_depts) + "\n\n"
        return summary

    def generate_kpi_matrix_table(
        self, all_dept_reports: list[DepartmentReport]
    ) -> str:
        """生成KPI矩阵表.

        Args:
            all_dept_reports: 所有科室报告

        Returns:
            Markdown格式的KPI矩阵表
        """
        # 按CMI排名排序
        sorted_reports = sorted(all_dept_reports, key=lambda r: r.cmi_rank)

        table = """## KPI矩阵表

| 科室 | CMI | 排名 | 校准后住院日 | 药占比 | 耗占比 | 手术率 | 例均费用 |
|------|-----|------|-------------|--------|--------|--------|----------|
"""
        for r in sorted_reports:
            table += f"| {r.dept_info.dept_name} | {r.cmi:.4f} | {r.cmi_rank} | {r.calibrated_los:.1f}天 | {r.drug_ratio*100:.1f}% | {r.material_ratio*100:.1f}% | {r.surgery_rate*100:.1f}% | ¥{r.cost_per_case:.0f} |\n"
        return table + "\n"

    def generate_dept_section(self, dept_report: DepartmentReport) -> str:
        """生成单个科室的详细档案.

        Args:
            dept_report: 科室报告

        Returns:
            Markdown格式的科室详细档案
        """
        r = dept_report
        section = f"""## {r.dept_info.dept_name}

### 基本信息

- **科室代码**: {r.dept_info.dept_code}
- **科室类型**: {r.dept_info.dept_type}
- **病例数**: {r.cases_count}
- **CMI**: {r.cmi:.4f}（全院排名：{r.cmi_rank}）

### 绩效指标

| 指标 | 原始值 | 校准后 | 说明 |
|------|--------|--------|------|
| 平均住院日 | {r.avg_los:.1f}天 | {r.calibrated_los:.1f}天 | CMI校准后 |
| 药占比 | {r.drug_ratio*100:.1f}% | {r.calibrated_drug_ratio*100:.1f}% | CMI校准后 |
| 耗占比 | {r.material_ratio*100:.1f}% | - | 原始值 |
| 手术率 | {r.surgery_rate*100:.1f}% | - | 原始值 |
| 例均费用 | ¥{r.cost_per_case:.0f} | ¥{r.calibrated_cost:.0f} | CMI校准后 |

"""
        if r.strengths:
            section += "### 优势指标\n\n"
            for s in r.strengths:
                section += f"- {s}\n"
            section += "\n"

        if r.weaknesses:
            section += "### 劣势指标\n\n"
            for w in r.weaknesses:
                section += f"- {w}\n"
            section += "\n"

        if r.comparison_narrative:
            section += f"### 院内位置\n\n{r.comparison_narrative}\n\n"

        if r.peer_depts:
            section += "### 对标科室\n\n" + "、".join(r.peer_depts) + "\n\n"

        if r.anomalies:
            section += "### 异常预警\n\n"
            for a in r.anomalies:
                emoji = {"ALERT": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}.get(a.severity, "•")
                section += f"- {emoji} [{a.severity}] {a.message}\n"
            section += "\n"

        return section

    def generate_anomaly_summary(self, anomalies: list[Anomaly]) -> str:
        """生成异常预警区块.

        Args:
            anomalies: 异常列表

        Returns:
            Markdown格式的异常预警区块
        """
        if not anomalies:
            return "## 异常预警\n\n暂无异常。\n\n"

        grouped = {"ALERT": [], "WARNING": [], "INFO": []}
        for a in anomalies:
            if a.severity in grouped:
                grouped[a.severity].append(a)

        summary = "## 异常预警汇总\n\n"

        if grouped["ALERT"]:
            summary += "### 🚨 ALERT（需立即处理）\n\n"
            for a in grouped["ALERT"]:
                summary += f"- **{a.dept_code}**: {a.message}\n"
            summary += "\n"

        if grouped["WARNING"]:
            summary += "### ⚠️ WARNING（需关注）\n\n"
            for a in grouped["WARNING"]:
                summary += f"- **{a.dept_code}**: {a.message}\n"
            summary += "\n"

        if grouped["INFO"]:
            summary += "### ℹ️ INFO（供参考）\n\n"
            for a in grouped["INFO"]:
                summary += f"- **{a.dept_code}**: {a.message}\n"
            summary += "\n"

        return summary

    def generate_ranking_list(
        self, all_dept_reports: list[DepartmentReport], metric: str
    ) -> str:
        """生成单项指标排名表.

        Args:
            all_dept_reports: 所有科室报告
            metric: 指标名称（cmi/los/drug_ratio等）

        Returns:
            Markdown格式的单项指标排名表
        """
        metric_map = {
            "cmi": ("CMI", lambda r: r.cmi),
            "los": ("平均住院日", lambda r: r.calibrated_los),
            "drug_ratio": ("药占比", lambda r: r.drug_ratio),
            "material_ratio": ("耗占比", lambda r: r.material_ratio),
            "surgery_rate": ("手术率", lambda r: r.surgery_rate),
            "cost_per_case": ("例均费用", lambda r: r.cost_per_case),
        }

        if metric not in metric_map:
            return ""

        label, key_func = metric_map[metric]
        sorted_reports = sorted(all_dept_reports, key=key_func, reverse=(metric != "los"))

        table = f"## {label}排名\n\n| 排名 | 科室 | {label} |\n|------|------|--------|\n"
        for rank, r in enumerate(sorted_reports, 1):
            value = key_func(r)
            if metric in ("drug_ratio", "material_ratio", "surgery_rate"):
                table += f"| {rank} | {r.dept_info.dept_name} | {value*100:.1f}% |\n"
            elif metric == "cost_per_case":
                table += f"| {rank} | {r.dept_info.dept_name} | ¥{value:.0f} |\n"
            elif metric == "los":
                table += f"| {rank} | {r.dept_info.dept_name} | {value:.1f}天 |\n"
            else:
                table += f"| {rank} | {r.dept_info.dept_name} | {value:.4f} |\n"
        return table + "\n"

    def write_report(
        self, content: str, output_path: str
    ) -> None:
        """写入Markdown文件.

        Args:
            content: Markdown内容
            output_path: 输出文件路径
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)


class HTMLReporter:
    """HTML格式报告生成器."""

    def __init__(self, hospital_name: str = "医院"):
        """初始化HTML报告生成器.

        Args:
            hospital_name: 医院名称
        """
        self.hospital_name = hospital_name
        self.env = Environment(
            loader=FileSystemLoader(
                Path(__file__).parent.parent / "templates"
            ),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def render_header(self, ctx: dict) -> str:
        """渲染HTML头部.

        Args:
            ctx: 模板上下文

        Returns:
            HTML头部
        """
        template = self.env.get_template("report_template.html")
        return template.render(**ctx)

    def render_kpi_matrix_table(
        self, all_dept_reports: list[DepartmentReport]
    ) -> str:
        """渲染KPI矩阵表格（可排序）.

        Args:
            all_dept_reports: 所有科室报告

        Returns:
            HTML表格
        """
        sorted_reports = sorted(all_dept_reports, key=lambda r: r.cmi_rank)
        rows = ""
        for r in sorted_reports:
            anomaly_class = ""
            if any(a.severity == "ALERT" for a in r.anomalies):
                anomaly_class = "table-danger"
            elif any(a.severity == "WARNING" for a in r.anomalies):
                anomaly_class = "table-warning"

            rows += f"""
            <tr class="{anomaly_class}">
                <td>{r.dept_info.dept_name}</td>
                <td>{r.cmi:.4f}</td>
                <td>{r.cmi_rank}</td>
                <td>{r.calibrated_los:.1f}天</td>
                <td>{r.drug_ratio*100:.1f}%</td>
                <td>{r.material_ratio*100:.1f}%</td>
                <td>{r.surgery_rate*100:.1f}%</td>
                <td>¥{r.cost_per_case:.0f}</td>
            </tr>
            """
        return rows

    def render_dept_cards(self, all_dept_reports: list[DepartmentReport]) -> str:
        """渲染科室卡片.

        Args:
            all_dept_reports: 所有科室报告

        Returns:
            HTML卡片
        """
        cards = ""
        for r in all_dept_reports:
            strength_items = "".join(
                f'<li class="list-group-item list-group-item-success">{s}</li>'
                for s in r.strengths
            )
            weakness_items = "".join(
                f'<li class="list-group-item list-group-item-danger">{w}</li>'
                for w in r.weaknesses
            )

            anomaly_badges = ""
            for a in r.anomalies:
                badge_class = {
                    "ALERT": "badge-danger",
                    "WARNING": "badge-warning",
                    "INFO": "badge-info",
                }.get(a.severity, "badge-secondary")
                anomaly_badges += (
                    f'<span class="badge {badge_class}">{a.severity}: {a.message}</span> '
                )

            cards += f"""
            <div class="col-md-6 mb-4">
                <div class="card">
                    <div class="card-header">
                        <h5>{r.dept_info.dept_name}</h5>
                        <small>{r.dept_info.dept_type} | CMI: {r.cmi:.4f} (排名{r.cmi_rank})</small>
                    </div>
                    <div class="card-body">
                        <p>病例数: {r.cases_count}</p>
                        <p>校准后住院日: {r.calibrated_los:.1f}天</p>
                        <p>药占比: {r.drug_ratio*100:.1f}%</p>
                        <p>耗占比: {r.material_ratio*100:.1f}%</p>
                        <p>手术率: {r.surgery_rate*100:.1f}%</p>
                        <p>例均费用: ¥{r.cost_per_case:.0f}</p>
                        {f'<div class="mt-2">{anomaly_badges}</div>' if anomaly_badges else ''}
                    </div>
                    <ul class="list-group list-group-flush">
                        {strength_items if strength_items else ''}
                        {weakness_items if weakness_items else ''}
                    </ul>
                </div>
            </div>
            """
        return cards

    def render_anomaly_alerts(self, anomalies: list[Anomaly]) -> str:
        """渲染异常预警区.

        Args:
            anomalies: 异常列表

        Returns:
            HTML异常预警区
        """
        if not anomalies:
            return '<div class="alert alert-success">暂无异常</div>'

        html = ""
        for a in anomalies:
            alert_class = {
                "ALERT": "alert-danger",
                "WARNING": "alert-warning",
                "INFO": "alert-info",
            }.get(a.severity, "alert-secondary")
            html += f"""
            <div class="alert {alert_class} alert-dismissible fade show" role="alert">
                <strong>[{a.severity}] {a.dept_code}</strong>: {a.message}
                <button type="button" class="close" data-dismiss="alert">
                    <span>&times;</span>
                </button>
            </div>
            """
        return html

    def render_footer(self, generated_by: str, timestamp: str) -> str:
        """渲染页脚.

        Args:
            generated_by: 生成者
            timestamp: 时间戳

        Returns:
            HTML页脚
        """
        return f"""
        <footer class="mt-5 text-center text-muted">
            <p>由 {generated_by} 生成于 {timestamp}</p>
        </footer>
        """

    def write_report(
        self,
        content: str,
        output_path: str
    ) -> None:
        """写入HTML文件.

        Args:
            content: HTML内容
            output_path: 输出文件路径
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)


__all__ = ["HTMLReporter", "MarkdownReporter"]
