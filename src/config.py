"""配置管理模块.

支持 YAML 配置文件和 .env 环境变量配置。
"""

import os
from pathlib import Path
from typing import Optional

import yaml


class ConfigLoader:
    """配置加载器."""

    def __init__(self):
        """初始化配置加载器."""
        self._yaml_config: Optional[dict] = None
        self._env_config: Optional[dict] = None

    def load_yaml_config(self, config_path: str) -> dict:
        """加载 YAML 配置文件.

        Args:
            config_path: YAML 配置文件路径

        Returns:
            配置字典
        """
        path = Path(config_path)
        if not path.exists():
            return {}

        with open(path, encoding="utf-8") as f:
            self._yaml_config = yaml.safe_load(f) or {}
        return self._yaml_config

    def load_env_config(self) -> dict:
        """从环境变量加载配置.

        支持的环境变量：
        - DATA_DIR: 数据目录
        - OUTPUT_DIR: 输出目录
        - HOSPITAL_NAME: 医院名称
        - CMI_ADJUSTMENT_ENABLED: 是否启用 CMI 校准 (true/false)
        - VERBOSE: 详细输出 (true/false)

        Returns:
            从环境变量构建的配置字典
        """
        self._env_config = {}

        if os.getenv("DATA_DIR"):
            self._env_config["data_dir"] = os.getenv("DATA_DIR")
        if os.getenv("OUTPUT_DIR"):
            self._env_config["output_dir"] = os.getenv("OUTPUT_DIR")
        if os.getenv("HOSPITAL_NAME"):
            self._env_config["hospital_name"] = os.getenv("HOSPITAL_NAME")
        if os.getenv("CMI_ADJUSTMENT_ENABLED"):
            val = os.getenv("CMI_ADJUSTMENT_ENABLED", "").lower()
            self._env_config["cmi_adjustment_enabled"] = val in ("true", "1", "yes")
        if os.getenv("VERBOSE"):
            val = os.getenv("VERBOSE", "").lower()
            self._env_config["verbose"] = val in ("true", "1", "yes")

        return self._env_config

    def merge_configs(self, yaml_cfg: dict, env_cfg: dict) -> dict:
        """合并配置，环境变量优先级高于 YAML.

        Args:
            yaml_cfg: YAML 配置字典
            env_cfg: 环境变量配置字典

        Returns:
            合并后的配置字典
        """
        merged = dict(yaml_cfg)
        merged.update(env_cfg)
        return merged

    def load(
        self,
        yaml_config_path: Optional[str] = None,
        use_env: bool = True,
    ) -> dict:
        """加载并合并所有配置.

        Args:
            yaml_config_path: YAML 配置文件路径
            use_env: 是否加载环境变量配置

        Returns:
            合并后的最终配置字典
        """
        yaml_cfg = self.load_yaml_config(yaml_config_path) if yaml_config_path else {}
        env_cfg = self.load_env_config() if use_env else {}
        return self.merge_configs(yaml_cfg, env_cfg)


__all__ = ["ConfigLoader"]
