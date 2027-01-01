# andrea

Turn your own books and handouts into lessons and exams by asking in plain language. Works with Claude Code and Codex.

> **Version 0.2, early.** See [what is tested](docs/DESIGN.md#what-is-tested). Always review lessons and exams before using them.

**[Guida completa in italiano](docs/GUIDA-ITALIANO.md)** — dal primo archivio alle lezioni, verifiche e schede da stampare.

## Start
You need Claude Code or Codex. The assistant checks for the two free helpers it needs, and asks before installing them.

1. Open this folder in Claude Code or Codex.
2. Copy the first prompt below, fill in the brackets, and send it.
3. Put your files in the `1-Materials` folder it shows you, then say **"Prepare my materials."**
4. Ask for what you need:
   - "Create a 45-minute lesson on fractions for 12-year-olds."
   - "Create a one-hour exam on chapters 2 and 3, with solutions."
   - "Make question 4 easier."
   - "Approve it and give me the Word version for pupils."

### First prompt
Replace the parts in brackets. Leave out any line you don't know yet; the assistant will ask.

```text
Set up my andrea vault.
- Vault name: [e.g. Maths 2nd year]
- Subject: [e.g. mathematics]
- Learners: [age or class, e.g. 12-13 years, 2nd year of middle school]
- Language of lessons and exams: [e.g. Italian]
- Usual lesson length: [e.g. 50 minutes]
- Usual exam: [length and marking scale, e.g. 1 hour, marks out of 10]
- Class needs, without names: [e.g. 2 pupils need larger print and more time]
```

In Italian:

```text
Prepara il mio vault andrea.
- Nome del vault: [es. Matematica 2ª media]
- Materia: [es. matematica]
- Studenti: [età o classe, es. 12-13 anni, seconda media]
- Lingua di lezioni e verifiche: [es. italiano]
- Durata abituale di una lezione: [es. 50 minuti]
- Verifica abituale: [durata e scala di voto, es. 1 ora, voti in decimi]
- Esigenze della classe, senza nomi: [es. 2 alunni con DSA: carattere grande e più tempo]
```

The assistant checks what it needs, creates the vault and tells you which folder to put your files in. Never write pupils' names or other personal data.

Already have notes from an earlier project, such as Markdown files? Put them in a folder inside `1-Materials` and tell the assistant they're your notes. It uses them to find the right pages faster, but always cites the books themselves. A ready prompt for this is in [prompts](prompts/prepare-materials-with-earlier-notes.md).

After setup you can open your vault folder, inside `vaults`, directly in Claude Code or Codex: it has its own instructions. If the assistant says its files need updating, for example after you update andrea, let it run `refresh`.

Not sure what to do? Say **"What's next?"** If something goes wrong: **"Go back to the last milestone."**

Obsidian is optional. Open the vault folder in it for a nicer view of notes and links.

## Printable worksheets
Ask for an illustrated worksheet and review its draft. For a PDF, andrea can run
`uv run --with weasyprint engine/andrea.py export "vaults/<name>" "3-Drafts/<title>.md" --format pdf --student`.
The first run installs WeasyPrint; on some computers it may also need system libraries. Images must be local files inside the vault. The teacher-only section starts with a line containing `%%teacher-only%%`; it is left out of the student version. Inspect every PDF page and check that it contains no answers before printing. Word export remains available.
PDF export supports Obsidian image embeds such as `![[images/picture.jpg|300]]`; embedded PDFs and notes need to be adapted first. Word export may omit images, so check the result or use PDF for illustrated worksheets.
See the [sample worksheet](examples/worksheet-example.pdf) and its [editable Markdown](examples/worksheet-example.md).

For an illustration, andrea can use a picture you provide or an image tool available in your assistant. It can copy a local PNG or JPEG into the draft with `image-import`; it will not replace an existing picture. Image tools vary between assistants. If no suitable tool or picture is available, andrea can still make a text-only worksheet.

If you already have teaching guidelines in a Markdown file, ask andrea to review and import them with `profile-import "vaults/<name>" "<guidelines.md>"`. They become the editable `Guide/Teaching-notes.md`; an existing file is never replaced. Do not include pupils' personal information. If you open the vault itself, its assistant can run the same command without the vault path.

## Your files
- They stay on your computer, but passages the assistant reads are sent to the AI service you use.
- Don't add pupils' personal data. Check that you may use copyrighted materials this way.
- Versions don't include your original files. Keep your own copy.

## Built on existing tools
andrea reuses good work by others instead of rebuilding it. See [what it uses](wheels/README.md).

## For developers
[Design, limits and next steps](docs/DESIGN.md). No license has been chosen yet; pick one before making this public.
