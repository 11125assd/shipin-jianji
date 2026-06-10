"""配置测试"""

import json
import tempfile
from pathlib import Path

import pytest

from video_edit_agent.config import AnalysisConfig, Config, EditConfig


class TestConfig:
    """配置测试"""

    def test_default_config(self):
        """测试默认配置"""
        config = Config()
        assert config.analysis.scene_threshold == 27.0
        assert config.edit.output_codec == "libx264"
        assert config.ai.provider == "openai"

    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "analysis": {"scene_threshold": 30.0},
            "edit": {"output_crf": 20},
        }
        config = Config.from_dict(data)
        assert config.analysis.scene_threshold == 30.0
        assert config.edit.output_crf == 20
        assert config.analysis.enable_scene_detection is True  # 默认值保留

    def test_to_dict(self):
        """测试转换为字典"""
        config = Config()
        data = config.to_dict()

        assert "analysis" in data
        assert "edit" in data
        assert "ai" in data
        assert data["analysis"]["scene_threshold"] == 27.0

    def test_save_and_load_json(self):
        """测试 JSON 保存和加载"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.analysis.scene_threshold = 35.0
            config.edit.output_crf = 18

            path = Path(tmpdir) / "config.json"
            config.save(path)

            assert path.exists()

            loaded = Config.from_file(path)
            assert loaded.analysis.scene_threshold == 35.0
            assert loaded.edit.output_crf == 18

    def test_save_and_load_yaml(self):
        """测试 YAML 保存和加载"""
        pytest.importorskip("yaml")

        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.analysis.min_silence_duration = 1.0

            path = Path(tmpdir) / "config.yaml"
            config.save(path)

            assert path.exists()

            loaded = Config.from_file(path)
            assert loaded.analysis.min_silence_duration == 1.0

    def test_analysis_config(self):
        """测试分析配置"""
        cfg = AnalysisConfig()
        assert cfg.enable_scene_detection is True
        assert cfg.silence_threshold == -50.0
        assert cfg.min_silence_duration == 0.5

    def test_edit_config(self):
        """测试编辑配置"""
        cfg = EditConfig()
        assert cfg.add_transitions is True
        assert cfg.transition_duration == 0.3
        assert cfg.output_codec == "libx264"
