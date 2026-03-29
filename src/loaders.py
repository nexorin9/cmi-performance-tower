"""数据加载器.

提供CSV和Excel格式的数据加载功能。
"""

from typing import Optional

import pandas as pd

from src.models import Case, Department, DRGGroup


class BaseLoader:
    """数据加载器基类."""

    def load_departments(self, file_path: str) -> list[Department]:
        """读取科室数据.

        Args:
            file_path: 文件路径

        Returns:
            Department对象列表
        """
        raise NotImplementedError

    def load_cases(self, file_path: str) -> list[Case]:
        """读取病案首页数据.

        Args:
            file_path: 文件路径

        Returns:
            Case对象列表
        """
        raise NotImplementedError

    def load_drg_weights(self, file_path: str) -> list[DRGGroup]:
        """读取DRG权重表.

        Args:
            file_path: 文件路径

        Returns:
            DRGGroup对象列表
        """
        raise NotImplementedError

    @staticmethod
    def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """清洗DataFrame：去除空行、处理缺失值."""
        # 去除完全空白的行
        df = df.dropna(how="all")
        # 去除只有空字符串的单元格
        df = df.replace("", pd.NA)
        return df


class CSVLoader(BaseLoader):
    """CSV数据加载器."""

    def load_departments(self, csv_path: str) -> list[Department]:
        """读取科室数据.

        Args:
            csv_path: CSV文件路径

        Returns:
            Department对象列表
        """
        df = pd.read_csv(csv_path)
        df = self._clean_dataframe(df)

        departments = []
        for _, row in df.iterrows():
            departments.append(
                Department(
                    dept_code=str(row["dept_code"]).strip(),
                    dept_name=str(row["dept_name"]).strip(),
                    dept_type=str(row["dept_type"]).strip(),
                )
            )
        return departments

    def load_cases(self, csv_path: str) -> list[Case]:
        """读取病案首页数据.

        Args:
            csv_path: CSV文件路径

        Returns:
            Case对象列表
        """
        df = pd.read_csv(csv_path)
        df = self._clean_dataframe(df)

        cases = []
        for _, row in df.iterrows():
            try:
                cases.append(
                    Case(
                        case_id=str(row["case_id"]).strip(),
                        dept_code=str(row["dept_code"]).strip(),
                        drg_code=str(row["drg_code"]).strip(),
                        rw=float(row["rw"]),
                        age=int(row["age"]),
                        gender=str(row["gender"]).strip().upper(),
                        los=int(row["los"]),
                        cost=float(row["cost"]),
                        drug_cost=float(row["drug_cost"]),
                        material_cost=float(row["material_cost"]),
                        surgery_flag=bool(row.get("surgery_flag", False)),
                    )
                )
            except (ValueError, KeyError):
                # 跳过无效行
                continue
        return cases

    def load_drg_weights(self, csv_path: str) -> list[DRGGroup]:
        """读取DRG权重表.

        Args:
            csv_path: CSV文件路径

        Returns:
            DRGGroup对象列表
        """
        df = pd.read_csv(csv_path)
        df = self._clean_dataframe(df)

        drg_groups = []
        for _, row in df.iterrows():
            try:
                drg_groups.append(
                    DRGGroup(
                        drg_code=str(row["drg_code"]).strip(),
                        drg_name=str(row["drg_name"]).strip(),
                        rw=float(row["rw"]),
                    )
                )
            except (ValueError, KeyError):
                # 跳过无效行
                continue
        return drg_groups


class ExcelLoader(BaseLoader):
    """Excel数据加载器."""

    def load_departments(
        self, xlsx_path: str, sheet_name: Optional[str] = None
    ) -> list[Department]:
        """读取科室数据.

        Args:
            xlsx_path: Excel文件路径
            sheet_name: 工作表名称（默认为第一个工作表）

        Returns:
            Department对象列表
        """
        if sheet_name:
            df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
        else:
            df = pd.read_excel(xlsx_path, sheet_name=0)
        df = self._clean_dataframe(df)

        departments = []
        for _, row in df.iterrows():
            departments.append(
                Department(
                    dept_code=str(row["dept_code"]).strip(),
                    dept_name=str(row["dept_name"]).strip(),
                    dept_type=str(row["dept_type"]).strip(),
                )
            )
        return departments

    def load_cases(
        self, xlsx_path: str, sheet_name: Optional[str] = None
    ) -> list[Case]:
        """读取病案首页数据.

        Args:
            xlsx_path: Excel文件路径
            sheet_name: 工作表名称（默认为第一个工作表）

        Returns:
            Case对象列表
        """
        if sheet_name:
            df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
        else:
            df = pd.read_excel(xlsx_path, sheet_name=0)
        df = self._clean_dataframe(df)

        cases = []
        for _, row in df.iterrows():
            try:
                cases.append(
                    Case(
                        case_id=str(row["case_id"]).strip(),
                        dept_code=str(row["dept_code"]).strip(),
                        drg_code=str(row["drg_code"]).strip(),
                        rw=float(row["rw"]),
                        age=int(row["age"]),
                        gender=str(row["gender"]).strip().upper(),
                        los=int(row["los"]),
                        cost=float(row["cost"]),
                        drug_cost=float(row["drug_cost"]),
                        material_cost=float(row["material_cost"]),
                        surgery_flag=bool(row.get("surgery_flag", False)),
                    )
                )
            except (ValueError, KeyError):
                # 跳过无效行
                continue
        return cases

    def load_drg_weights(
        self, xlsx_path: str, sheet_name: Optional[str] = None
    ) -> list[DRGGroup]:
        """读取DRG权重表.

        Args:
            xlsx_path: Excel文件路径
            sheet_name: 工作表名称（默认为第一个工作表）

        Returns:
            DRGGroup对象列表
        """
        if sheet_name:
            df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
        else:
            df = pd.read_excel(xlsx_path, sheet_name=0)
        df = self._clean_dataframe(df)

        drg_groups = []
        for _, row in df.iterrows():
            try:
                drg_groups.append(
                    DRGGroup(
                        drg_code=str(row["drg_code"]).strip(),
                        drg_name=str(row["drg_name"]).strip(),
                        rw=float(row["rw"]),
                    )
                )
            except (ValueError, KeyError):
                # 跳过无效行
                continue
        return drg_groups


__all__ = ["BaseLoader", "CSVLoader", "ExcelLoader"]
