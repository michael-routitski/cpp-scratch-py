# Tools display specification

## Overview

`tools_display` switches between Includes (default) and Bit Calc; each keeps independent session state. Includes prepares the scrollable, categorized reference of headers not currently included in Source, and exposes filter and insertion actions through platform-neutral controls.

## Catalog and presentation

Read the validated `config/includes.csv` reference through the settings getter. Its categories are `numerics` for numeric types/operations, `strings` for strings/conversion, `STL` for containers, algorithms and templates, and `IO` for stream and POSIX file/socket/shared-memory APIs. Descriptions are at most 32 characters. Show all categories initially; category buttons filter the list and mark the selected category with an asterisk. Selecting it again clears the filter.

Hide headers named by actual source include directives, including quoted names. Refresh after source edits, Reset, Clear, Undo and Redo. Sort filtered names in case-sensitive lexical order before calculating selection and visible rows. Render each row with a numbered active/inactive gutter, magenta `<name>`, and shared `CONTENT` marker/padding/description. Compute the maximum name width in the filtered list and pad so descriptions start in one column. Clip each row and scroll with keyboard or mouse wheel; apply shared overflow dimming.

## Interaction and files

`includes_view.py` owns category controls, filtered data, selected entry and scrolling. Up/Down and Page Up/Down move selection; Enter/Space activates the selected entry. Tab switches between list and second-row tool/filter controls; Left/Right and Enter/Space choose a category. The first click on a row while another pane has focus only activates Includes; a subsequent click inserts that row's header. Only actual entries can insert. Delegate insertion and undo to [code_editor](../code_editor/SPEC.code_editor.md); insertion is ignored while Mirror is connected.

## Bit Calc

The second header row offers [Includes] and [Bit Calc] (active mode marked with an asterisk), followed by category filters or [Reset Vars] and [Run]. Retain the Tools resize and maximize controls. The calculator is a working memory display with five 64-bit MSB-first boolean arrays named a, b, c, d, r. Each row shows eight groups of eight digits separated by single spaces; zero is dim, one full white. Clicking an actual bit toggles it (not separators or labels). a–d each offer dimmed [X], [<<], [>>], [<<8], [>>8] and [|0x7F] controls. They clear the register; shift left or right by one bit; shift left or right by eight bits; or set its lowest eight bits to ones, respectively. Shifts are logical with zero fill. r is read-only in the UI, but assignable in C++. Reset Vars zeros all five without changing expression. Preserve all values and text across tool switches and resize, not across restarts.

Below memory, a noneditable Expression: label precedes an independent multiline C++ statement editor. No separate result row; diagnostics appear below the expression only when available. Tab cycles memory, expression and toolbar; arrows scroll memory horizontally/vertically, wheel scrolls the body without moving the caret, expression supports normal navigation, editing, history and clipboard. Click visible expression rows to place caret. Never wrap binary rows. Keep all content accessible through scrolling and maximization, including narrow terminals. F5 runs Bit Calc while any of its regions has focus. Mode selection is locked during a calculator run, as are memory and expression edits; navigation and resizing remain responsive.

Generate C++ from the external template and current register values, using the current compiler. Preserve inputs whose identifiers occur as C++ tokens in the statement editor; initialize each unreferenced register to zero at the start of every run. Ignore identifier-like text in comments and string/character literals when deciding involvement. This clears stale outputs such as r on a later run that only assigns c. Publish all five registers together after successful execution and strict protocol validation. Errors leave all five unchanged; show diagnostics in the calculator and do not change the main output. A run is never concurrent with a Source run.

`view.py` owns mode selection and delegates to `includes_view.py` and `bitcalc_view.py`. `bitcalc.py` owns register state, source generation and immutable results/protocol parsing; `bitcalc_view.py` owns platform-neutral rendering, scrolling, cursor and hit regions.
