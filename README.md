# Caught Red-Pawed

[![make.fun](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/c/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/WuYuanJie-211/red-pawed-1225/rank.svg)](https://make.fun/c/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/WuYuanJie-211/red-pawed-1225/reward.svg)](https://make.fun/c/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

A huge wide-eyed dog sits beside the wrecked Christmas dinner table, one
gravy-soaked paw still planted on the bitten turkey, gravy on its chin, a
Brussels sprout stuck to its ear and a trail of gravy pawprints leading
straight to the suspect. Its defence, in full: "I WAS FRAMED."

`main.py` is pure Python standard library (no Pillow, no numpy): it draws the
whole 1024x1024 scene procedurally at 2x, box-downsamples for smooth edges,
encodes the PNG by hand with `zlib`/`struct`, and writes `/output/entry.png`
(mode 0644, deterministic, runnable from any working directory).
