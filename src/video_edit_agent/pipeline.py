"""视频处理流水线

定义可组合的视频处理流水线，支持多阶段处理。
"""

import logging
from pathlib import Path
from typing import Any, Callable, Optional

from .analyzer import VideoAnalyzer
from .config import Config
from .editor import VideoEditor
from .models.clip import VideoClip

logger = logging.getLogger(__name__)


class PipelineStage:
    """流水线阶段基类"""

    def __init__(self, name: str):
        self.name = name

    def process(self, input_data: Any, config: Config) -> Any:
        """处理输入数据并返回结果"""
        raise NotImplementedError


class AnalyzeStage(PipelineStage):
    """分析阶段"""

    def __init__(self):
        super().__init__("analyze")

    def process(self, input_data: Any, config: Config) -> Any:
        if isinstance(input_data, (str, Path)):
            analyzer = VideoAnalyzer(config)
            return analyzer.analyze(input_data)
        return input_data


class EditStage(PipelineStage):
    """编辑阶段"""

    def __init__(self, script: str | dict):
        super().__init__("edit")
        self.script = script

    def process(self, input_data: Any, config: Config) -> Any:
        if isinstance(input_data, dict) and "video_info" in input_data:
            video_path = input_data["video_info"].source_path
            editor = VideoEditor(config)
            temp_output = Path(config.temp_dir) / "pipeline_edit.mp4"
            result = editor.edit(video_path, temp_output, self.script)
            return {
                "video_path": result,
                "analysis": input_data,
            }
        return input_data


class RenderStage(PipelineStage):
    """渲染阶段"""

    def __init__(self, output_path: str | Path):
        super().__init__("render")
        self.output_path = Path(output_path)

    def process(self, input_data: Any, config: Config) -> Any:
        if isinstance(input_data, dict) and "video_path" in input_data:
            import shutil
            video_path = Path(input_data["video_path"])
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video_path, self.output_path)
            return self.output_path
        elif isinstance(input_data, (str, Path)):
            import shutil
            video_path = Path(input_data)
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video_path, self.output_path)
            return self.output_path
        return input_data


class Pipeline:
    """视频处理流水线

    将多个处理阶段串联起来，实现自动化视频处理。

    Example:
        pipeline = Pipeline()
        pipeline.add_stage(AnalyzeStage())
        pipeline.add_stage(EditStage("去除静音，添加字幕"))
        pipeline.add_stage(RenderStage("output.mp4"))
        result = pipeline.run("input.mp4")
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.stages: list[PipelineStage] = []
        self._hooks: dict[str, list[Callable]] = {
            "pre_stage": [],
            "post_stage": [],
            "pre_pipeline": [],
            "post_pipeline": [],
        }

    def add_stage(self, stage: PipelineStage) -> "Pipeline":
        """添加处理阶段"""
        self.stages.append(stage)
        return self

    def add_hook(self, event: str, callback: Callable) -> "Pipeline":
        """添加钩子回调

        Args:
            event: 事件名称 (pre_stage, post_stage, pre_pipeline, post_pipeline)
            callback: 回调函数
        """
        if event in self._hooks:
            self._hooks[event].append(callback)
        return self

    def run(self, input_data: Any) -> Any:
        """运行流水线"""
        logger.info(f"Starting pipeline with {len(self.stages)} stages")

        # 触发 pre_pipeline 钩子
        for hook in self._hooks["pre_pipeline"]:
            input_data = hook(input_data, self.config)

        data = input_data
        for stage in self.stages:
            logger.info(f"Running stage: {stage.name}")

            # 触发 pre_stage 钩子
            for hook in self._hooks["pre_stage"]:
                data = hook(data, self.config, stage)

            # 执行阶段
            data = stage.process(data, self.config)

            # 触发 post_stage 钩子
            for hook in self._hooks["post_stage"]:
                data = hook(data, self.config, stage)

        # 触发 post_pipeline 钩子
        for hook in self._hooks["post_pipeline"]:
            data = hook(data, self.config)

        logger.info("Pipeline complete")
        return data

    @classmethod
    def from_config(cls, config_path: str | Path) -> "Pipeline":
        """从配置文件创建流水线"""
        config = Config.from_file(config_path)
        return cls(config)

    @classmethod
    def quick_edit(
        cls,
        input_path: str | Path,
        output_path: str | Path,
        script: str | dict,
        config: Optional[Config] = None,
    ) -> Path:
        """快速编辑：一键完成分析和编辑

        Args:
            input_path: 输入视频路径
            output_path: 输出视频路径
            script: 编辑脚本
            config: 可选配置

        Returns:
            输出视频路径
        """
        config = config or Config()
        pipeline = cls(config)
        pipeline.add_stage(AnalyzeStage())
        pipeline.add_stage(EditStage(script))
        pipeline.add_stage(RenderStage(output_path))
        return pipeline.run(input_path)
