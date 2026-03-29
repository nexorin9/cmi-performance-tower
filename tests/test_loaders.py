"""测试 CSVLoader 和 ExcelLoader 的数据加载功能."""

import sys
import tempfile
import csv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.loaders import CSVLoader, ExcelLoader


class TestCSVLoader:
    """CSVLoader 测试."""

    def test_load_departments(self):
        """加载科室数据."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["dept_code", "dept_name", "dept_type"])
            writer.writerow(["D001", "心内科", "内科"])
            writer.writerow(["D002", "呼吸科", "内科"])
            path = f.name

        try:
            loader = CSVLoader()
            depts = loader.load_departments(path)
            assert len(depts) == 2
            assert depts[0].dept_code == "D001"
            assert depts[0].dept_name == "心内科"
            assert depts[0].dept_type == "内科"
        finally:
            Path(path).unlink()

    def test_load_cases(self):
        """加载病例数据."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "case_id", "dept_code", "drg_code", "rw", "age", "gender",
                "los", "cost", "drug_cost", "material_cost", "surgery_flag"
            ])
            writer.writerow(["C001", "D001", "DRG001", "1.5", "50", "M", "10", "10000", "3000", "1000", "False"])
            writer.writerow(["C002", "D001", "DRG002", "2.0", "60", "F", "15", "15000", "4000", "1500", "True"])
            path = f.name

        try:
            loader = CSVLoader()
            cases = loader.load_cases(path)
            assert len(cases) == 2
            assert cases[0].case_id == "C001"
            assert cases[0].rw == 1.5
            assert cases[0].gender == "M"
            assert cases[1].surgery_flag is True
        finally:
            Path(path).unlink()

    def test_load_drg_weights(self):
        """加载 DRG 权重表."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["drg_code", "drg_name", "rw"])
            writer.writerow(["DRG001", "腹部大手术", "4.5"])
            writer.writerow(["DRG002", "心脏手术", "5.0"])
            path = f.name

        try:
            loader = CSVLoader()
            drgs = loader.load_drg_weights(path)
            assert len(drgs) == 2
            assert drgs[0].drg_code == "DRG001"
            assert drgs[0].rw == 4.5
        finally:
            Path(path).unlink()

    def test_load_cases_with_invalid_row(self):
        """加载时跳过无效行."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "case_id", "dept_code", "drg_code", "rw", "age", "gender",
                "los", "cost", "drug_cost", "material_cost", "surgery_flag"
            ])
            writer.writerow(["C001", "D001", "DRG001", "1.5", "50", "M", "10", "10000", "3000", "1000", "False"])
            writer.writerow(["INVALID", "D001", "DRG001", "invalid", "50", "M", "10", "10000", "3000", "1000", "False"])
            writer.writerow(["C002", "D001", "DRG002", "2.0", "60", "F", "15", "15000", "4000", "1500", "True"])
            path = f.name

        try:
            loader = CSVLoader()
            cases = loader.load_cases(path)
            # 无效行被跳过，只有 2 条有效
            assert len(cases) == 2
        finally:
            Path(path).unlink()


class TestExcelLoader:
    """ExcelLoader 测试（需要 openpyxl）."""

    def test_load_departments_xlsx(self):
        """加载 Excel 科室数据."""
        try:
            import openpyxl
        except ImportError:
            return  # 跳过

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name

        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "departments"
            ws.append(["dept_code", "dept_name", "dept_type"])
            ws.append(["D001", "心内科", "内科"])
            ws.append(["D002", "呼吸科", "内科"])
            wb.save(path)
            wb.close()

            loader = ExcelLoader()
            depts = loader.load_departments(path, sheet_name="departments")
            assert len(depts) == 2
            assert depts[0].dept_code == "D001"
        finally:
            Path(path).unlink()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
