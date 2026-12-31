# Fundamental Sans

The default font of [FundamentalOS](https://github.com/FundamentalOS), drawn from [Inter](https://github.com/rsms/inter) 4.1.
Latin, Greek and Cyrillic, upright and italic.

| Axis | | Range | Default |
| --- | --- | --- | --- |
| `opsz` | optical size | 14–32 | 14 |
| `wght` | weight | 100–900 | 400 |
| `ROND` | roundness of the ends and outer corners | 0–100 | 0 |
| `wdth` | width, in percent, roughly; so far only of the figures and the colon, upright only | 33–150 | 100 |

## Layout

- `sources/roman`, `sources/italic`: the masters (UFO), a designspace and the OpenType features for each
- `tools/build.py`: makes the variable fonts
- `tools/check_*.py`: checks of a build

## Build

With Python 3.12 and [uv](https://docs.astral.sh/uv/):

    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt
    mkdir -p build
    .venv/bin/python tools/build.py sources/roman build/FundamentalSans.ttf
    .venv/bin/python tools/build.py sources/italic build/FundamentalSans-Italic.ttf

## Licence

[SIL Open Font License 1.1](OFL.txt). Based on Inter, Copyright (c) 2016 The Inter Project Authors.
