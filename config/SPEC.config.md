# Configuration specification

## Overview

`config` owns centrally defined runtime defaults, shared visual roles and installed data files. These resources resolve beside the installed Python package, independently of the launch working directory.

## Shared settings and data

Keep dimensions, gutter minima, tab/wheel/input timings, compiler defaults and limits, export filename patterns, shortcut reference text, semantic styles, foreground/background colors, brightness and bold/dim attributes in `settings.py`. The terminal and UI consume semantic roles rather than scattering palette constants. Use a slightly dimmed `CONTENT` foreground for ordinary pane text, brighter than disabled controls and comments but below full white. Syntax colors are centrally defined; the matching bracket and semicolon are bold full white. Active/inactive header and gutter backgrounds use xterm 256-color indices 236 and 234, with legible 16/8-color fallbacks.

Store the initial and Reset template in `template.cpp`, preserving the following text and indentation; expose `TEMPLATE_SOURCE_PATH` and a read helper:

```cpp
#include <cstdint>
#include <iostream>

int main() {
    std::cout << "starting execution..." << '\n';

	std::cout << '\n' << "execution complated" << '\n';
}
```

`includes.csv` is UTF-8 with `category,include,description`, unique names without angle brackets, descriptions of at most 32 characters, and categories `numerics`, `strings`, `STL`, `IO`. Expose a validated getter. `assembly_comments.csv` is UTF-8 with `instruction,comment`, unique lowercase x86 AT&T mnemonics and descriptions of 32–64 characters. Expose its path and annotation limits for [asm_display](../asm_display/SPEC.asm_display.md). Install all four data files beside `settings.py`.

Store the calculator template in `bitcalc_template.cpp` with placeholders for nine unsigned 64-bit register literals (a through h, then r) and user statements; emit nine labeled binary rows in that order. Expose its path and read helper. Define shared BIT_ZERO (dim) and BIT_ONE (full white) styles, selection variants that preserve these foreground tones, and register names/width in settings.
