"""可视化图表生成器.

提供Matplotlib和Plotly格式的图表生成功能。
"""

from pathlib import Path
from typing import Optional

import matplotlib

matplotlib.use("Agg")  # 使用非交互式后端
import matplotlib.pyplot as plt

from src.models import Anomaly, Case, DepartmentReport

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


class MatplotlibVisualizer:
    """Matplotlib图表生成器."""

    def plot_cmi_bar_chart(
        self,
        all_dept_cmis: dict[str, float],
        output_path: str,
        hospital_avg_cmi: Optional[float] = None,
    ) -> None:
        """科室CMI横向柱状图.

        Args:
            all_dept_cmis: 科室代码到CMI的字典
            output_path: 输出文件路径
            hospital_avg_cmi: 全院平均CMI（参考线）
        """
        if not all_dept_cmis:
            return

        # 按CMI排序
        sorted_items = sorted(all_dept_cmis.items(), key=lambda x: x[1], reverse=True)
        dept_names = [item[0] for item in sorted_items]
        cmi_values = [item[1] for item in sorted_items]

        fig, ax = plt.subplots(figsize=(10, max(6, len(dept_names) * 0.5)))

        colors = ["#2ecc71" if cmi >= 1.0 else "#e74c3c" if cmi < 0.8 else "#3498db" for cmi in cmi_values]
        bars = ax.barh(range(len(dept_names)), cmi_values, color=colors)

        ax.set_yticks(range(len(dept_names)))
        ax.set_yticklabels(dept_names)
        ax.set_xlabel("CMI")
        ax.set_title("科室CMI横向比较")
        ax.invert_yaxis()

        # 添加数值标签
        for i, (bar, cmi) in enumerate(zip(bars, cmi_values)):
            ax.text(bar.get_width() + 0.02, bar.get_y() + bar.get_height() / 2,
                    f"{cmi:.3f}", va="center", fontsize=9)

        # 添加院均值参考线
        if hospital_avg_cmi:
            ax.axvline(x=hospital_avg_cmi, color="orange", linestyle="--",
                       linewidth=2, label=f"院均值: {hospital_avg_cmi:.3f}")
            ax.legend()

        ax.set_xlim(0, max(cmi_values) * 1.15)
        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_kpi_heatmap(
        self,
        all_dept_reports: list[DepartmentReport],
        output_path: str,
    ) -> None:
        """科室×KPI热力图.

        Args:
            all_dept_reports: 所有科室报告
            output_path: 输出文件路径
        """
        if not all_dept_reports:
            return

        # 准备数据
        depts = [r.dept_info.dept_name for r in all_dept_reports]
        kpi_names = ["CMI", "校准住院日", "药占比", "耗占比", "手术率", "例均费用"]

        data = []
        for r in all_dept_reports:
            # 标准化到0-1范围
            row = [
                min(r.cmi / 2.0, 1.0) if r.cmi > 0 else 0,
                min(r.calibrated_los / 30.0, 1.0),  # 假设30天为上限
                r.drug_ratio,
                r.material_ratio,
                r.surgery_rate,
                min(r.cost_per_case / 50000.0, 1.0) if r.cost_per_case > 0 else 0,
            ]
            data.append(row)

        fig, ax = plt.subplots(figsize=(12, max(8, len(depts) * 0.6)))
        im = ax.imshow(data, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)

        ax.set_xticks(range(len(kpi_names)))
        ax.set_xticklabels(kpi_names, rotation=45, ha="right")
        ax.set_yticks(range(len(depts)))
        ax.set_yticklabels(depts)

        # 添加数值标签
        for i in range(len(depts)):
            for j in range(len(kpi_names)):
                value = data[i][j]
                text_color = "white" if value < 0.3 or value > 0.7 else "black"
                ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                        color=text_color, fontsize=8)

        plt.colorbar(im, ax=ax, label="标准化值")
        ax.set_title("科室KPI热力图（颜色越绿越好）")
        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_los_comparison(
        self,
        raw_los: dict[str, float],
        calibrated_los: dict[str, float],
        output_path: str,
    ) -> None:
        """原始vs校准后住院日对比双柱图.

        Args:
            raw_los: 原始住院日字典
            calibrated_los: 校准后住院日字典
            output_path: 输出文件路径
        """
        if not raw_los:
            return

        depts = list(raw_los.keys())
        raw_values = [raw_los.get(d, 0) for d in depts]
        calib_values = [calibrated_los.get(d, 0) for d in depts]

        x = range(len(depts))
        width = 0.35

        fig, ax = plt.subplots(figsize=(12, max(6, len(depts) * 0.4)))
        ax.bar([i - width/2 for i in x], raw_values, width, label="原始住院日", color="#3498db")
        ax.bar([i + width/2 for i in x], calib_values, width, label="校准后住院日", color="#2ecc71")

        ax.set_xticks(x)
        ax.set_xticklabels(depts, rotation=45, ha="right")
        ax.set_ylabel("住院天数")
        ax.set_title("科室住院日对比（原始 vs CMI校准后）")
        ax.legend()

        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_drug_ratio_trend(
        self,
        dept_reports: list[DepartmentReport],
        output_path: str,
    ) -> None:
        """科室药占比排名条形图.

        Args:
            dept_reports: 科室报告列表
            output_path: 输出文件路径
        """
        if not dept_reports:
            return

        sorted_reports = sorted(dept_reports, key=lambda r: r.drug_ratio, reverse=True)
        depts = [r.dept_info.dept_name for r in sorted_reports]
        drug_ratios = [r.drug_ratio * 100 for r in sorted_reports]

        fig, ax = plt.subplots(figsize=(10, max(6, len(depts) * 0.5)))
        colors = ["#e74c3c" if v > 50 else "#f39c12" if v > 40 else "#2ecc71" for v in drug_ratios]
        bars = ax.barh(range(len(depts)), drug_ratios, color=colors)

        ax.set_yticks(range(len(depts)))
        ax.set_yticklabels(depts)
        ax.set_xlabel("药占比 (%)")
        ax.set_title("科室药占比排名")
        ax.invert_yaxis()

        # 添加参考线
        ax.axvline(x=50, color="red", linestyle="--", alpha=0.5, label="50% 参考线")
        ax.axvline(x=40, color="orange", linestyle="--", alpha=0.5, label="40% 参考线")
        ax.legend()

        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_dept_comparison_radar(
        self,
        dept_a: str,
        dept_b: str,
        labels: list[str],
        values_a: list[float],
        values_b: list[float],
        output_path: str,
    ) -> None:
        """两个科室的雷达图对比.

        Args:
            dept_a: 科室A名称
            dept_b: 科室B名称
            labels: 指标标签
            values_a: 科室A指标值
            values_b: 科室B指标值
            output_path: 输出文件路径
        """
        # 归一化到0-1
        max_vals = [max(a, b) for a, b in zip(values_a, values_b)]
        values_a_norm = [a / m if m > 0 else 0 for a, m in zip(values_a, max_vals)]
        values_b_norm = [b / m if m > 0 else 0 for b, m in zip(values_b, max_vals)]

        # 雷达图
        angles = [n / float(len(labels)) * 2 * 3.14159 for n in range(len(labels))]
        angles += angles[:1]  # 闭合

        values_a_norm += values_a_norm[:1]
        values_b_norm += values_b_norm[:1]

        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
        ax.plot(angles, values_a_norm, "o-", linewidth=2, label=dept_a, color="#3498db")
        ax.fill(angles, values_a_norm, alpha=0.25, color="#3498db")
        ax.plot(angles, values_b_norm, "o-", linewidth=2, label=dept_b, color="#e74c3c")
        ax.fill(angles, values_b_norm, alpha=0.25, color="#e74c3c")

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels)
        ax.set_title(f"{dept_a} vs {dept_b} 对比")
        ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.0))

        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()


