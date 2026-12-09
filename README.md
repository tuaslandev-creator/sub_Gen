# subGen
A command line, batch subtitling tool that uses faster whisper to generate subtitle from videos or sound files.

## Features
- Exposes CTranslate2 options as flags.
- Uses pysubs2 to provide subtitles in several formats. 
- Uses deepmultilingualpunctuation to provide an optional fix to lack of fasterWhisper's punctuation.
- Recurses every given directory to find videos.
- Writes in .tmp files and then renames when finished, the leftover .tmp files are overwritten.

## Requirements and Install
- FFmeg must be on path. 
- Tested on Python 3.x
- pip install -r requirements.txt

## Usage
- python sub_Gen.py [options] [paths]
- options and paths can be one after another as long as the paths are not cut by an option. aka (some options) (all the paths) (some more options)
- Use python sub_Gen.py -h or --help for more info.

## Examples
 - python sub_Gen.py -p "C:\path_to_local_model\faster_whisper_v3" --device cpu --cpu-threads 6  "C:\Immersion\Language Content" "C:\favorite_video.mp4"
 
 - python sub_Gen.py faster_whisper_v3 --device gpu --gpu-index 1  "C:\Immersion\Language Content" "C:\favorite_video.mp4" --quiet --extra-punctuation --subtitle-format ass