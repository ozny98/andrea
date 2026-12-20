# andrea

Turn your own books and handouts into lessons and exams by asking in plain language. Works with Claude Code and Codex.

> **Version 0.2, early.** See [what is tested](docs/DESIGN.md#what-is-tested). Always review lessons and exams before using them.

## Start
You need Claude Code or Codex. The assistant checks for the two free helpers it needs, and asks before installing them.

1. Open this folder in Claude Code or Codex.
2. Say **"Set up my vault."** Answer three questions.
3. Put your files in the `1-Materials` folder it shows you, then say **"Prepare my materials."**
4. Ask for what you need:
   - "Create a 45-minute lesson on fractions for 12-year-olds."
   - "Create a one-hour exam on chapters 2 and 3, with solutions."
   - "Make question 4 easier."
   - "Approve it and give me the Word version for pupils."

Not sure what to do? Say **"What's next?"** If something goes wrong: **"Go back to the last milestone."**

Obsidian is optional. Open the vault folder in it for a nicer view of notes and links.

## Your files
- They stay on your computer, but passages the assistant reads are sent to the AI service you use.
- Don't add pupils' personal data. Check that you may use copyrighted materials this way.
- Versions don't include your original files. Keep your own copy.

## Built on existing tools
andrea reuses good work by others instead of rebuilding it. See [what it uses](wheels/README.md).

## For developers
[Design and limits](docs/DESIGN.md) · [Agent contract](docs/AGENT-CONTRACT.md) · [Audit](docs/AUDIT.md) · [Roadmap](docs/ROADMAP.md). No license has been chosen yet; pick one before making this public.
