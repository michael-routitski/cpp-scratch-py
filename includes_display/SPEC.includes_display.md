# Includes display specification

## Overview

`includes_display` prepares the scrollable, categorized reference of headers not currently included in Source, and exposes filter and insertion actions through platform-neutral controls.

## Catalog and presentation

Read the validated `config/includes.csv` reference through the settings getter. Its categories are `numerics` for numeric types/operations, `strings` for strings/conversion, `STL` for containers, algorithms and templates, and `IO` for stream and POSIX file/socket/shared-memory APIs. Descriptions are at most 32 characters. Show all categories initially; category buttons filter the list and mark the selected category with an asterisk. Selecting it again clears the filter.

Hide headers named by actual source include directives, including quoted names. Refresh after source edits, Reset, Clear, Undo and Redo. Sort filtered names in case-sensitive lexical order before calculating selection and visible rows. Render each row with a numbered active/inactive gutter, magenta `<name>`, and shared `CONTENT` marker/padding/description. Compute the maximum name width in the filtered list and pad so descriptions start in one column. Clip each row and scroll with keyboard or mouse wheel; apply shared overflow dimming.

## Interaction and files

`view.py` owns category controls, filtered data, selected entry and scrolling. Up/Down and Page Up/Down move selection; Enter/Space activates the selected entry. Tab switches between list and filter controls; Left/Right and Enter/Space choose a category. The first click on a row while another pane has focus only activates Includes; a subsequent click inserts that row's header. Only actual entries can insert. Delegate insertion and undo to [code_editor](../code_editor/SPEC.code_editor.md); insertion is ignored while Mirror is connected.
