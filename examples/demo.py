"""视频剪辑智能体使用示例"""

from video_edit_agent import VideoEditAgent, Config, Pipeline


def demo_basic_edit():
    """基础编辑示例"""
    agent = VideoEditAgent()

    # 用自然语言描述编辑需求
    agent.edit(
        "input.mp4",
        "output_basic.mp4",
        "去除静音部分",
    )


def demo_analysis():
    """视频分析示例"""
    agent = VideoEditAgent()

    # 分析视频内容
    result = agent.analyze("input.mp4")

    print("=== 视频分析结果 ===")
    info = result["video_info"]
    print(f"时长: {info.duration:.1f}s")
    print(f"分辨率: {info.resolution[0]}x{info.resolution[1]}")
    print(f"场景数: {len(result['scenes'])}")
    print(f"静音段数: {len(result['silence_segments'])}")


def demo_suggestions():
    """智能建议示例"""
    agent = VideoEditAgent()

    suggestions = agent.suggest_edits("input.mp4")

    print("=== 智能编辑建议 ===")
    for i, sugg in enumerate(suggestions):
        print(f"{i+1}. {sugg['description']}")
        print(f"   类型: {sugg['type']}, 置信度: {sugg['confidence']:.0%}")


def demo_pipeline():
    """流水线模式示例"""
    # 快速编辑（一键完成）
    Pipeline.quick_edit(
        "input.mp4",
        "output_pipeline.mp4",
        script="去除静音，添加淡入淡出",
    )


def demo_custom_config():
    """自定义配置示例"""
    config = Config()
    config.analysis.silence_threshold = -45.0  # 更严格的静音检测
    config.analysis.min_silence_duration = 1.0  # 最少 1 秒才算静音
    config.edit.add_transitions = True
    config.edit.transition_duration = 0.5

    agent = VideoEditAgent(config)
    agent.run(
        "input.mp4",
        "output_custom.mp4",
        script="去除静音并添加转场",
    )


def demo_batch():
    """批量处理示例"""
    import glob

    agent = VideoEditAgent()

    videos = glob.glob("videos/*.mp4")
    agent.batch_process(
        videos,
        "output_dir/",
        script="去除静音，统一分辨率",
        output_pattern="{stem}_edited{ext}",
    )


def demo_with_ai():
    """AI 增强分析示例"""
    config = Config()
    config.ai.provider = "openai"
    config.ai.api_key = "your-api-key"
    config.ai.model = "gpt-4o"

    agent = VideoEditAgent(config)

    # AI 会自动分析内容并给出编辑建议
    result = agent.run(
        "input.mp4",
        "output_ai.mp4",
        script="分析内容，剪辑精彩片段",
        analyze_first=True,
    )
    print(f"输出: {result}")


if __name__ == "__main__":
    print("=" * 50)
    print("视频剪辑智能体 - 使用示例")
    print("=" * 50)
    print("\n可用示例函数:")
    print("  demo_basic_edit()   - 基础编辑")
    print("  demo_analysis()     - 视频分析")
    print("  demo_suggestions()  - 智能建议")
    print("  demo_pipeline()     - 流水线模式")
    print("  demo_custom_config() - 自定义配置")
    print("  demo_batch()        - 批量处理")
    print("  demo_with_ai()      - AI 增强分析")
    print("\n注意: 运行示例前请确保有 input.mp4 文件")
