import sys, os, glob, argparse, ctranslate2, pysubs2, time
import subprocess, json
from faster_whisper import WhisperModel
from deepmultilingualpunctuation import PunctuationModel

class Formatter(argparse.RawDescriptionHelpFormatter, argparse.ArgumentDefaultsHelpFormatter):
    pass


class Duration():
    def __init__(self):
        self._duration_list = {}
        self._total_duration = 0
        self._worked_duration = 0
    

    @property
    def total_duration(self):
        return self._total_duration
    

    @property
    def worked_duration(self):
        return self._worked_duration
        

    @property
    def duration_list(self):
        return self._duration_list
    

    def add_entry(self, path, duration):
        self.duration_list[path] = duration
        self._total_duration += duration


    def add_worked(self, path):
        self._worked_duration += self.duration_list[path]
    

MODELS = [
"tiny",
"tiny.en",
"base",
"base.en",
"small",
"small.en",
"medium",
"medium.en",
"large-v1",
"large-v2",
"large-v3",
"large-v3-turbo",
"distil-large-v2",
"distil-large-v3",
"distil-medium.en",
"distil-small.en"
]

CPU_COMPUTE_TYPES =[
"float32",
"int8",
"int8_float32",
"int16"
]

GPU_COMPUTE_TYPES =[
"float16",
"int8_float16",
"int8_float32",
"bfloat16",
"float32",
"int16"
]


def main():    
    d = Duration()
    parse, args = parse_args()
    validate(parse, args)
    list_time_start = time.time()

    
    model_source = args.model_path if args.model_path else args.model
    model = WhisperModel(model_source, device=args.device, compute_type=args.compute_type,
                        cpu_threads=args.cpu_threads, device_index=args.gpu_index)
    punctuation = PunctuationModel() if args.extra_punctuation else None

    #collect length info for the progression bars
    if not args.quiet:
        for dir in args.files:
            dir = dir.strip().strip("\"")
            if os.path.isdir(dir):
                for root, _, files in os.walk(dir):
                    for file in files:
                        _, ext = os.path.splitext(file)
                        if is_ext_legit(ext):   
                            full_path = os.path.join(root, file)
                            temp_dur = get_duration_ms(full_path)
                            d.add_entry(full_path, temp_dur)
            elif os.path.isfile(dir):
                root, ext = os.path.splitext(dir)
                if is_ext_legit(ext):
                    temp_dur = get_duration_ms(dir)
                    d.add_entry(dir, temp_dur)
                    
    for dir in args.files:
        if os.path.isdir(dir):
            # root = path to file, file = title of the file with extension
            #iterate over the directory to find all the video files
            for root, _, files in os.walk(dir):
                for file in files:
                    #name and extension seperation
                    title, ext = os.path.splitext(file)
                    #check if the file is a video file
                    if is_ext_legit(ext):
                        iterate(model, root, file, title, args, punctuation, d, list_time_start)
        elif os.path.isfile(dir):
            root, file = os.path.split(dir)
            title, ext = os.path.splitext(file)
            if is_ext_legit(ext):
                iterate(model, root, file, title, args, punctuation, d, list_time_start)
        else:
            log(args.quiet, style())
            log(args.quiet, f"{dir} was not found.")


