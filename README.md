# subGen

A command-line batch subtitling tool built on [faster-whisper](https://github.com/SYSTRAN/faster-whisper), which runs on CTranslate2. It generates subtitles from video or audio files.

## Features
- Exposes CTranslate2 options as command-line flags.
- Uses pysubs2 to write subtitles in several formats (SRT by default, ASS and others via `--subtitle-format`).
- Optional punctuation restoration with deepmultilingualpunctuation, since faster-whisper output often lacks punctuation.
- Recurses through every given directory to find media files.
- Shows per-file and whole-list progress with an ETA.
- Writes to `.tmp` files and renames them when finished; leftover `.tmp` files are overwritten.

## Requirements
- Tested on Python 3.14.5 only.
- FFmpeg, including `ffprobe`, must be on your PATH.
- A faster-whisper model, large-v3-turbo by default, is installed from hugging-face unless you point it to your local model using --model-path or -p
```
pip install -r requirements.txt
```

## Usage
```
python sub_generate.py [options] [paths]
```
Options and paths can be mixed, as long as the paths stay together and are not split by an option.

Run `python sub_generate.py --help` for the full flag list.

## Examples
CPU, local model:
```
python sub_generate.py -p "C:\path_to_local_model\faster_whisper_v3" --device cpu --cpu-threads 6 "C:\Immersion\Language Content" "C:\favorite_video.mp4"
```

GPU, quiet, ASS output with punctuation fix:
```
python sub_generate.py faster_whisper_v3 --device cuda --gpu-index 1 "C:\Immersion\Language Content" "C:\favorite_video.mp4" --quiet --extra-punctuation --subtitle-format ass
```

## License
[MIT]