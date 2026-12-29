# Reused work

andrea joins existing tools. It adds only what they don't offer together: page-level citations, approval, checked milestones and plain-language use.

| Existing work | What andrea uses it for | How |
| --- | --- | --- |
| [teaching-skills](https://github.com/YujxZJCN/teaching-skills), MIT | Exam structure, question writing, rubrics, lesson structure | Unchanged copies in `teaching-skills/`, commit `4aea499` |
| [tutor-skills](https://github.com/RoundTable02/tutor-skills), MIT | Quiz questions that don't give away answers | Unchanged copy in `tutor-skills/`, commit `397110c` |
| [uv](https://docs.astral.sh/uv/) | Installs Python and the libraries | Separate program |
| [Git](https://git-scm.com/) | Undo and milestones | Separate program |
| [pypdf](https://pypdf.readthedocs.io/) | Basic PDF reading | Downloaded by uv |
| [Docling](https://github.com/docling-project/docling) | Better reading of tables, formulas and scans | Optional, downloaded by uv |
| [Pandoc](https://pandoc.org/) | Word files | Downloaded by uv, through pypandoc |
| [WeasyPrint](https://weasyprint.org/) | Optional printable PDF from HTML/CSS | Downloaded by uv when requested; may need system libraries |
| [Obsidian](https://obsidian.md/) | Nicer view of the vault | Optional, separate program |

## Optional extras
- [Obsidian skills](https://github.com/kepano/obsidian-skills): for people who use Obsidian heavily.
- [Anthropic's K-12 teacher skills](https://github.com/anthropics/k12-teacher-skills): for teachers following US state standards.

## Rules
1. Before building a feature, look for a maintained tool that already does it.
2. Keep copied files unchanged with their license. Put andrea's adaptations in its own skills.
3. To update a copy, replace the file, change the commit above and the checksums in `checksums.json`, then compare results before making a milestone.
