# Loaf Achieved

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/kimikuman12/loaf-achieved/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/kimikuman12/loaf-achieved/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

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
