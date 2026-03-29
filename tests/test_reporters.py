"""测试 MarkdownReporter 和 HTMLReporter 的输出格式."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import Department, DepartmentReport, Anomaly
from src.reporters import MarkdownReporter, HTMLReporter


def make_dept_report() -> DepartmentReport:
    """创建测试用 DepartmentReport."""
    dept = Department(dept_code="D001", dept_name="心内科", dept_type="内科")
    return DepartmentReport(
        dept_info=dept,
        cases_count=50,
        cmi=1.8,
        cmi_rank=2,
        avg_los=10.5,
        drug_ratio=0.35,
        material_ratio=0.15,
        surgery_rate=0.1,
        cost_per_case=18000.0,
        calibrated_los=8.5,
        calibrated_cost=15000.0,
        calibrated_drug_ratio=0.33,
        metrics=[],
        anomalies=[],
        strengths=["CMI较高(1.80)，收治病例难度大"],
        weaknesses=["药占比较高(35.0%)"],
        comparison_narrative="该科室CMI(1.80)高于全院平均水平(1.50)，收治病例难度较大。",
        peer_depts=["呼吸科", "消化科", "神经内科"],
    )


class TestMarkdownReporter:
    """MarkdownReporter 测试."""

    def test_generate_header(self):
        """生成报告头部."""
        reporter = MarkdownReporter(hospital_name="测试医院")
        header = reporter.generate_header("2024-01-01", "2024年1月")
        assert "测试医院" in header
        assert "2024-01-01" in header
        assert "2024年1月" in header

    def test_generate_executive_summary(self):
        """生成全院摘要."""
        reporter = MarkdownReporter()
        report = make_dept_report()
        summary = reporter.generate_executive_summary([report], hospital_cmi=1.8)
        assert "全院CMI" in summary
        assert "总病例数" in summary

    def test_generate_kpi_matrix_table(self):
        """生成 KPI 矩阵表."""
        reporter = MarkdownReporter()
        report = make_dept_report()
        table = reporter.generate_kpi_matrix_table([report])
        assert "心内科" in table
        assert "CMI" in table

    def test_generate_dept_section(self):
        """生成科室详细档案."""
        reporter = MarkdownReporter()
        report = make_dept_report()
        section = reporter.generate_dept_section(report)
        assert "心内科" in section
        assert "CMI" in section
        assert "优势指标" in section

    def test_generate_anomaly_summary_empty(self):
        """空异常列表."""
        reporter = MarkdownReporter()
        summary = reporter.generate_anomaly_summary([])
        assert "暂无异常" in summary

    def test_generate_anomaly_summary_with_anomalies(self):
        """有异常时分组显示."""
        reporter = MarkdownReporter()
        anomalies = [
            Anomaly(dept_code="D001", anomaly_type="CMI异常", severity="WARNING",
                    message="CMI偏高"),
        ]
        summary = reporter.generate_anomaly_summary(anomalies)
        assert "WARNING" in summary or "CMI异常" in summary

    def test_write_report(self):
        """写入 Markdown 文件."""
        reporter = MarkdownReporter()
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.md"
            reporter.write_report("# Test Report\n", str(output_path))
            assert output_path.exists()
            content = output_path.read_text(encoding="utf-8")
            assert "Test Report" in content


class TestHTMLReporter:
    """HTMLReporter 测试."""

    def test_render_kpi_matrix_table(self):
        """渲染 KPI 矩阵表格."""
        reporter = HTMLReporter()
        report = make_dept_report()
        html = reporter.render_kpi_matrix_table([report])
        assert "心内科" in html

    def test_render_dept_cards(self):
        """渲染科室卡片."""
        reporter = HTMLReporter()
        report = make_dept_report()
        html = reporter.render_dept_cards([report])
        assert "心内科" in html
        assert "list-group-item-success" in html  # 优势指标

    def test_render_anomaly_alerts_empty(self):
        """空异常列表."""
        reporter = HTMLReporter()
        html = reporter.render_anomaly_alerts([])
        assert "暂无异常" in html or "alert-success" in html

    def test_render_footer(self):
        """渲染页脚."""
        reporter = HTMLReporter()
        footer = reporter.render_footer("CMI Tower", "2024-01-01")
        assert "CMI Tower" in footer
        assert "2024-01-01" in footer

    def test_write_report(self):
        """写入 HTML 文件."""
        reporter = HTMLReporter()
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_report.html"
            reporter.write_report("<html><body>Test</body></html>", str(output_path))
            assert output_path.exists()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
