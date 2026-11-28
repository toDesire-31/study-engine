# Study Engine

An active-recall drill + study-guide builder for nursing school (works for any class).
This repo holds the **engine only**: templates, build scripts and specs. It contains no
course questions, slides or textbook content. You bring your own question files.

## What's here
| File | What it does |
|---|---|
| `drill-template.html` | The drill page (cross-out, exam mode, misses, spaced review). Items are injected at `/*__ITEMS__*/`. |
| `guide-shell.html`, `build-guide.py` | Study-guide page + builder |
| `app-shell.html`, `app-themes.js`, `build-app.py` | One app that holds every drill and guide |
| `build-drill.py`, `build-exam.py`, `build-carry.py` | Build one exam / a cumulative final |
| `qrules.py`, `lenspread.py` | Question-quality checks (answer-length spread etc.) |
| `whiteout.py`, `autowo.py`, `extract-figs.py`, `add-figs.py` | Picture "Quiz me" boxes and figure tools |
| `DRILL BEHAVIOUR SPEC.txt`, `NGN MODULE.txt`, `DRILL PROMPT*.txt` | How the drill must behave; prompts for making items with an AI |
| `DRILL PROMPT - free Claude.txt`, `GUIDE PROMPT - free Claude.txt` | Free-plan short prompts: a 15-question drill and a study guide for one topic |

## Free plan (no Claude Code)
Use the two short prompts, one topic at a time, each in its OWN chat:
1. New chat: paste `DRILL PROMPT - free Claude.txt` + your notes for one topic. Say "more" for 15 more.
2. New chat: paste `GUIDE PROMPT - free Claude.txt` + the same notes.
Every reply re-reads the whole chat, so one long chat uses up free limits fast. If you hit the limit mid-drill, tap "Copy my misses", start a new chat and paste the drill prompt, your notes and the misses.

## Rules the engine follows
- Questions come only from your own course materials.
- Every wrong option is a real distractor with its own "why this is wrong" line.
- Format fits content: sequence = ordering, list = select-all, fact = 4-option MC.

## License
MIT. Use it, change it, share it. Do not upload copyrighted course material into a public fork.
