# Local Agent: Tasks

Current status of the project. `plan.md` describes the design; this file records what is being done.

**How to use it**
- Keep only one or two items under **Now**.
- When an item is finished and verified, tick it and move it to **Done** with the date.
- Add new ideas to **Backlog**, not to **Now**.

---

## Now: Lesson 13 (OpenAI-compatible backend)

- [x] 2026-12-10: `backend: openai` (`openai_backend.py`, `schema.py`); `openai_backend_check` 14/14; `tool_call_check --model qwen3-8b-openai` 9/9 through Ollama's `/v1`; a two-question PDF chat worked. The Ollama backend still passes after the refactor
- [ ] Try it with LM Studio or llama.cpp `llama-server` (neither is installed)

## Next

- [ ] Test `fetch_page` (Obscura was not found on `PATH`)

## Backlog

- [ ] Update `plan.md` to match the current code
- [ ] OCR for scanned PDF pages
- [ ] Prompted-JSON fallback for models without tool support

## Known issues

- Small models sometimes stop after reading one file, or invent details.
- `search_pdf` matches singular and plural only: irregular plurals ("matrices") and other word forms can be missed.
- Page citations can be off by a page. Check them.
- Trimmed history is invisible to the model, so long documents need a larger context.
- Saved chats in `chats/` are unencrypted text and include file contents. Never commit them.
- `run_command` is not sandboxed. Its protection is the y/N prompt, or `--no-shell`.
- `fetch_page` goes online. Its protection is the y/N prompt, or `--no-web`.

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
- [x] 2026-11-27, Lesson 8: `pypdf`, `pdf_info`, `search_pdf`, `read_pdf`, `qwen3-8b-long`; pushed (commit `480f50f`)
  - Chat tests: page count and 5-page summary correct. First hubs question failed; fixed with `search_pdf`
  - Study sheet had one error (page 10 condition "of size two or greater" dropped)
  - `qwen3-8b-long` runs at `100% GPU` with 32,768 context, but misstated page 25
  - Removed the Qwen2.5 model to free disk space
- [x] 2026-11-27, Lesson 9: history trimming (commit `8bee0f7`); `memory_check` 9/9 and trimming demo passed
- [x] 2026-11-29: keep `fetch_page` (`agent/tools/web.py`)
- [x] 2026-11-29: `--no-web` option; the startup tool list was checked with each flag combination
- [x] 2026-11-29, Lesson 10: saved and resumable chats; `history_check` 12/12 and a chat survived a restart (tested 2026-11-27)
- [x] 2026-11-29: pushed Lessons 9 and 10, `fetch_page`, `--no-web` and the README. The Lesson 10 code and `--no-web` are in commit `31d0a7e`, although its message says `docs`
- [x] 2026-11-29: converted `README.md` from UTF-16 to UTF-8 so Git shows its changes as text
- [x] 2026-12-10, Lesson 11: README written (2026-11-29) and checked. PDF example and `--chats` worked; `sandbox_check` 7/7, `memory_check` 9/9, `history_check` 12/12, `pdf_search_check` 12/12, `tool_call_check --model qwen3-8b` 9/9 (`100% GPU`). Install steps not re-run on a clean PC
- [x] 2026-11-29: `search_pdf` matches singular and plural; `pdf_search_check` 12/12, and "hubs authorities" now finds pages 21 to 25 of `lecture.pdf` (was 21 and 22). Not yet tried in a chat
- [x] 2026-12-10, Lesson 12: full write preview, or a diff for an overwrite; control characters shown as escapes in prompts and replies; `write_preview_check` 13/13; chat test with `qwen3-14b` passed (commit `a201218`)
