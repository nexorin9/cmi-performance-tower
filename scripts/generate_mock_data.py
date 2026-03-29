"""生成模拟医院数据.

生成符合真实分布的模拟数据：10个科室、500条病例记录、20个DRG分组。
用于测试和演示 CMI 绩效比较系统。
"""

import csv
import random
from pathlib import Path

# 随机种子（可重复性）
random.seed(42)

# 科室定义：code, name, type, CMI基线, 药占比基线, 手术率基线
DEPARTMENTS = [
    {"dept_code": "D001", "dept_name": "心内科", "dept_type": "内科", "cmi_base": 1.8, "drug_ratio_base": 0.35, "surgery_rate_base": 0.05},
    {"dept_code": "D002", "dept_name": "呼吸科", "dept_type": "内科", "cmi_base": 1.4, "drug_ratio_base": 0.40, "surgery_rate_base": 0.03},
    {"dept_code": "D003", "dept_name": "消化科", "dept_type": "内科", "cmi_base": 1.2, "drug_ratio_base": 0.38, "surgery_rate_base": 0.08},
    {"dept_code": "D004", "dept_name": "神经内科", "dept_type": "内科", "cmi_base": 1.5, "drug_ratio_base": 0.36, "surgery_rate_base": 0.04},
    {"dept_code": "D005", "dept_name": "骨科", "dept_type": "外科", "cmi_base": 2.2, "drug_ratio_base": 0.22, "surgery_rate_base": 0.85},
    {"dept_code": "D006", "dept_name": "普外科", "dept_type": "外科", "cmi_base": 1.9, "drug_ratio_base": 0.28, "surgery_rate_base": 0.78},
    {"dept_code": "D007", "dept_name": "泌尿外科", "dept_type": "外科", "cmi_base": 1.7, "drug_ratio_base": 0.25, "surgery_rate_base": 0.72},
    {"dept_code": "D008", "dept_name": "ICU", "dept_type": "ICU", "cmi_base": 3.5, "drug_ratio_base": 0.45, "surgery_rate_base": 0.40},
    {"dept_code": "D009", "dept_name": "妇产科", "dept_type": "妇产科", "cmi_base": 1.3, "drug_ratio_base": 0.30, "surgery_rate_base": 0.55},
    {"dept_code": "D010", "dept_name": "急诊内科", "dept_type": "急诊", "cmi_base": 1.1, "drug_ratio_base": 0.42, "surgery_rate_base": 0.02},
]

# DRG分组定义：code, name, rw
DRG_GROUPS = [
    {"drg_code": "DRG001", "drg_name": "腹部大手术", "rw": 4.5},
    {"drg_code": "DRG002", "drg_name": "心脏手术", "rw": 5.0},
    {"drg_code": "DRG003", "drg_name": "髋关节置换", "rw": 3.8},
    {"drg_code": "DRG004", "drg_name": "脊柱手术", "rw": 3.5},
    {"drg_code": "DRG005", "drg_name": "肺叶切除", "rw": 3.2},
    {"drg_code": "DRG006", "drg_name": "胆囊切除", "rw": 2.0},
    {"drg_code": "DRG007", "drg_name": "阑尾炎手术", "rw": 1.8},
    {"drg_code": "DRG008", "drg_name": "结肠手术", "rw": 3.0},
    {"drg_code": "DRG009", "drg_name": "乳腺手术", "rw": 1.5},
    {"drg_code": "DRG010", "drg_name": "泌尿手术", "rw": 2.5},
    {"drg_code": "DRG011", "drg_name": "心脏监护", "rw": 2.8},
    {"drg_code": "DRG012", "drg_name": "呼吸系统感染", "rw": 1.4},
    {"drg_code": "DRG013", "drg_name": "神经系统感染", "rw": 2.2},
    {"drg_code": "DRG014", "drg_name": "消化系统疾病", "rw": 1.1},
    {"drg_code": "DRG015", "drg_name": "骨折", "rw": 1.9},
    {"drg_code": "DRG016", "drg_name": "糖尿病", "rw": 0.9},
    {"drg_code": "DRG017", "drg_name": "高血压", "rw": 0.7},
    {"drg_code": "DRG018", "drg_name": "肺炎", "rw": 1.2},
    {"drg_code": "DRG019", "drg_name": "肾功能不全", "rw": 1.6},
    {"drg_code": "DRG020", "drg_name": "妇科手术", "rw": 2.3},
]


def generate_departments_csv(output_path: Path) -> None:
    """生成科室数据 CSV."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["dept_code", "dept_name", "dept_type"])
        for dept in DEPARTMENTS:
            writer.writerow([dept["dept_code"], dept["dept_name"], dept["dept_type"]])


def generate_drg_weights_csv(output_path: Path) -> None:
    """生成 DRG 权重表 CSV."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["drg_code", "drg_name", "rw"])
        for drg in DRG_GROUPS:
            writer.writerow([drg["drg_code"], drg["drg_name"], drg["rw"]])