def iterate(model, root, file, title, args, punctuation, d, list_time_start):
    full_path = os.path.join(root, file)
    
    if not(bool(glob.glob(os.path.join(root, glob.escape(title) + ".*.subGen." + args.task + "." + args.subtitle_format)))):
        file_time_start = time.time()
        #create generator with the whole path + file name + extension
        segments, info = model.transcribe(full_path, beam_size=args.beam_size, vad_filter=args.no_vad, task=args.task, word_timestamps=True)
        #create subtitle title with language code
        language_code = "en" if args.task == "translate" else info.language
        subtitle_title = os.path.join(root, title + "." + language_code + ".subGen." + args.task + "." + args.subtitle_format)
        #create temporary file with file path and title withot ext
        temp_path = os.path.join(subtitle_title + ".tmp")
        #if subtitle we are going to create doesnt already exist
            
        log(args.quiet, style())
        log(args.quiet, f"Detected language \"{info.language}\" for file {title} with probability {info.language_probability:.03f}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        with open(temp_path, "w", encoding="utf-8") as f:
            time_start = time.time()
            counter = 1  
            item_bar = 0
            list_bar = 0
            if not args.quiet:
                print("\n" * 6, end="", flush=True)
        
            for segment in segments:
                start = format_time(segment.start)
                end = format_time(segment.end)
                if not args.quiet:
                    bar_size = int(os.get_terminal_size().columns / 3) if sys.stdout.isatty() else 80
                    segment_start_counter = segment.start * 1000    
                    item_bar = int((segment_start_counter / d.duration_list[full_path]) * bar_size)
                    list_bar = int(((segment_start_counter + d.worked_duration) / d.total_duration) * bar_size)
                    item_prc = (segment_start_counter / d.duration_list[full_path] * 100)
                    list_prc = ((segment_start_counter + d.worked_duration) / d.total_duration * 100)
                    
                    #print progression bars
                    file_eta = f"{format_time((1 - segment_start_counter / d.duration_list[full_path]) * ((time.time() - time_start) / (segment_start_counter / d.duration_list[full_path])))}" if segment_start_counter > 0 else "..."
                    list_progress = (segment_start_counter + d.worked_duration) / d.total_duration
                    list_eta = format_time((1 - list_progress) * ((time.time() - time_start) / list_progress)) if list_progress > 0 else "..."

                    #segments extracted for file
                    print(f"\033[6A\r\033[K{counter} segments extracted.", end="\n", flush=True)
                    #segments per second for file
                    print(f"\033[K{counter / (time.time() - time_start):.2f} segments/sec", end="\n", flush=True)
                    #time spent for file | time left for file 
                    print(f"\033[KFile elapsed: {(format_time(time.time() - file_time_start)).split(',')[0]} | ETA: {file_eta.split(',')[0]}", end="\n", flush=True)
                    #item progress bar
                    print(f"\033[KFile Progress: [{'#' * item_bar}{'-' * (bar_size - item_bar)}] {item_prc:.2f}%", end="\n", flush=True)
                    #time spent for list | time left for list
                    print(f"\033[KProcess elapsed: {(format_time(time.time() - list_time_start)).split(',')[0]} | ETA: {list_eta.split(',')[0]}", end="\n", flush=True)
                    #progression bar for list
                    print(f"\033[KProcess Progress: [{'#' * list_bar}{'-' * (bar_size - list_bar)}] {list_prc:.2f}%", end="\n", flush=True)

                #write the srt file
                if args.extra_punctuation and segment.text.strip()[-1] not in (".", ",", "!", "?"):
                    segment.text = punctuation.restore_punctuation(segment.text)
                f.write(f"{counter}\n{start} --> {end}\n{segment.text.strip()}\n\n")
                counter += 1
        
        if not args.quiet:
            d.add_worked(full_path)
        subs = pysubs2.load(temp_path, format_="srt")
        print(f"{title} completed.")
        subs.save(subtitle_title, format_=args.subtitle_format, encoding="utf-8")
        log(args.quiet, f"Created {os.path.basename(subtitle_title)}.")
        try:
            os.remove(temp_path)
        except OSError as e:
            print(f"Could not remove temp file {temp_path}: {e}")           

    else:
        d.add_worked(full_path)
        log(args.quiet, style())
        log(args.quiet, f"Subtitle file for {title} already exists. Skipping.")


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
    return(f"\n\n{'-' * os.get_terminal_size().columns if sys.stdout.isatty() else 80}\n\n")


def get_duration_ms(full_path):
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "quiet",
                "-print_format",
                "json", "-show_format",
                f"{full_path}"
            ],
            capture_output=True,
            text=True,
            encoding="utf-8"
        )
        data = json.loads(result.stdout)
        duration_s = float(data["format"]["duration"])
        return int(duration_s * 1000)
    except KeyError:
        print(f"Cannot read file {full_path}.")
        return 0
    except FileNotFoundError:
        print("ffprobe couldnt be found, you can avoid this error by running in quiet")
        sys.exit()
    except json.JSONDecodeError:
        print(f"Could not read duration for {full_path}, skipping.")
        return 0


def log(quiet, text, **kwargs):
    if not quiet:
        print(text, **kwargs)


def validate(parse, args):
    if args.device == "auto":
        args.device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"

    if args.compute_type == "auto":
        args.compute_type = "float16" if args.device == "cuda" else "int8"

    valid = GPU_COMPUTE_TYPES if args.device == "cuda" else CPU_COMPUTE_TYPES
    if args.compute_type not in valid:
        parse.error(f"device and compute type must be compatible. see compatibility options, CPU={CPU_COMPUTE_TYPES}, GPU={GPU_COMPUTE_TYPES}")

    if args.cpu_threads < 1:
        parse.error(f"--cpu-threads must be between 1 and {os.cpu_count()}, got {args.cpu_threads}")
    
    if args.beam_size < 1:
        parse.error("beam size must be larger than 0")

    if not isinstance(args.gpu_index, (int, list)):
        parse.error("gpu index can only be either a number \"0\" or a list \"[0, 1]\"")


def parse_args():
    parse = argparse.ArgumentParser(
        description="sub-Gen",
        formatter_class=Formatter,
        usage=f"sub-Gen [options] [file paths/ directories]",
        epilog=f"available models:\n{MODELS}\n\n\ndevice/computing type compatibility:\nCPU={CPU_COMPUTE_TYPES}\nGPU={GPU_COMPUTE_TYPES}"
    )
    parse.add_argument("files", nargs="+", help="directories or files to process")
    parse.add_argument("--quiet", "-q", action="store_true", help="to print progress on terminal or not")
    parse.add_argument("--model", "-m", choices=MODELS, default="large-v3-turbo",metavar="MODEL" ,help=f"the model to use")
    parse.add_argument("--task", "-t", choices=["transcribe", "translate"], default="transcribe", help="task to proceed")
    parse.add_argument("--device", "-d", choices=["cpu", "cuda", "auto"], default="auto", help="device to run the model on")
    parse.add_argument("--compute-type", "-ct", choices=GPU_COMPUTE_TYPES + CPU_COMPUTE_TYPES, default="auto", metavar="Copute Type", help="the compute type for model to use")
    parse.add_argument("--cpu-threads", "-c", type=int, default=int(os.cpu_count()/2), help="amount of threads for cpu to use")
    parse.add_argument("--gpu-index", "-g", default=0, help="index of gpus to use")
    parse.add_argument("--no-vad", "-nv", action="store_false", help="deactivates voice activity detection feature")
    parse.add_argument("--model-path","-p" ,default=None, help="the path to the model (it will overwrite name if both are present)")
    parse.add_argument("--beam-size", "-b", type=int ,default=5, help="beam size")
    parse.add_argument("--subtitle-format", "-s", type=str, default="srt", choices=["srt", "ass", "ssa", "vtt"], help="subtitle format to be translated")
    parse.add_argument("--extra-punctuation", "-ep", action="store_true", help="supports punctuation using a punctuation model")


    return parse, parse.parse_args()  

main()