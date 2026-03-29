"""CMI计算引擎和KPI计算引擎.

提供CMI计算、KPI计算和KPI校准功能。
"""

from src.models import CalibratedKPI, Case, KPIResult


class CMIEngine:
    """CMI计算引擎."""

    def calculate_dept_cmi(self, cases: list[Case]) -> float:
        """计算科室CMI.

        科室CMI = Σ(病例RW) / 科室总病例数

        Args:
            cases: 科室病例列表

        Returns:
            科室CMI值
        """
        if not cases:
            return 0.0
        total_rw = sum(case.rw for case in cases)
        return total_rw / len(cases)

    def calculate_all_cmis(
        self, dept_cases_dict: dict[str, list[Case]]
    ) -> dict[str, float]:
        """批量计算所有科室CMI.

        Args:
            dept_cases_dict: 科室代码到病例列表的字典

        Returns:
            科室代码到CMI值的字典
        """
        return {
            dept_code: self.calculate_dept_cmi(cases)
            for dept_code, cases in dept_cases_dict.items()
        }

    def get_hospital_cmi(self, all_cases: list[Case]) -> float:
        """计算全院CMI.

        Args:
            all_cases: 全院病例列表

        Returns:
            全院CMI值
        """
        return self.calculate_dept_cmi(all_cases)

    def get_cmi_rank(self, dept_cmis: dict[str, float]) -> dict[str, int]:
        """返回科室CMI排名.

        Args:
            dept_cmis: 科室代码到CMI值的字典

        Returns:
            科室代码到排名的字典（1为最高）
        """
        sorted_depts = sorted(dept_cmis.items(), key=lambda x: x[1], reverse=True)
        return {dept_code: rank + 1 for rank, (dept_code, _) in enumerate(sorted_depts)}


class KPIEngine:
    """KPI计算引擎."""

    def calculate_avg_los(self, cases: list[Case]) -> float:
        """计算科室平均住院日.

        Args:
            cases: 科室病例列表

        Returns:
            平均住院日
        """
        if not cases:
            return 0.0
        return sum(case.los for case in cases) / len(cases)

    def calculate_drug_ratio(self, cases: list[Case]) -> float:
        """计算科室药占比.

        科室药占比 = 科室药品总费用 / 科室总费用

        Args:
            cases: 科室病例列表

        Returns:
            药占比（0-1之间的比例值）
        """
        if not cases:
            return 0.0
        total_cost = sum(case.cost for case in cases)
        if total_cost == 0:
            return 0.0
        total_drug_cost = sum(case.drug_cost for case in cases)
        return total_drug_cost / total_cost

    def calculate_material_ratio(self, cases: list[Case]) -> float:
        """计算科室耗占比.

        科室耗占比 = 耗材总费用 / 科室总费用

        Args:
            cases: 科室病例列表

        Returns:
            耗占比（0-1之间的比例值）
        """
        if not cases:
            return 0.0
        total_cost = sum(case.cost for case in cases)
        if total_cost == 0:
            return 0.0
        total_material_cost = sum(case.material_cost for case in cases)
        return total_material_cost / total_cost

    def calculate_surgery_rate(self, cases: list[Case]) -> float:
        """计算科室手术率.

        科室手术率 = 有手术标志病例数 / 总病例数

        Args:
            cases: 科室病例列表

        Returns:
            手术率（0-1之间的比例值）
        """
        if not cases:
            return 0.0
        surgery_count = sum(1 for case in cases if case.surgery_flag)
        return surgery_count / len(cases)

    def calculate_cost_per_case(self, cases: list[Case]) -> float:
        """计算科室例均费用.

        Args:
            cases: 科室病例列表

        Returns:
            例均费用
        """
        if not cases:
            return 0.0
        return sum(case.cost for case in cases) / len(cases)

    def calculate_all_kpis(self, dept_cases_dict: dict[str, list[Case]]) -> dict[str, KPIResult]:
        """批量计算所有科室KPI.

        Args:
            dept_cases_dict: 科室代码到病例列表的字典

        Returns:
            科室代码到KPIResult的字典
        """
        cmi_engine = CMIEngine()
        results = {}
        for dept_code, cases in dept_cases_dict.items():
            results[dept_code] = KPIResult(
                dept_code=dept_code,
                cases_count=len(cases),
                cmi=cmi_engine.calculate_dept_cmi(cases),
                avg_los=self.calculate_avg_los(cases),
                drug_ratio=self.calculate_drug_ratio(cases),
                material_ratio=self.calculate_material_ratio(cases),
                surgery_rate=self.calculate_surgery_rate(cases),
                cost_per_case=self.calculate_cost_per_case(cases),
                raw_avg_los=self.calculate_avg_los(cases),
                raw_cost_per_case=self.calculate_cost_per_case(cases),
            )
        return results