class PlotlyVisualizer:
    """Plotly交互式图表生成器."""

    def plot_interactive_heatmap(
        self,
        all_dept_reports: list[DepartmentReport],
        output_path: str,
    ) -> None:
        """交互式Plotly热力图.

        Args:
            all_dept_reports: 所有科室报告
            output_path: 输出文件路径
        """
        import plotly.graph_objects as go

        if not all_dept_reports:
            return

        depts = [r.dept_info.dept_name for r in all_dept_reports]
        kpi_names = ["CMI", "校准住院日", "药占比", "耗占比", "手术率", "例均费用"]

        # 归一化数据
        data = []
        for r in all_dept_reports:
            row = [
                min(r.cmi / 2.0, 1.0),
                min(r.calibrated_los / 30.0, 1.0),
                r.drug_ratio,
                r.material_ratio,
                r.surgery_rate,
                min(r.cost_per_case / 50000.0, 1.0),
            ]
            data.append(row)

        fig = go.Figure(
            data=go.Heatmap(
                z=data,
                x=kpi_names,
                y=depts,
                colorscale="RdYlGn",
                text=[[f"{v:.2f}" for v in row] for row in data],
                texttemplate="%{text}",
                textfont={"size": 10},
                hovertemplate="科室: %{y}<br>指标: %{x}<br>值: %{z:.2f}<extra></extra>",
            )
        )

        fig.update_layout(
            title="科室KPI热力图（可交互）",
            xaxis_title="KPI指标",
            yaxis_title="科室",
            height=max(400, len(depts) * 30),
        )

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(output_path, include_plotlyjs="cdn", full_html=True)

    def plot_cmi_distribution(
        self,
        all_cases: list[Case],
        output_path: str,
    ) -> None:
        """全院病例RW分布直方图.

        Args:
            all_cases: 全院病例列表
            output_path: 输出文件路径
        """
        import plotly.graph_objects as go

        if not all_cases:
            return

        rw_values = [case.rw for case in all_cases]
        dept_codes = [case.dept_code for case in all_cases]

        fig = go.Figure()
        fig.add_trace(
            go.Histogram(
                x=rw_values,
                nbinsx=30,
                name="病例数",
                marker_color="#3498db",
            )
        )

        fig.update_layout(
            title="全院病例RW（相对权重）分布",
            xaxis_title="RW权重",
            yaxis_title="病例数",
            showlegend=False,
        )

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(output_path, include_plotlyjs="cdn", full_html=True)

    def plot_anomaly_timeline(
        self,
        anomalies: list[Anomaly],
        output_path: str,
    ) -> None:
        """异常事件时间线.

        Args:
            anomalies: 异常列表
            output_path: 输出文件路径
        """
        import plotly.graph_objects as go

        if not anomalies:
            # 创建空图
            fig = go.Figure()
            fig.update_layout(title="暂无异常数据")
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            fig.write_html(output_path, include_plotlyjs="cdn", full_html=True)
            return

        # 按科室分组
        dept_anomalies = {}
        for a in anomalies:
            if a.dept_code not in dept_anomalies:
                dept_anomalies[a.dept_code] = []
            dept_anomalies[a.dept_code].append(a)

        fig = go.Figure()
        colors = {"ALERT": "red", "WARNING": "orange", "INFO": "blue"}

        for i, (dept, anoms) in enumerate(dept_anomalies.items()):
            for j, a in enumerate(anoms):
                fig.add_trace(
                    go.Scatter(
                        x=[j],
                        y=[i],
                        mode="markers+text",
                        marker=dict(size=20, color=colors.get(a.severity, "gray")),
                        text=a.severity,
                        textposition="middle center",
                        textfont=dict(size=8, color="white"),
                        name=f"{dept}: {a.anomaly_type}",
                        hovertemplate=f"科室: {dept}<br>类型: {a.anomaly_type}<br>严重程度: {a.severity}<br>消息: {a.message}<extra></extra>",
                    )
                )

        fig.update_layout(
            title="科室异常分布图",
            xaxis_title="异常序号",
            yaxis_title="科室",
            showlegend=True,
            height=max(300, len(dept_anomalies) * 40),
        )

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(output_path, include_plotlyjs="cdn", full_html=True)


__all__ = ["MatplotlibVisualizer", "PlotlyVisualizer"]
