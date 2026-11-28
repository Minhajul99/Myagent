# Local Agent: Tasks

Current status of the project. `plan.md` describes the design; this file records what is being done.

**How to use it**
- Keep only one or two items under **Now**.
- When an item is finished and verified, tick it and move it to **Done** with the date.
- Add new ideas to **Backlog**, not to **Now**.

---

## Now: Lesson 8 (PDF reading)

- [x] Chat test with `python -m agent.main --no-shell` (`qwen3:14b`, 2026-11-27)
  - [x] Page count and title of `lecture.pdf`: correct
  - [x] Summary of pages 1 to 5 with page citations: correct
  - [x] Question about hubs and authorities: **failed**, claimed the topic is absent (it is on pages 21 to 25)
  - [x] Create `study_sheet.md` from pages 1 to 10: one error (page 10 condition "of size two or greater" dropped)
- [x] Compare cited claims against the PDF
- [x] 2026-11-27: added `search_pdf`; `search_files` now reports that it skips PDFs
- [x] Rerun the hubs and authorities question (2 runs): found the topic both times, read pages 21 to 22 only, cited p. 21 for definitions that are on p. 22
- [x] 2026-11-27: tested `qwen3-8b-long` (9.8 GB, `100% GPU`, context 32768). It read pages 21 to 25 and got the equations right, but misstated page 25 and misplaced some citations
- [x] Confirmed `--no-shell` removes `run_command` from the tool list
- [x] Removed the Qwen2.5 model to free disk space
- [ ] Commit and push Lesson 8

## Next

- [ ] Lesson 9: handle a full context (trim old messages)

## Backlog

- [ ] Show the full content, not an 800-character preview, before approving a write
- [ ] Save chat history to disk
- [ ] Write `README.md` (install and run steps)
- [ ] Update `plan.md` to match the current code
- [ ] OCR for scanned PDF pages
- [ ] Backend for OpenAI-compatible servers (LM Studio, llama.cpp)
- [ ] Prompted-JSON fallback for models without tool support

## Known issues

- Small models sometimes stop after reading one file, or invent details.
- `search_pdf` matches word forms literally: "hubs" does not match "hub", so related pages can be missed.
- Page citations can be off by a page. Check them.
- Chat history is never trimmed. One large `read_pdf` result uses about 2,500 of the 8,192 context tokens.
- `run_command` is not sandboxed. Its protection is the y/N prompt, or `--no-shell`.

---

## Done

- [x] Lesson 1: Ollama installed, `qwen3:8b` running on the GPU, first Python call
- [x] Lesson 2: tool calling
- [x] Lesson 3: agent loop; added `search_files`
- [x] Lesson 4: chat memory, `write_file` and `run_command` with confirmation and preview
- [x] Lesson 5: package structure, `models.yaml`, backend interface
- [x] Lesson 6: tool-call test (`qwen3:8b`, `qwen3:14b`, Qwen2.5 7B from Hugging Face: 9/9 each)
- [x] Lesson 7: workspace sandbox (`tests/sandbox_check.py`: 7/7)
- [x] First push to GitHub (commit `174dca3`)
- [x] 2026-11-27, Lesson 8 code: `pypdf`, `pdf_info`, `read_pdf`, prompt update, `qwen3-8b-long`; direct tool test passed
