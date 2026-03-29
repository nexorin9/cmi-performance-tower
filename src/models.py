"""数据模型定义.

定义科室、病例、DRG分组、KPI指标等数据模型（dataclass）。
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Case:
    """病例数据模型."""

    case_id: str
    dept_code: str
    drg_code: str
    rw: float  # 相对权重 (Relative Weight)
    age: int
    gender: str  # M/F
    los: int  # 住院天数 (Length of Stay)
    cost: float  # 总费用
    drug_cost: float  # 药品费用
    material_cost: float  # 耗材费用
    surgery_flag: bool = False  # 是否有手术

    def __post_init__(self):
        """数据验证."""
        if self.rw < 0:
            raise ValueError(f"RW权重不能为负: {self.rw}")
        if self.los < 0:
            raise ValueError(f"住院天数不能为负: {self.los}")
        if self.gender not in ("M", "F"):
            raise ValueError(f"性别必须为 M 或 F: {self.gender}")


@dataclass
class Department:
    """科室数据模型."""

    dept_code: str
    dept_name: str
    dept_type: str  # 内科/外科/ICU/急诊等

    def __post_init__(self):
        """数据验证."""
        valid_types = ("内科", "外科", "ICU", "急诊", "妇产科", "儿科", "五官科", "其他")
        if self.dept_type not in valid_types:
            raise ValueError(f"科室类型必须是以下之一: {valid_types}")


@dataclass
class DRGGroup:
    """DRG分组数据模型."""

    drg_code: str
    drg_name: str
    rw: float  # 该DRG的标准权重

    def __post_init__(self):
        """数据验证."""
        if self.rw <= 0:
            raise ValueError(f"DRG权重必须大于0: {self.rw}")


@dataclass
class KPIMetric:
    """KPI指标数据模型."""

    metric_name: str
    value: float
    unit: str
    is_abnormal: bool = False
    threshold_low: Optional[float] = None
    threshold_high: Optional[float] = None


@dataclass
class Anomaly:
    """异常记录数据模型."""

    dept_code: str
    anomaly_type: str  # CMI异常/住院日异常/药占比异常/病例数过少
    severity: str  # INFO/WARNING/ALERT
    message: str
    metric_value: Optional[float] = None
    expected_range: Optional[str] = None


@dataclass
class KPIResult:
    """KPI计算结果数据模型."""

    dept_code: str
    cases_count: int
    cmi: float
    avg_los: float
    drug_ratio: float
    material_ratio: float
    surgery_rate: float
    cost_per_case: float
    raw_avg_los: float
    raw_cost_per_case: float


@dataclass
class CalibratedKPI:
    """校准后的KPI数据模型."""

    dept_code: str
    calibrated_los: float
    calibrated_cost: float
    calibrated_drug_ratio: float
    is_los_outlier: bool = False
    is_cost_outlier: bool = False
    is_drug_ratio_outlier: bool = False


@dataclass
class DepartmentReport:
    """科室绩效报告数据模型."""

    dept_info: Department
    cases_count: int
    cmi: float
    cmi_rank: int  # 科室CMI在全院排名
    avg_los: float
    drug_ratio: float
    material_ratio: float
    surgery_rate: float
    cost_per_case: float
    calibrated_los: float
    calibrated_cost: float
    calibrated_drug_ratio: float
    metrics: list[KPIMetric] = field(default_factory=list)
    anomalies: list[Anomaly] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    comparison_narrative: str = ""
    peer_depts: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    """全院分析结果数据模型."""

    hospital_name: str
    hospital_cmi: float
    total_cases: int
    report_date: str
    data_period: str
    all_dept_reports: list[DepartmentReport]
    anomalies: list[Anomaly]
    all_dept_cmis: dict[str, float]


__all__ = [
    "AnalysisResult",
    "Anomaly",
    "CalibratedKPI",
    "Case",
    "DRGGroup",
    "Department",
    "DepartmentReport",
    "KPIMetric",
    "KPIResult",
]
