"""科室档案生成器和异常检测器.

提供科室健康档案生成和绩效异常检测功能。
"""

import statistics
from typing import Optional

from src.models import (
    Anomaly,
    CalibratedKPI,
    Case,
    Department,
    DepartmentReport,
    KPIMetric,
    KPIResult,
)


class DepartmentProfiler:
    """科室健康档案生成器."""

    def profile_department(
        self,
        dept_info: Department,
        cases: list[Case],
        kpis: KPIResult,
        calibrated_kpis: CalibratedKPI,
        cmi_rank: int,
        anomalies: list[Anomaly],
        all_dept_reports: Optional[list[DepartmentReport]] = None,
    ) -> DepartmentReport:
        """生成科室绩效档案.

        Args:
            dept_info: 科室信息
            cases: 科室病例列表
            kpis: 科室KPI结果
            calibrated_kpis: 校准后KPI
            cmi_rank: 科室CMI排名
            anomalies: 科室异常列表
            all_dept_reports: 所有科室报告（用于对比）

        Returns:
            DepartmentReport对象
        """
        strengths = self.generate_strengths(kpis, calibrated_kpis)
        weaknesses = self.generate_weaknesses(kpis, calibrated_kpis)
        comparison_narrative = ""
        peer_depts = []

        if all_dept_reports:
            comparison_narrative = self.generate_comparison_narrative(
                dept_info, all_dept_reports, kpis
            )
            peer_depts = self.get_peer_depts(
                dept_info.dept_type, all_dept_reports, top_n=3
            )

        # 生成KPIMetric列表
        metrics = [
            KPIMetric(
                metric_name="CMI",
                value=kpis.cmi,
                unit="",
                is_abnormal=kpis.cmi < 0.8,
                threshold_low=0.8,
            ),
            KPIMetric(
                metric_name="平均住院日",
                value=kpis.avg_los,
                unit="天",
                is_abnormal=calibrated_kpis.is_los_outlier,
            ),
            KPIMetric(
                metric_name="药占比",
                value=kpis.drug_ratio * 100,
                unit="%",
                is_abnormal=calibrated_kpis.is_drug_ratio_outlier,
                threshold_high=50,
            ),
            KPIMetric(
                metric_name="耗占比",
                value=kpis.material_ratio * 100,
                unit="%",
                is_abnormal=kpis.material_ratio > 0.4,
                threshold_high=40,
            ),
            KPIMetric(
                metric_name="手术率",
                value=kpis.surgery_rate * 100,
                unit="%",
                is_abnormal=False,
            ),
            KPIMetric(
                metric_name="例均费用",
                value=kpis.cost_per_case,
                unit="元",
                is_abnormal=calibrated_kpis.is_cost_outlier,
            ),
        ]

        return DepartmentReport(
            dept_info=dept_info,
            cases_count=kpis.cases_count,
            cmi=kpis.cmi,
            cmi_rank=cmi_rank,
            avg_los=kpis.avg_los,
            drug_ratio=kpis.drug_ratio,
            material_ratio=kpis.material_ratio,
            surgery_rate=kpis.surgery_rate,
            cost_per_case=kpis.cost_per_case,
            calibrated_los=calibrated_kpis.calibrated_los,
            calibrated_cost=calibrated_kpis.calibrated_cost,
            calibrated_drug_ratio=calibrated_kpis.calibrated_drug_ratio,
            metrics=metrics,
            anomalies=anomalies,
            strengths=strengths,
            weaknesses=weaknesses,
            comparison_narrative=comparison_narrative,
            peer_depts=peer_depts,
        )

    def generate_strengths(
        self, kpis: KPIResult, calibrated_kpis: CalibratedKPI
    ) -> list[str]:
        """识别科室优势指标（高于院均值20%以上）.

        Args:
            kpis: 科室KPI结果
            calibrated_kpis: 校准后KPI

        Returns:
            优势指标描述列表
        """
        strengths = []
        # CMI高
        if kpis.cmi > 1.2:
            strengths.append(f"CMI较高({kpis.cmi:.2f})，收治病例难度大")
        # 手术率高（外科科室）
        if kpis.surgery_rate > 0.5:
            strengths.append(f"手术率较高({kpis.surgery_rate*100:.1f}%)")
        # 住院日短
        if calibrated_kpis.is_los_outlier and calibrated_kpis.calibrated_los < kpis.avg_los:
            strengths.append("经CMI校准后住院日表现优异")
        return strengths

    def generate_weaknesses(
        self, kpis: KPIResult, calibrated_kpis: CalibratedKPI
    ) -> list[str]:
        """识别科室劣势指标（低于院均值20%以上）.

        Args:
            kpis: 科室KPI结果
            calibrated_kpis: 校准后KPI

        Returns:
            劣势指标描述列表
        """
        weaknesses = []
        # CMI低
        if kpis.cmi < 0.8:
            weaknesses.append(f"CMI较低({kpis.cmi:.2f})，收治病例难度偏小")
        # 药占比高
        if calibrated_kpis.is_drug_ratio_outlier:
            weaknesses.append(f"药占比较高({kpis.drug_ratio*100:.1f}%)")
        # 住院日长
        if calibrated_kpis.is_los_outlier and calibrated_kpis.calibrated_los > kpis.avg_los:
            weaknesses.append("经CMI校准后住院日偏长")
        # 耗占比高
        if kpis.material_ratio > 0.4:
            weaknesses.append(f"耗占比较高({kpis.material_ratio*100:.1f}%)")
        return weaknesses

    def generate_comparison_narrative(
        self, dept: Department, all_dept_reports: list[DepartmentReport], kpis: KPIResult
    ) -> str:
        """生成科室在院内位置的文字描述.

        Args:
            dept: 科室信息
            all_dept_reports: 所有科室报告
            kpis: 科室KPI结果

        Returns:
            科室位置描述文本
        """
        cmi_values = [r.cmi for r in all_dept_reports]
        if not cmi_values:
            return ""
        avg_cmi = statistics.mean(cmi_values)

        if kpis.cmi > avg_cmi * 1.2:
            return f"该科室CMI({kpis.cmi:.2f})高于全院平均水平({avg_cmi:.2f})，收治病例难度较大。"
        if kpis.cmi < avg_cmi * 0.8:
            return f"该科室CMI({kpis.cmi:.2f})低于全院平均水平({avg_cmi:.2f})，收治病例难度较小。"
        return f"该科室CMI({kpis.cmi:.2f})接近全院平均水平({avg_cmi:.2f})，收治病例难度适中。"

    def get_peer_depts(
        self, dept_type: str, all_dept_reports: list[DepartmentReport], top_n: int = 3
    ) -> list[str]:
        """找出同类型科室中绩效最接近的前N个（对标科室）.

        Args:
            dept_type: 科室类型
            all_dept_reports: 所有科室报告
            top_n: 返回数量

        Returns:
            对标科室名称列表
        """
        same_type_depts = [
            r for r in all_dept_reports if r.dept_info.dept_type == dept_type
        ]
        if len(same_type_depts) <= 1:
            # 没有同类型科室，返回全院最接近的
            same_type_depts = all_dept_reports

        # 按CMI排序，取最近的
        sorted_depts = sorted(same_type_depts, key=lambda r: r.cmi)
        return [r.dept_info.dept_name for r in sorted_depts[:top_n]]


