"""测试 CMIEngine、KPIEngine、KPICalibrator 的计算正确性."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import Case
from src.engines import CMIEngine, KPIEngine, KPICalibrator


def make_case(rw: float, los: int, cost: float, drug_cost: float = 0, material_cost: float = 0, surgery_flag: bool = False) -> Case:
    """创建测试用 Case 对象."""
    return Case(
        case_id="TEST001",
        dept_code="D001",
        drg_code="DRG001",
        rw=rw,
        age=50,
        gender="M",
        los=los,
        cost=cost,
        drug_cost=drug_cost,
        material_cost=material_cost,
        surgery_flag=surgery_flag,
    )


class TestCMIEngine:
    """CMIEngine 测试."""

    def test_calculate_dept_cmi_single_case(self):
        """单个病例的 CMI 即为其 RW."""
        engine = CMIEngine()
        cases = [make_case(rw=1.5, los=10, cost=10000)]
        assert engine.calculate_dept_cmi(cases) == 1.5

    def test_calculate_dept_cmi_multiple_cases(self):
        """多个病例的 CMI = Σ(RW) / 病例数."""
        engine = CMIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=5000),
            make_case(rw=2.0, los=10, cost=10000),
            make_case(rw=3.0, los=15, cost=15000),
        ]
        # CMI = (1.0 + 2.0 + 3.0) / 3 = 2.0
        assert abs(engine.calculate_dept_cmi(cases) - 2.0) < 0.001

    def test_calculate_dept_cmi_empty(self):
        """空列表返回 0."""
        engine = CMIEngine()
        assert engine.calculate_dept_cmi([]) == 0.0

    def test_calculate_all_cmis(self):
        """批量计算所有科室 CMI."""
        engine = CMIEngine()
        dept_cases = {
            "D001": [make_case(rw=1.0, los=5, cost=5000), make_case(rw=2.0, los=10, cost=10000)],
            "D002": [make_case(rw=3.0, los=15, cost=15000)],
        }
        cmis = engine.calculate_all_cmis(dept_cases)
        assert abs(cmis["D001"] - 1.5) < 0.001
        assert abs(cmis["D002"] - 3.0) < 0.001

    def test_get_hospital_cmi(self):
        """全院 CMI = Σ(所有病例RW) / 总病例数."""
        engine = CMIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=5000),
            make_case(rw=2.0, los=10, cost=10000),
            make_case(rw=3.0, los=15, cost=15000),
        ]
        assert abs(engine.get_hospital_cmi(cases) - 2.0) < 0.001

    def test_get_cmi_rank(self):
        """CMI 排名（1 为最高）."""
        engine = CMIEngine()
        dept_cmis = {"D001": 1.5, "D002": 3.0, "D003": 2.0}
        ranks = engine.get_cmi_rank(dept_cmis)
        assert ranks["D002"] == 1  # D002 CMI 最高
        assert ranks["D003"] == 2  # D003 CMI 第二
        assert ranks["D001"] == 3  # D001 CMI 最低


class TestKPIEngine:
    """KPIEngine 测试."""

    def test_calculate_avg_los(self):
        """平均住院日计算."""
        engine = KPIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=5000),
            make_case(rw=1.0, los=10, cost=5000),
            make_case(rw=1.0, los=15, cost=5000),
        ]
        assert abs(engine.calculate_avg_los(cases) - 10.0) < 0.001

    def test_calculate_drug_ratio(self):
        """药占比计算."""
        engine = KPIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=1000, drug_cost=300),
            make_case(rw=1.0, los=5, cost=2000, drug_cost=800),
        ]
        # 药占比 = (300 + 800) / (1000 + 2000) = 1100 / 3000
        assert abs(engine.calculate_drug_ratio(cases) - 1100 / 3000) < 0.001

    def test_calculate_material_ratio(self):
        """耗占比计算."""
        engine = KPIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=1000, material_cost=200),
            make_case(rw=1.0, los=5, cost=2000, material_cost=400),
        ]
        # 耗占比 = (200 + 400) / (1000 + 2000) = 600 / 3000
        assert abs(engine.calculate_material_ratio(cases) - 600 / 3000) < 0.001

    def test_calculate_surgery_rate(self):
        """手术率计算."""
        engine = KPIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=5000, surgery_flag=True),
            make_case(rw=1.0, los=5, cost=5000, surgery_flag=True),
            make_case(rw=1.0, los=5, cost=5000, surgery_flag=False),
            make_case(rw=1.0, los=5, cost=5000, surgery_flag=False),
        ]
        assert abs(engine.calculate_surgery_rate(cases) - 0.5) < 0.001

    def test_calculate_cost_per_case(self):
        """例均费用计算."""
        engine = KPIEngine()
        cases = [
            make_case(rw=1.0, los=5, cost=5000),
            make_case(rw=1.0, los=5, cost=10000),
        ]
        assert abs(engine.calculate_cost_per_case(cases) - 7500) < 0.001

    def test_calculate_all_kpis(self):
        """批量计算所有 KPI."""
        engine = KPIEngine()
        dept_cases = {
            "D001": [make_case(rw=1.0, los=10, cost=10000, drug_cost=3000, material_cost=1000, surgery_flag=True)],
        }
        results = engine.calculate_all_kpis(dept_cases)
        assert "D001" in results
        assert results["D001"].cases_count == 1


class TestKPICalibrator:
    """KPICalibrator 测试."""

    def test_calibrate_los_cmi_above_avg(self):
        """高 CMI 科室：调整后住院日应缩短."""
        calibrator = KPICalibrator()
        # 科室 CMI=2.0, 原始 LOS=10, 院均 CMI=1.0
        # 调整后 = 10 * (1.0 / 2.0) = 5
        calibrated = calibrator.calibrate_los(2.0, 10.0, 1.0)
        assert abs(calibrated - 5.0) < 0.001

    def test_calibrate_los_cmi_below_avg(self):
        """低 CMI 科室：调整后住院日应延长."""
        calibrator = KPICalibrator()
        # 科室 CMI=0.5, 原始 LOS=10, 院均 CMI=1.0
        # 调整后 = 10 * (1.0 / 0.5) = 20
        calibrated = calibrator.calibrate_los(0.5, 10.0, 1.0)
        assert abs(calibrated - 20.0) < 0.001

    def test_calibrate_los_cmi_equal_avg(self):
        """CMI=院均值时：调整后不变."""
        calibrator = KPICalibrator()
        calibrated = calibrator.calibrate_los(1.0, 10.0, 1.0)
        assert abs(calibrated - 10.0) < 0.001

    def test_calibrate_los_disabled(self):
        """禁用校准时：返回原始值."""
        calibrator = KPICalibrator(cmi_adjustment_enabled=False)
        calibrated = calibrator.calibrate_los(2.0, 10.0, 1.0)
        assert abs(calibrated - 10.0) < 0.001

    def test_calibrate_cost(self):
        """费用校准."""
        calibrator = KPICalibrator()
        # 科室 CMI=2.0, 原始费用=20000, 院均 CMI=1.0
        # 调整后 = 20000 * (1.0 / 2.0) = 10000
        calibrated = calibrator.calibrate_cost(2.0, 20000.0, 1.0)
        assert abs(calibrated - 10000.0) < 0.001

    def test_calibrate_drug_ratio(self):
        """药占比校准（调整系数限制在 0.8-1.2 之间）."""
        calibrator = KPICalibrator()
        # 科室 CMI=2.0, 原始药占比=0.4, 院均 CMI=1.0
        # 调整系数 = 0.8 + 0.2 * (1.0 / 2.0) = 0.9
        calibrated = calibrator.calibrate_drug_ratio(2.0, 0.4, 1.0)
        assert 0 < calibrated < 1.0

    def test_detect_outliers_small_change(self):
        """变化小时：不是异常."""
        calibrator = KPICalibrator()
        is_outlier, _ = calibrator.detect_outliers(11.0, 10.0, 0.2)
        assert is_outlier is False

    def test_detect_outliers_large_change(self):
        """变化大时：是异常."""
        calibrator = KPICalibrator()
        is_outlier, _ = calibrator.detect_outliers(15.0, 10.0, 0.2)
        assert is_outlier is True


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
