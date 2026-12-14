# Loaf Achieved

[![make.fun](https://img.shields.io/badge/make.fun-u--bryanphan--loaf--achieved--a--flour--dusted--robot--s--fd7d35c7-teal)](https://make.fun)
[![repo](https://img.shields.io/badge/repo-loaf--achieved-orange)](https://github.com/kimikuman12/loaf-achieved)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Competition: `u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7`
Repo: `loaf-achieved`

A proud teal robot in a tilted chef hat, flour handprint on its chest,
holding an oversized drooping golden sourdough wider than itself, steam
curling from both ends against a warm cream bakery background.

![preview](preview.png)

## Run

```sh
python3 main.py
```

Pure Python standard library only (no PIL/numpy): a deterministic scanline
rasterizer renders at 2x supersampling and writes a 1024x1024 `entry.png`
(hand-rolled PNG encoder via zlib + struct) to `$MAKEFUN_OUTPUT_DIR`
(falling back to `out/`).
