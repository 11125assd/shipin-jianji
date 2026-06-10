"""流水线测试"""

from unittest.mock import MagicMock

from video_edit_agent.config import Config
from video_edit_agent.pipeline import Pipeline, PipelineStage


class TestPipeline:
    """流水线测试"""

    def test_init_default(self):
        """测试默认初始化"""
        pipeline = Pipeline()
        assert pipeline.config is not None
        assert len(pipeline.stages) == 0

    def test_init_with_config(self):
        """测试带配置的初始化"""
        config = Config()
        config.log_level = "DEBUG"
        pipeline = Pipeline(config)
        assert pipeline.config.log_level == "DEBUG"

    def test_add_stage(self):
        """测试添加阶段"""
        pipeline = Pipeline()
        stage = PipelineStage("test")
        result = pipeline.add_stage(stage)

        assert len(pipeline.stages) == 1
        assert pipeline.stages[0].name == "test"
        assert result is pipeline  # 支持链式调用

    def test_add_stage_chaining(self):
        """测试阶段链式添加"""
        pipeline = Pipeline()

        result = pipeline \
            .add_stage(PipelineStage("stage1")) \
            .add_stage(PipelineStage("stage2"))

        assert len(pipeline.stages) == 2
        assert result is pipeline

    def test_run_empty_pipeline(self):
        """测试空流水线运行"""
        pipeline = Pipeline()
        result = pipeline.run("test_data")
        assert result == "test_data"

    def test_run_with_stages(self):
        """测试带阶段的流水线"""
        class DoubleStage(PipelineStage):
            def process(self, input_data, config):
                return input_data * 2

        class AddStage(PipelineStage):
            def __init__(self, value):
                super().__init__("add")
                self.value = value

            def process(self, input_data, config):
                return input_data + self.value

        pipeline = Pipeline()
        pipeline.add_stage(DoubleStage())
        pipeline.add_stage(AddStage(10))

        result = pipeline.run(5)
        assert result == 20  # (5 * 2) + 10

    def test_hooks(self):
        """测试钩子机制"""
        pipeline = Pipeline()
        hook_called = []

        def pre_hook(data, config):
            hook_called.append("pre")
            return data

        pipeline.add_hook("pre_pipeline", pre_hook)
        pipeline.run("test")

        assert "pre" in hook_called

    def test_from_config(self):
        """测试从配置创建"""
        with patch("video_edit_agent.pipeline.Config.from_file") as mock_from_file:
            mock_config = MagicMock()
            mock_from_file.return_value = mock_config

            pipeline = Pipeline.from_config("config.yaml")
            assert pipeline.config is mock_config


# 修复导入
from unittest.mock import patch
