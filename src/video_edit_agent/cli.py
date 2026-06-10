"""命令行界面"""

import json
import logging
import sys
from pathlib import Path

import click

from .agent import VideoEditAgent
from .config import Config
from .pipeline import Pipeline


@click.group()
@click.option("--config", "-c", type=click.Path(), help="配置文件路径")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def cli(ctx, config, verbose):
    """视频剪辑智能体 - AI 驱动的视频编辑工具"""
    ctx.ensure_object(dict)

    # 加载配置
    if config and Path(config).exists():
        cfg = Config.from_file(config)
    else:
        cfg = Config()

    if verbose:
        cfg.log_level = "DEBUG"

    ctx.obj["config"] = cfg
    ctx.obj["agent"] = VideoEditAgent(cfg)


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option("--script", "-s", default="", help="编辑脚本描述")
@click.option("--analyze/--no-analyze", default=True, help="是否先分析视频")
@click.pass_context
def edit(ctx, input_path, output_path, script, analyze):
    """编辑单个视频"""
    agent = ctx.obj["agent"]
    click.echo(f"🎬 编辑视频: {input_path}")

    try:
        result = agent.run(input_path, output_path, script, analyze_first=analyze)
        click.echo(f"✅ 完成: {result}")
    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("input_paths", nargs=-1, required=True)
@click.argument("output_dir", type=click.Path())
@click.option("--script", "-s", default="", help="编辑脚本描述")
@click.option("--pattern", "-p", default="{stem}_edited{ext}", help="输出文件名模板")
@click.pass_context
def batch(ctx, input_paths, output_dir, script, pattern):
    """批量编辑视频"""
    agent = ctx.obj["agent"]
    click.echo(f"🎬 批量处理 {len(input_paths)} 个视频")

    results = agent.batch_process(input_paths, output_dir, script, pattern)
    success = sum(1 for r in results if r is not None)
    click.echo(f"✅ 完成: {success}/{len(input_paths)} 成功")


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="分析结果输出文件")
@click.pass_context
def analyze(ctx, input_path, output):
    """分析视频内容"""
    agent = ctx.obj["agent"]
    click.echo(f"🔍 分析视频: {input_path}")

    result = agent.analyze(input_path)

    # 打印摘要
    video_info = result.get("video_info")
    if video_info:
        click.echo(f"\n📹 视频信息:")
        click.echo(f"  时长: {video_info.duration:.2f}s")
        click.echo(f"  分辨率: {video_info.resolution[0]}x{video_info.resolution[1]}")
        click.echo(f"  帧率: {video_info.fps}fps")

    scenes = result.get("scenes", [])
    click.echo(f"\n🎬 检测到 {len(scenes)} 个场景:")
    for i, scene in enumerate(scenes[:10]):
        click.echo(f"  场景 {i+1}: {scene.start_time:.2f}s - {scene.end_time:.2f}s ({scene.duration:.2f}s)")

    silence = result.get("silence_segments", [])
    click.echo(f"\n🔇 检测到 {len(silence)} 段静音")

    # 保存结果
    if output:
        serializable = agent._serialize_analysis(result)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(serializable, f, indent=2, ensure_ascii=False)
        click.echo(f"\n💾 结果已保存: {output}")


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.pass_context
def suggest(ctx, input_path):
    """获取视频编辑建议"""
    agent = ctx.obj["agent"]
    click.echo(f"💡 分析编辑建议: {input_path}")

    suggestions = agent.suggest_edits(input_path)

    if not suggestions:
        click.echo("暂无编辑建议")
        return

    click.echo(f"\n找到 {len(suggestions)} 条建议:")
    for i, sugg in enumerate(suggestions):
        click.echo(f"\n{i+1}. [{sugg['type']}] 置信度: {sugg['confidence']:.0%}")
        click.echo(f"   {sugg['description']}")
        if "estimated_savings" in sugg:
            click.echo(f"   预计节省: {sugg['estimated_savings']}")


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option("--time", "-t", type=float, help="截取时间点(秒)")
@click.pass_context
def thumbnail(ctx, input_path, output_path, time):
    """生成视频缩略图"""
    agent = ctx.obj["agent"]
    click.echo(f"🖼️  生成缩略图: {input_path}")

    result = agent.generate_thumbnail(input_path, output_path, time)
    click.echo(f"✅ 缩略图已保存: {result}")


@cli.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_dir", type=click.Path())
@click.option("--script", "-s", default="", help="编辑脚本")
@click.pass_context
def export(ctx, input_path, output_dir, script):
    """导出项目文件"""
    agent = ctx.obj["agent"]
    click.echo(f"📦 导出项目: {input_path}")

    result = agent.export_project(input_path, output_dir, script)
    click.echo(f"✅ 项目已导出: {result}")


@cli.command()
@click.option("--output", "-o", type=click.Path(), default="config.yaml", help="输出路径")
def init_config(output):
    """生成默认配置文件"""
    config = Config()
    config.save(output)
    click.echo(f"✅ 配置文件已生成: {output}")


@cli.command()
@click.version_option(version="0.1.0")
def version():
    """显示版本信息"""
    click.echo("视频剪辑智能体 v0.1.0")


def main():
    """CLI 入口点"""
    cli()


if __name__ == "__main__":
    main()
