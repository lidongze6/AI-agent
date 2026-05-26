import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Video Name Cleaner")

# 允许的视频扩展名（可根据需要调整）
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".webm"}

def clean_name(stem: str) -> str:
    """内部清理逻辑：去 '-' 并在末尾 FHD 换为 C"""
    cleaned = stem.replace("-", "")
    if cleaned.endswith("FHD"):
        cleaned = cleaned[:-3] + "C"
    return cleaned

@mcp.tool()
def clean_video_name(name: str) -> str:
    """
    处理单个视频文件名（可含扩展名）。
    规则：去 '-'，末尾 FHD → C。
    """
    path = Path(name)
    stem, suffix = path.stem, path.suffix
    return clean_name(stem) + suffix

@mcp.tool()
def batch_rename_in_dir(directory: str, dry_run: bool = False) -> str:
    """
    重命名指定目录下的所有视频文件。
    参数:
        directory: 目录的绝对路径
        dry_run: 若为 True，仅预览更改而不实际重命名；设为 False 执行重命名
    返回:
        重命名结果摘要
    """
    target_dir = Path(directory).expanduser().resolve()
    if not target_dir.is_dir():
        return f"错误：目录不存在 - {target_dir}"

    renamed = []
    for file_path in target_dir.iterdir():
        if file_path.suffix.lower() not in VIDEO_EXTENSIONS:
            continue
        old_name = file_path.name
        new_stem = clean_name(file_path.stem)
        new_name = new_stem + file_path.suffix
        if new_name == old_name:
            continue
        new_path = file_path.with_name(new_name)
        if dry_run:
            renamed.append(f"[预览] {old_name} → {new_name}")
        else:
            file_path.rename(new_path)
            renamed.append(f"[已重命名] {old_name} → {new_name}")

    if not renamed:
        return "没有需要重命名的视频文件。"
    return "\n".join(renamed)


if __name__ == "__main__":
    # 以标准输入输出 (stdio) 方式运行 MCP 服务器
    mcp.run(transport='stdio')
