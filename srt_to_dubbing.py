import asyncio
import os
import math
import pysrt
from edge_tts import Communicate
from pydub import AudioSegment
from pydub.effects import speedup

# ================= 配置区域 =================
SRT_FILE = "input.srt"       # 你的字幕文件路径
VOICE = "zh-CN-XiaoxiaoNeural" # 中文女声，英文可用 "en-US-AriaNeural"
TEMP_DIR = "temp_audio"      # 临时文件目录
OUTPUT_FILE = "output_dubbing.mp3" # 最终输出文件
# ===========================================

async def generate_raw_audio(text, output_path, voice):
    """使用 Edge-TTS 生成原始语音"""
    communicate = Communicate(text, voice)
    await communicate.save(output_path)

def time_stretch(audio_segment, target_duration_ms):
    """
    核心函数：调整音频时长以适应字幕时间轴
    """
    current_duration_ms = len(audio_segment)
    
    # 情况1：原始音频比时间轴长（语速太慢，需要加速）
    if current_duration_ms > target_duration_ms:
        # 计算加速倍率
        speed_factor = current_duration_ms / target_duration_ms
        # 限制最大加速倍率，防止完全听不清（例如限制在3倍以内）
        # 这里的 speedup 函数会改变语速但尽量保持音调
        # pydub 的 speedup 实现比较基础，大比例加速可能会有伪音
        # 注意：speedup 实际上是以 chunk 为单位丢弃数据，通常只支持 >= 1.0 的倍率
        if speed_factor > 1.0:
            # chunk_size 和 crossfade 是微调音质的参数
            compressed_audio = speedup(audio_segment, playback_speed=speed_factor, chunk_size=150, crossfade=25)
            # 再次裁剪以确保精确（speedup可能有微小误差）
            return compressed_audio[:target_duration_ms]
        return audio_segment[:target_duration_ms] # 兜底

    # 情况2：原始音频比时间轴短（语速正常，需要填充静音）
    else:
        silence_duration = target_duration_ms - current_duration_ms
        silence_segment = AudioSegment.silent(duration=silence_duration)
        return audio_segment + silence_segment

async def main():
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)
        
    print(f"正在解析字幕: {SRT_FILE}...")
    subs = pysrt.open(SRT_FILE)
    
    # 创建一个空的音轨
    final_track = AudioSegment.empty()
    
    # 记录上一句的结束时间（毫秒），用于计算两个字幕间的空隙
    last_end_time_ms = 0
    
    print(f"共 {len(subs)} 行字幕，开始处理...")

    for i, sub in enumerate(subs):
        # 1. 获取时间信息 (转为毫秒)
        start_ms = (sub.start.hours * 3600 + sub.start.minutes * 60 + sub.start.seconds) * 1000 + sub.start.milliseconds
        end_ms = (sub.end.hours * 3600 + sub.end.minutes * 60 + sub.end.seconds) * 1000 + sub.end.milliseconds
        target_duration = end_ms - start_ms
        
        # 2. 处理字幕间的静音空隙 (Gap)
        # 如果当前字幕开始时间 > 上一句结束时间，说明中间没人说话，需要填静音
        gap_duration = start_ms - last_end_time_ms
        if gap_duration > 0:
            final_track += AudioSegment.silent(duration=gap_duration)
        
        # 3. 准备文字和临时文件
        text = sub.text.replace('\n', ' ') # 去除换行符
        if not text.strip():
            # 如果是空字幕，直接填静音并跳过
            final_track += AudioSegment.silent(duration=target_duration)
            last_end_time_ms = end_ms
            continue
            
        temp_filename = os.path.join(TEMP_DIR, f"{i}.mp3")
        
        # 4. 生成原始语音
        try:
            await generate_raw_audio(text, temp_filename, VOICE)
            raw_audio = AudioSegment.from_mp3(temp_filename)
            
            # 5. 调整时长 (核心逻辑)
            processed_audio = time_stretch(raw_audio, target_duration)
            
            # 6. 拼接到主音轨
            final_track += processed_audio
            
            # 更新进度
            print(f"[{i+1}/{len(subs)}] 处理完成: {text[:15]}... | 时长: {target_duration}ms")
            
        except Exception as e:
            print(f"ERROR 第 {i+1} 行出错: {e}")
            # 出错时用静音填充，保证时间轴不乱
            final_track += AudioSegment.silent(duration=target_duration)

        # 更新指针
        last_end_time_ms = end_ms

    # 清理临时文件
    for file in os.listdir(TEMP_DIR):
        os.remove(os.path.join(TEMP_DIR, file))
    os.rmdir(TEMP_DIR)

    # 导出最终文件
    print(f"正在导出 MP3: {OUTPUT_FILE} ...")
    final_track.export(OUTPUT_FILE, format="mp3")
    print("全部完成！")

if __name__ == "__main__":
    asyncio.run(main())