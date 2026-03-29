"""测试 DepartmentProfiler 和 AnomalyDetector 的功能."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import Case, Department, KPIResult, CalibratedKPI, DepartmentReport, Anomaly
from src.analyzers import DepartmentProfiler, AnomalyDetector


def make_dept(code="D001", name="测试科室", dtype="内科") -> Department:
    return Department(dept_code=code, dept_name=name, dept_type=dtype)


def make_kpi_result(dept_code="D001", cases_count=50, cmi=1.5, avg_los=10.0,
                    drug_ratio=0.35, material_ratio=0.15, surgery_rate=0.1,
                    cost_per_case=10000.0) -> KPIResult:
    return KPIResult(
        dept_code=dept_code, cases_count=cases_count, cmi=cmi,
        avg_los=avg_los, drug_ratio=drug_ratio, material_ratio=material_ratio,
        surgery_rate=surgery_rate, cost_per_case=cost_per_case,
        raw_avg_los=avg_los, raw_cost_per_case=cost_per_case,
    )


def make_calibrated(dept_code="D001", calibrated_los=10.0, calibrated_cost=10000.0,
                    calibrated_drug_ratio=0.35, is_los_outlier=False,
                    is_cost_outlier=False, is_drug_ratio_outlier=False) -> CalibratedKPI:
    return CalibratedKPI(
        dept_code=dept_code, calibrated_los=calibrated_los,
        calibrated_cost=calibrated_cost, calibrated_drug_ratio=calibrated_drug_ratio,
        is_los_outlier=is_los_outlier, is_cost_outlier=is_cost_outlier,
        is_drug_ratio_outlier=is_drug_ratio_outlier,
    )


class TestDepartmentProfiler:
    """DepartmentProfiler 测试."""

    def test_profile_department(self):
        """生成科室档案."""
        profiler = DepartmentProfiler()
        dept = make_dept()
        kpi = make_kpi_result(cmi=2.0)
        calibrated = make_calibrated(calibrated_los=8.0)
        report = profiler.profile_department(
            dept, [], kpi, calibrated, cmi_rank=1, anomalies=[]
        )
        assert report.dept_info.dept_code == "D001"
        assert report.cmi == 2.0
        assert report.cmi_rank == 1
        assert len(report.metrics) > 0

    def test_generate_strengths_high_cmi(self):
        """CMI 高的科室应识别为优势."""
        profiler = DepartmentProfiler()
        kpi = make_kpi_result(cmi=2.0)
        calibrated = make_calibrated()
        strengths = profiler.generate_strengths(kpi, calibrated)
        assert any("CMI较高" in s for s in strengths)

    def test_generate_strengths_high_surgery_rate(self):
        """高手术率应识别为优势."""
        profiler = DepartmentProfiler()
        kpi = make_kpi_result(surgery_rate=0.7)
        calibrated = make_calibrated()
        strengths = profiler.generate_strengths(kpi, calibrated)
        assert any("手术率" in s for s in strengths)

    def test_generate_weaknesses_low_cmi(self):
        """CMI 低的科室应识别为劣势."""
        profiler = DepartmentProfiler()
        kpi = make_kpi_result(cmi=0.5)
        calibrated = make_calibrated()
        weaknesses = profiler.generate_weaknesses(kpi, calibrated)
        assert any("CMI较低" in w for w in weaknesses)

    def test_get_peer_depts(self):
        """同类型科室对标."""
        profiler = DepartmentProfiler()
        depts = [
            DepartmentReport(
                dept_info=make_dept("D001", "心内科", "内科"),
                cases_count=50, cmi=1.5, cmi_rank=1, avg_los=10.0,
                drug_ratio=0.35, material_ratio=0.15, surgery_rate=0.1,
                cost_per_case=10000.0, calibrated_los=10.0,
                calibrated_cost=10000.0, calibrated_drug_ratio=0.35,
            ),
            DepartmentReport(
                dept_info=make_dept("D002", "呼吸科", "内科"),
                cases_count=40, cmi=1.2, cmi_rank=2, avg_los=12.0,
                drug_ratio=0.40, material_ratio=0.12, surgery_rate=0.05,
                cost_per_case=8000.0, calibrated_los=12.0,
                calibrated_cost=8000.0, calibrated_drug_ratio=0.40,
            ),
            DepartmentReport(
                dept_info=make_dept("D003", "骨科", "外科"),
                cases_count=60, cmi=2.0, cmi_rank=1, avg_los=14.0,
                drug_ratio=0.22, material_ratio=0.28, surgery_rate=0.85,
                cost_per_case=25000.0, calibrated_los=14.0,
                calibrated_cost=25000.0, calibrated_drug_ratio=0.22,
            ),
        ]
        peer = profiler.get_peer_depts("内科", depts, top_n=3)
        # 应返回同类型（内科）的科室
        assert "心内科" in peer or "呼吸科" in peer


class TestAnomalyDetector:
    """AnomalyDetector 测试."""

    def test_detect_cmi_anomaly_high(self):
        """CMI 远高于均值应触发 ALERT."""
        detector = AnomalyDetector()
        # CMI=5.0, 院均=1.0, 标准差=0.5 -> z=8 -> ALERT
        anomaly = detector.detect_cmi_anomaly(5.0, 1.0, 0.5)
        assert anomaly is not None
        assert anomaly.severity == "ALERT"

    def test_detect_cmi_anomaly_normal(self):
        """CMI 在正常范围不触发."""
        detector = AnomalyDetector()
        anomaly = detector.detect_cmi_anomaly(1.2, 1.0, 0.5)
        assert anomaly is None

    def test_detect_los_anomaly(self):
        """校准后住院日与原始差异过大应触发."""
        detector = AnomalyDetector()
        anomaly = detector.detect_los_anomaly(15.0, 10.0, threshold=0.2)
        assert anomaly is not None
        assert anomaly.anomaly_type == "住院日异常"

    def test_detect_los_anomaly_small_diff(self):
        """差异小不触发."""
        detector = AnomalyDetector()
        anomaly = detector.detect_los_anomaly(11.0, 10.0, threshold=0.2)
        assert anomaly is None

    def test_detect_drug_ratio_anomaly(self):
        """药占比显著高于同类型科室均值."""
        detector = AnomalyDetector()
        anomaly = detector.detect_drug_ratio_anomaly(0.60, "内科", 0.35, 0.35)
        assert anomaly is not None
        assert anomaly.anomaly_type == "药占比异常"

    def test_detect_low_volume_anomaly(self):
        """病例数过少应触发 INFO."""
        detector = AnomalyDetector()
        anomaly = detector.detect_low_volume_anomaly(20, threshold=30)
        assert anomaly is not None
        assert anomaly.severity == "INFO"

    def test_detect_low_volume_anomaly_normal(self):
        """病例数正常不触发."""
        detector = AnomalyDetector()
        anomaly = detector.detect_low_volume_anomaly(100, threshold=30)
        assert anomaly is None

    def test_detect_all_anomalies(self):
        """汇总所有科室异常."""
        detector = AnomalyDetector()
        reports = [
            DepartmentReport(
                dept_info=make_dept("D001", "ICU", "ICU"),
                cases_count=20, cmi=4.0, cmi_rank=1, avg_los=20.0,
                drug_ratio=0.50, material_ratio=0.20, surgery_rate=0.4,
                cost_per_case=50000.0, calibrated_los=8.0,
                calibrated_cost=15000.0, calibrated_drug_ratio=0.45,
            ),
        ]
        anomalies = detector.detect_all_anomalies(reports)
        assert len(anomalies) > 0


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
