---
name: project-init
description: Step 1. Create a new teaching vault with folders, guidelines and version history. Use when the user wants to start, set up or initialize a vault, or opens this project for the first time.
---

Follow `docs/AGENT-CONTRACT.md` for shared agent rules.
# Set up a vault

Speak the user's language, in plain words. They may have no IT experience: run commands yourself, and don't mention Git, Python or IDs unless asked.

1. Check `uv --version` and `git --version`. If one is missing, explain it in one sentence ("a free helper andrea needs"), ask, then install it:

   ```
   # Windows
   winget install --id astral-sh.uv -e
   winget install --id Git.Git -e
   # Mac
   curl -LsSf https://astral.sh/uv/install.sh | sh
   xcode-select --install
   # Linux: Git comes from the system's package manager
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   If a command is still not found afterwards, ask the user to close and reopen the app, then say "continue". If the computer blocks installation, tell them what to ask their IT support for. Don't work around it.
2. Run `uv run engine/andrea.py status`. The first run downloads what andrea needs and can take a few minutes. If a vault already exists, show its next step instead of creating another, unless the user wants a new one.
3. Take what the user already gave, for example from the first prompt in `README.md`. Ask in one message only for what is missing of: subject, learners (age or level), language of the lessons. Suggest a vault name if none was given. Don't ask for the optional details.
4. Run:
   `uv run engine/andrea.py init "vaults/<name>" --title "<title>" --subject "<subject>" --audience "<learners>" --language "<language>"`
5. If the user doesn't use English, translate the text in `START-HERE.md`, `Guide/*.md` and `2-Knowledge/Map.md`. Keep file names, folder names and links unchanged.
6. Replace "(to confirm)" in `Guide/Teaching-profile.md` with any lesson length, exam format or class needs the user gave. If they wrote anything that identifies a pupil, leave it out and say why. Then run `save "vaults/<name>" "Guidelines ready"`.
   If the user supplies a reviewed Markdown file of their own teaching guidelines and asks to use it, run `profile-import "vaults/<name>" "<file>"`; review `Guide/Teaching-notes.md` with them, then save. It is editable and import will not replace existing notes. Do not copy pupil personal information.
7. Finish by telling the user:
   - the full path of `1-Materials`, where their files go
   - what to add first: main book or chapters, syllabus, one good lesson, one past exam
   - not to add pupils' personal data, and that passages from their files are sent to the AI service they are using
   - to keep their own copy of the originals
   - to say "Prepare my materials" when ready
   - that next time they can open the vault folder itself in Claude Code or Codex

Never initialize a folder that already has files. The engine refuses; don't work around it.
