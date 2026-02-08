import os
import time
import re
import wave
import contextlib

def sanitize_filename(name):
    # 替换非法字符，去除换行
    return re.sub(r'[\\/*?:"<>|]', "", str(name)).strip().replace("\n", "")

def get_wav_duration(file_path):
    """精准获取 WAV 时长"""
    if not os.path.exists(file_path): return 0.0
    try:
        with contextlib.closing(wave.open(file_path, 'r')) as f:
            frames = f.getnframes()
            rate = f.getframerate()
            return frames / float(rate)
    except:
        return 0.0

def generate_filename(template, index, role, text, duration):
    """
    格式：五位序号-年月日-时分秒-角色名-文本缩略-音频时长
    """
    # 1. 时间戳拆分
    date_str = time.strftime("%Y%m%d")
    time_str = time.strftime("%H%M%S")
    
    # 2. 清洗内容
    clean_role = sanitize_filename(role)
    clean_text = sanitize_filename(text)[:10] # 缩略文本
    
    # 3. 序号补零 (5位)
    idx_str = str(index).zfill(5)
    
    # 4. 时长
    dur_str = f"{duration:.1f}s"
    
    # 5. 拼接
    # 格式: 00001-20260206-123000-旁白-你好啊-5.2s
    name = f"{idx_str}-{date_str}-{time_str}-{clean_role}-{clean_text}-{dur_str}"
    
    return f"{name}.wav"