class KPICalibrator:
    """KPI校准引擎."""

    def __init__(self, cmi_adjustment_enabled: bool = True):
        """初始化校准引擎.

        Args:
            cmi_adjustment_enabled: 是否启用CMI校准
        """
        self.cmi_adjustment_enabled = cmi_adjustment_enabled

    def calibrate_los(
        self, dept_cmi: float, raw_los: float, hospital_avg_cmi: float
    ) -> float:
        """CMI调整后住院日.

        调整后住院日 = 原始住院日 × (院平均CMI / 科室CMI)

        Args:
            dept_cmi: 科室CMI
            raw_los: 原始平均住院日
            hospital_avg_cmi: 全院平均CMI

        Returns:
            校准后住院日
        """
        if not self.cmi_adjustment_enabled or dept_cmi == 0:
            return raw_los
        return raw_los * (hospital_avg_cmi / dept_cmi)

    def calibrate_cost(
        self, dept_cmi: float, raw_cost: float, hospital_avg_cmi: float
    ) -> float:
        """CMI调整后例均费用.

        调整后例均费用 = 原始例均费用 × (院平均CMI / 科室CMI)

        Args:
            dept_cmi: 科室CMI
            raw_cost: 原始例均费用
            hospital_avg_cmi: 全院平均CMI

        Returns:
            校准后例均费用
        """
        if not self.cmi_adjustment_enabled or dept_cmi == 0:
            return raw_cost
        return raw_cost * (hospital_avg_cmi / dept_cmi)

    def calibrate_drug_ratio(
        self,
        dept_cmi: float,
        raw_ratio: float,
        hospital_avg_cmi: float,
    ) -> float:
        """CMI调整后药占比.

        调整思路：高CMI科室的药占比基准应更低（疑难病例用药更精准），
        低CMI科室的药占比基准可以略高。

        Args:
            dept_cmi: 科室CMI
            raw_ratio: 原始药占比
            hospital_avg_cmi: 全院平均CMI

        Returns:
            校准后药占比
        """
        if not self.cmi_adjustment_enabled or dept_cmi == 0:
            return raw_ratio
        # 调整系数：科室CMI与院均CMI的比值
        adjustment_factor = hospital_avg_cmi / dept_cmi
        # 药占比较为敏感，限制调整幅度
        adjustment_factor = 0.8 + 0.2 * adjustment_factor
        calibrated = raw_ratio * adjustment_factor
        # 药占比不能超过1
        return min(calibrated, 1.0)

    def get_calibrated_matrix(
        self,
        all_dept_kpis: dict[str, KPIResult],
        all_dept_cmis: dict[str, float],
        hospital_avg_cmi: float,
    ) -> dict[str, CalibratedKPI]:
        """生成校准后的KPI矩阵.

        Args:
            all_dept_kpis: 所有科室的KPI结果
            all_dept_cmis: 所有科室的CMI
            hospital_avg_cmi: 全院平均CMI

        Returns:
            科室代码到CalibratedKPI的字典
        """
        calibrated_matrix = {}
        for dept_code, kpi in all_dept_kpis.items():
            dept_cmi = all_dept_cmis.get(dept_code, 1.0)
            calibrated_los = self.calibrate_los(dept_cmi, kpi.avg_los, hospital_avg_cmi)
            calibrated_cost = self.calibrate_cost(dept_cmi, kpi.cost_per_case, hospital_avg_cmi)
            calibrated_drug_ratio = self.calibrate_drug_ratio(
                dept_cmi, kpi.drug_ratio, hospital_avg_cmi
            )

            is_los_outlier, _ = self.detect_outliers(calibrated_los, kpi.avg_los, 0.2)
            is_cost_outlier, _ = self.detect_outliers(calibrated_cost, kpi.cost_per_case, 0.25)
            is_drug_ratio_outlier, _ = self.detect_outliers(
                calibrated_drug_ratio, kpi.drug_ratio, 0.15
            )

            calibrated_matrix[dept_code] = CalibratedKPI(
                dept_code=dept_code,
                calibrated_los=calibrated_los,
                calibrated_cost=calibrated_cost,
                calibrated_drug_ratio=calibrated_drug_ratio,
                is_los_outlier=is_los_outlier,
                is_cost_outlier=is_cost_outlier,
                is_drug_ratio_outlier=is_drug_ratio_outlier,
            )
        return calibrated_matrix

    def detect_outliers(
        self, calibrated_value: float, raw_value: float, threshold: float
    ) -> tuple[bool, str]:
        """判断某科室某KPI是否异常（超出校准置信区间）.

        Args:
            calibrated_value: 校准后的值
            raw_value: 原始值
            threshold: 阈值（百分比）

        Returns:
            (是否异常, 预期范围描述)
        """
        if raw_value == 0:
            return False, "0"
        change_ratio = abs(calibrated_value - raw_value) / raw_value
        is_outlier = change_ratio > threshold
        expected_range = f"±{threshold*100:.0f}%"
        return is_outlier, expected_range


__all__ = ["CMIEngine", "KPICalibrator", "KPIEngine"]
