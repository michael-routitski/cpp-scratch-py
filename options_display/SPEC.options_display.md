# Compiler options display specification

## Overview

`options_display` turns compiler inventory and selection into the default single-line modal footer's compiler listings and option controls.

## Controls and states

Show `Compiler:` and available GCC entries followed by Clang entries, a literal `|`, then `[x]`/`[ ]` options `-O0`, `-O1`, `-O2`, `-O3`, `-Os`, `-g` in that order. Do not add a separate compiler-options label. Exactly one driver is selected where available; unavailable families appear as disabled entries. During discovery show `Compiler: detecting... | detecting...`; when both are absent show disabled families and `| unavailable`. Distinguish duplicate displayed versions by executable basename and, if needed, path.

`view.py` exposes each control's label, checked and enabled state, and action ID. Use the fixed inactive-header footer background; focus does not alter this background. F2 selects this footer mode; F1/F3 are handled by [application](../application/SPEC.application.md). Driver discovery, selection and per-family flag rules belong to [compiler](../compiler/SPEC.compiler.md).
