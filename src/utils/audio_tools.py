import os
import subprocess
import shutil

# 允许的音频扩展名
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'ogg', 'flac', 'm4a', 'aac'}

def is_ffmpeg_installed():
    return shutil.which("ffmpeg") is not None

def allowed_file(filename: str) -> bool:
    """检查文件扩展名"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_to_22k_mono(in_path: str, out_path: str):
    """
    将音频转换为 22050Hz 单声道 WAV
    如果转换失败，抛出异常，由上层捕获
    """
    if not is_ffmpeg_installed():
        raise RuntimeError("未在系统中找到 ffmpeg，请先安装 ffmpeg 并添加到环境变量。")

    # -y: 覆盖输出
    # -ac 1: 单声道
    # -ar 22050: 采样率
    # -vn: 去除视频流
    cmd = [
        "ffmpeg", "-y", "-i", in_path, 
        "-acodec", "pcm_s16le", 
        "-ac", "1", 
        "-ar", "22050", 
        "-vn",
        out_path
    ]
    
    try:
        # capture_output=True 在 Python 3.7+ 可用，为了兼容性使用 stdout/stderr
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return out_path
    except subprocess.CalledProcessError as e:
        err_msg = e.stderr.decode("utf-8", errors="replace") if e.stderr else "未知FFmpeg错误"
        raise RuntimeError(f"音频转换失败: {err_msg}") from e