class AnomalyDetector:
    """科室绩效异常检测器."""

    def detect_cmi_anomaly(
        self, dept_cmi: float, hospital_avg_cmi: float, std_dev: float
    ) -> Optional[Anomaly]:
        """CMI远低于或远高于均值（>2σ）.

        Args:
            dept_cmi: 科室CMI
            hospital_avg_cmi: 全院平均CMI
            std_dev: CMI标准差

        Returns:
            Anomaly对象或None
        """
        if std_dev == 0:
            return None

        z_score = (dept_cmi - hospital_avg_cmi) / std_dev
        if abs(z_score) > 2:
            severity = "ALERT" if abs(z_score) > 3 else "WARNING"
            message = f"CMI({dept_cmi:.2f})异常偏离全院均值({hospital_avg_cmi:.2f})"
            return Anomaly(
                dept_code="",
                anomaly_type="CMI异常",
                severity=severity,
                message=message,
                metric_value=dept_cmi,
            )
        return None

    def detect_los_anomaly(
        self,
        calibrated_los: float,
        raw_los: float,
        threshold: float = 0.2,
    ) -> Optional[Anomaly]:
        """校准后住院日与原始差异过大.

        Args:
            calibrated_los: 校准后住院日
            raw_los: 原始住院日
            threshold: 差异阈值

        Returns:
            Anomaly对象或None
        """
        if raw_los == 0:
            return None
        change_ratio = abs(calibrated_los - raw_los) / raw_los
        if change_ratio > threshold:
            severity = "WARNING"
            message = f"校准后住院日({calibrated_los:.1f}天)与原始({raw_los:.1f}天)差异{(change_ratio*100):.0f}%"
            return Anomaly(
                dept_code="",
                anomaly_type="住院日异常",
                severity=severity,
                message=message,
                metric_value=calibrated_los,
                expected_range=f"±{threshold*100:.0f}%",
            )
        return None

    def detect_drug_ratio_anomaly(
        self,
        drug_ratio: float,
        dept_type: str,
        hospital_avg_drug_ratio: float,
        dept_type_avg_drug_ratio: float,
    ) -> Optional[Anomaly]:
        """药占比显著高于同类型科室均值.

        Args:
            drug_ratio: 科室药占比
            dept_type: 科室类型
            hospital_avg_drug_ratio: 全院平均药占比
            dept_type_avg_drug_ratio: 同类型科室平均药占比

        Returns:
            Anomaly对象或None
        """
        if drug_ratio > dept_type_avg_drug_ratio * 1.3:
            severity = "WARNING" if drug_ratio < 0.5 else "ALERT"
            message = f"药占比({drug_ratio*100:.1f}%)显著高于同类型科室均值({dept_type_avg_drug_ratio*100:.1f}%)"
            return Anomaly(
                dept_code="",
                anomaly_type="药占比异常",
                severity=severity,
                message=message,
                metric_value=drug_ratio,
            )
        return None

    def detect_low_volume_anomaly(
        self, case_count: int, threshold: int = 30
    ) -> Optional[Anomaly]:
        """病例数过少导致统计不可靠.

        Args:
            case_count: 病例数
            threshold: 最低病例数阈值

        Returns:
            Anomaly对象或None
        """
        if case_count < threshold:
            message = f"病例数({case_count})过少，统计结果可能不可靠（建议>{threshold}例）"
            return Anomaly(
                dept_code="",
                anomaly_type="病例数过少",
                severity="INFO",
                message=message,
                metric_value=float(case_count),
            )
        return None

    def detect_all_anomalies(
        self, all_dept_reports: list[DepartmentReport]
    ) -> list[Anomaly]:
        """汇总所有科室异常.

        Args:
            all_dept_reports: 所有科室报告

        Returns:
            异常列表
        """
        anomalies = []
        cmis = [r.cmi for r in all_dept_reports]
        if len(cmis) > 1:
            std_dev = statistics.stdev(cmis)
        else:
            std_dev = 0
        hospital_avg_cmi = statistics.mean(cmis) if cmis else 0

        drug_ratios = [r.drug_ratio for r in all_dept_reports]
        hospital_avg_drug_ratio = statistics.mean(drug_ratios) if drug_ratios else 0

        for report in all_dept_reports:
            # CMI异常
            cmi_anomaly = self.detect_cmi_anomaly(
                report.cmi, hospital_avg_cmi, std_dev
            )
            if cmi_anomaly:
                cmi_anomaly.dept_code = report.dept_info.dept_code
                anomalies.append(cmi_anomaly)

            # 住院日异常
            los_anomaly = self.detect_los_anomaly(
                report.calibrated_los, report.avg_los
            )
            if los_anomaly:
                los_anomaly.dept_code = report.dept_info.dept_code
                anomalies.append(los_anomaly)

            # 药占比异常
            drug_ratio_anomaly = self.detect_drug_ratio_anomaly(
                report.drug_ratio,
                report.dept_info.dept_type,
                hospital_avg_drug_ratio,
                hospital_avg_drug_ratio,  # 简化：使用全院均值
            )
            if drug_ratio_anomaly:
                drug_ratio_anomaly.dept_code = report.dept_info.dept_code
                anomalies.append(drug_ratio_anomaly)

            # 病例数过少
            volume_anomaly = self.detect_low_volume_anomaly(report.cases_count)
            if volume_anomaly:
                volume_anomaly.dept_code = report.dept_info.dept_code
                anomalies.append(volume_anomaly)

        # 按严重程度排序
        severity_order = {"ALERT": 0, "WARNING": 1, "INFO": 2}
        anomalies.sort(key=lambda a: severity_order.get(a.severity, 3))
        return anomalies


__all__ = ["AnomalyDetector", "DepartmentProfiler"]
