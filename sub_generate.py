import sys
import os
import subprocess, json
import time
from faster_whisper import WhisperModel

duration_list = {}
total_duration = 0
bar_size = 10

def main():
    global total_duration
    global duration_list
    model_size = "large-v3-turbo"
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=6)

    target_dir = input("What's the target directories? \nUsage: dir1, dir2, ...\n").split(",")

    for dir in target_dir:
        dir = dir.strip().strip("\"")
        if os.path.isdir(dir):
            for root, _, files in os.walk(dir):
                for file in files:
                    _, ext = os.path.splitext(file)
                    if is_ext_legit(ext):   
                        full_path = os.path.join(root, file)
                        print(full_path)
                        temp_dur = get_duration_ms(full_path)
                        total_duration += temp_dur
                        duration_list[full_path] = temp_dur
        elif os.path.isfile(dir):
            title, ext = os.path.splitext(file)
            if is_ext_legit(ext):
                temp_dur = get_duration_ms(dir)
                total_duration += temp_dur
                duration_list[full_path] = temp_dur

                        
    for dir in target_dir:
        dir = dir.strip().strip("\"")
        if os.path.isdir(dir):
            # root = path to file, file = title of the file with ext
            for root, _, files in os.walk(dir):
                for file in files:
                    #name and extension seperation
                    title, ext = os.path.splitext(file)
                    #check if we want to work on the file
                    if is_ext_legit(ext):
                        iterate(model, root, file, title)
        elif os.path.isfile(dir):
            root, file = os.path.split(dir)
            title, ext = os.path.splitext(file)
            if is_ext_legit(ext):
                iterate(model, root, file, title)
        else:
            style()
            print(f"{dir}1 was not found.")


def iterate(model, root, file, title):
    global total_duration
    global duration_list
    full_path = os.path.join(root, file)
    worked_duration = 0
    #create generator with the whole path + file name + extension
    segments, info = model.transcribe(full_path, beam_size=5, vad_filter=True)
    #create subtitle title with language code
    subtitle_title = os.path.join(root, title + "." + info.language + ".srt")
    #create temporary file with file path and title withot ext
    temp_path = os.path.join(root, title + ".srt.tmp")
    #if subtitle we are going to create doesnt already exist
    if not os.path.exists(subtitle_title):        
        style()
        print(f"For the file {file} detected language {info.language} with probability {info.language_probability:.03f}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        with open(temp_path, "w", encoding="utf-8") as f:
            time_start = time.time()
            counter = 1  
            try:
                for segment in segments:
                    segment_start_counter = segment.start * 1000
                    start = format_time(segment.start)
                    end = format_time(segment.end)
                    item_bar = int((segment_start_counter / duration_list[full_path]) * bar_size)
                    list_bar = int(((segment_start_counter + worked_duration) / total_duration) * bar_size)
                    print(f"{counter:-5d} segments extracted. {(counter / (time.time() - time_start)):.02f} s/s. Item bar: [{"#" * item_bar}{"-" * (bar_size - item_bar)}] List bar: [{"#" * list_bar}{"-" * (bar_size - list_bar)}]", end="\r", flush=True)
                    #write the srt file
                    f.write(f"{counter}\n{start} --> {end}\n{segment.text.strip()}\n\n")
                    counter += 1
            finally:
                print()
        print(f"Created {subtitle_title}.")
        worked_duration += duration_list[full_path]
        os.rename(temp_path, subtitle_title)
    else:
        style()
        print(f"{subtitle_title} already exists.")


def format_time(time):

    total_ms = time * 1000

    milisecond = total_ms % 1000
    total_second = total_ms // 1000
    second = total_second % 60
    total_minute = total_second // 60
    minute = total_minute % 60
    hour = total_minute // 60
    
    return(f"{int(hour):02d}:{int(minute):02d}:{int(second):02d},{int(milisecond):03d}")


def is_ext_legit(ext):
    if ext in (".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"):
        return True
    else:
        return False
    
def style():
    print("\n\n")
    print("/\\" * os.get_terminal_size().columns)
    print("\n\n")

def get_duration_ms(full_path):
    result = subprocess.run(
        [
            "C:\\yt-dlp\\ffprobe.exe",
            "-v", "quiet",
            "-print_format",
            "json", "-show_format",
            full_path
        ],
        capture_output=True,
        text=True,
        encoding="utf-8"
    )
    data = json.loads(result.stdout)
    duration_s = float(data["format"]["duration"])
    return int(duration_s * 1000)

main()