def normal_random(mean: float, std: float, low: float = 0.0) -> float:
    """生成截断正态分布随机数."""
    val = random.gauss(mean, std)
    return max(low, val)


def generate_cases_csv(output_path: Path, num_cases: int = 500) -> None:
    """生成病例数据 CSV.

    Args:
        output_path: 输出文件路径
        num_cases: 生成病例数量
    """
    cases = []

    # 生成病例
    case_id = 1
    for dept in DEPARTMENTS:
        n_cases = random.randint(40, 60)
        cmi_base = dept["cmi_base"]
        drug_ratio_base = dept["drug_ratio_base"]
        surgery_rate_base = dept["surgery_rate_base"]
        dept_type = dept["dept_type"]

        for _ in range(n_cases):
            # 选择 DRG（根据科室 CMI 基线倾向选择合适难度的 DRG）
            if cmi_base >= 2.5:
                # 高难度科室：优先选高 RW 的 DRG
                drg = random.choice([d for d in DRG_GROUPS if d["rw"] >= 2.5] * 3 + DRG_GROUPS)
            elif cmi_base >= 1.5:
                drg = random.choice([d for d in DRG_GROUPS if 1.5 <= d["rw"] <= 3.5] * 2 + DRG_GROUPS)
            else:
                drg = random.choice([d for d in DRG_GROUPS if d["rw"] <= 2.0] * 3 + DRG_GROUPS)

            rw = drg["rw"]

            # 住院天数（正态分布，科室间均值差异）
            los_mean = 8 + (cmi_base - 1.0) * 5  # CMI 越高住院天数越长
            los = max(1, int(normal_random(los_mean, 4)))

            # 性别
            gender = random.choice(["M", "F"])

            # 年龄（根据科室类型分布不同）
            if dept_type == "妇产科":
                age = random.randint(18, 60)
            elif dept_type == "ICU":
                age = random.randint(50, 80)
            else:
                age = random.randint(20, 75)

            # 费用 = 基础费用 * RW * 住院天数调整 * 随机波动
            base_cost_per_day = 800 + rw * 600
            cost = base_cost_per_day * los * random.uniform(0.85, 1.15)
            cost = round(cost, 2)

            # 药占比（科室间差异，带随机波动）
            drug_ratio = min(0.6, max(0.1, drug_ratio_base + random.gauss(0, 0.05)))
            drug_cost = round(cost * drug_ratio, 2)

            # 耗占比（外科科室耗占比高）
            if dept_type == "外科":
                material_ratio = random.uniform(0.15, 0.30)
            elif dept_type == "ICU":
                material_ratio = random.uniform(0.12, 0.22)
            else:
                material_ratio = random.uniform(0.05, 0.15)
            material_cost = round(cost * material_ratio, 2)

            # 手术标志（外科科室手术率高）
            if dept_type == "外科":
                surgery_flag = random.random() < surgery_rate_base
            elif dept_type == "ICU":
                surgery_flag = random.random() < 0.3
            elif dept_type == "妇产科":
                surgery_flag = random.random() < 0.4
            else:
                surgery_flag = random.random() < surgery_rate_base

            cases.append({
                "case_id": f"C{case_id:05d}",
                "dept_code": dept["dept_code"],
                "drg_code": drg["drg_code"],
                "rw": round(rw * random.uniform(0.9, 1.1), 3),
                "age": age,
                "gender": gender,
                "los": los,
                "cost": cost,
                "drug_cost": drug_cost,
                "material_cost": material_cost,
                "surgery_flag": surgery_flag,
            })
            case_id += 1

    # 打乱顺序
    random.shuffle(cases)

    # 写入 CSV
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "case_id", "dept_code", "drg_code", "rw", "age", "gender",
            "los", "cost", "drug_cost", "material_cost", "surgery_flag"
        ])
        writer.writeheader()
        writer.writerows(cases)


def main():
    """主函数：生成所有示例数据."""
    # 获取 data 目录路径
    script_dir = Path(__file__).parent.parent
    data_dir = script_dir / "data"
    data_dir.mkdir(exist_ok=True)

    print("正在生成示例数据...")

    # 生成科室数据
    dept_path = data_dir / "mock_departments.csv"
    generate_departments_csv(dept_path)
    print(f"  生成科室数据: {dept_path}")

    # 生成 DRG 权重表
    drg_path = data_dir / "mock_drg_weights.csv"
    generate_drg_weights_csv(drg_path)
    print(f"  生成DRG权重表: {drg_path}")

    # 生成病例数据
    cases_path = data_dir / "mock_cases.csv"
    generate_cases_csv(cases_path, num_cases=500)
    print(f"  生成病例数据: {cases_path} (500条记录)")

    print("示例数据生成完成！")


if __name__ == "__main__":
    main()
