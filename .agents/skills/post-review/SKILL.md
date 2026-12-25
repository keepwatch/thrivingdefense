---
name: post-review
description: >-
  Review a Thriving Defense Markdown post before publication: detect and replace
  placeholder elements (asking the user whenever unsure), validate internal
  Obsidian/Markdown links and external URLs, check grammar and phrasing, verify
  or draft the SEO description, suggest and add missing Obsidian links,
  optionally draft a LinkedIn promotion post, and apply high-confidence edits
  directly to the post for review in the Antigravity diff interface. Use when
  the user provides a post path or filename and asks for a pre-publication
  review, post review, placeholder cleanup, link validation, SEO description
  check, grammar pass, missing Obsidian links, or LinkedIn preview. If no file
  is specified, ask which post to review.
---

# Post Review (Thriving Defense)

## Overview

Perform a thorough pre-publication review of a Thriving Defense Markdown post. Gather vault context, run automated placeholder and link validation, identify placeholder elements (always asking the user when unsure of the value), verify that every internal and external link resolves, review grammar and phrasing, check the SEO description, identify missing Obsidian links, optionally draft a LinkedIn promotion post, and **automatically apply high-confidence edits directly to the post file** using targeted replacements so every change is available for review in the Antigravity diff interface.

## Input

Posts live under `content/` as `.md` files.

- **Absolute or relative file path**: read that file directly.
- **Bare filename (with or without `.md`)**: resolve it to the matching `.md` file under `content/` (ignoring `content/templates/` and hidden dot-directories).
- **Multiple matches**: ask the user which file to review.
- **No file specified**: ask the user which post to review.

## Workflow

### 1. Gather Context and Run Validation

Run these in parallel:

1. Read the target post file.
2. Run the bundled validation script [validate_post.py](./scripts/validate_post.py) from the repository root:
   - On Windows (or when `python3` is not on `PATH` and `uv` is installed):
     ```powershell
     uv run --no-project python .agents/skills/post-review/scripts/validate_post.py "<post>" --list-pages
     ```
   - On macOS/Linux (or when Python 3 is on `PATH`):
     ```bash
     python3 .agents/skills/post-review/scripts/validate_post.py "<post>" --list-pages
     ```
   - If no Python runtime is available, list `content/**/*.md` (excluding `templates/` and dot-directories), inspect placeholders and internal links manually against filenames and frontmatter `aliases`, and verify external URLs with `curl -fsSIL` or `Invoke-WebRequest`.

Use `--list-pages` from the script output for Step 6 (Missing Obsidian Links) rather than reading every vault file. Only read another vault file when needed to resolve a placeholder or confirm ambiguous link relevance.

### 2. Placeholder Detection and Replacement

Inspect every placeholder reported by `validate_post.py` **and** scan the frontmatter and body manually for any subtler unfinished placeholders (e.g., `"link here"`, incomplete bullet stubs, empty table cells meant to be filled in, unexpanded `{{Title}}`/`{{date}}`, or `type/stub` still present on a finished article).

Common placeholder patterns to catch:
- Angle-bracket notes or instructions: `<link to ...>`, `<TRR repo>`, `<add a footnote ...>`, `<Name?>`, and unclosed `<...` notes. (Ignore valid HTML tags like `<br>`/`<details>`, URL autolinks `<https://...>`, and syntax examples inside code blocks or inline code spans.)
- Repeated characters: `XXX`, `XXXXX`, `YYYY`, `ZZZZ`, `AAAA`, `???`.
- Explicit draft markers: `TODO`, `TBD`, `FIXME`, `TK`, `[TODO]`, `[TBD]`, `[PLACEHOLDER]`, `[LINK]` (in post body), `{{...}}`.
- Empty or placeholder-only footnotes (e.g., `[^3]: XXXXXXXX`).

For **every** placeholder, decide whether you can determine the right replacement with high confidence:

1. **Ready to replace (high confidence — applied automatically)** — the exact value can be verified from the vault, repository files, frontmatter/date metadata, or a verifiable public source (for example, resolving `<TRR repo>` from another post in `content/`, resolving `<link to ...>` to an existing vault page or verified public URL, or replacing `{{date}}` with today's date).
   - Apply in Step 8 and list each as: `"placeholder" -> "replacement" - source/basis`.
2. **Needs author input (unsure — MUST ask!)** — you are not certain what the exact replacement should be. Examples:
   - Counts, statistics, or test totals (`XXXXXX TRRs`, `YYYY procedures`, `ZZZZ tests`) not directly verifiable in the workspace.
   - Unpublished URLs, screenshots to add, personal attributions, or ambiguous names.
   - Unwritten prose sections (`XXX Placeholder for ... XXX`) or placeholder footnotes (`[^3]: XXXXXXXX`).
   - Anything requiring original author opinions, claims, or unverified citations.
   - **Never guess, fabricate, or silently delete uncertain placeholders.** Ask the user clearly what value or content should replace each one (use `ask_question` when there are concrete options, or a numbered list of direct questions when free-form text, numbers, or URLs are needed).

Do **not** invent substantive technical claims (`AGENTS.md`: content is human-authored).

Present placeholders as:

```markdown
### Placeholder elements

#### Ready to replace
1. L14: `<placeholder>` -> `replacement` - verified from [source]

#### Needs your input
1. L28: `XXXXXX` (in `XXXXXX TRRs for ServiceNow`) - What exact count should go here?
```

If no placeholders are found, say so explicitly.

### 3. Link Validation (Internal and External)

Review the internal link, footnote, and external link results from `validate_post.py` (and also verify any URLs or wikilinks introduced by your proposed placeholder replacements).

- **Internal links** (`[[wikilinks]]`, `![[embeds]]`, relative Markdown links, `#Heading` anchors):
  - Report every `BROKEN` link with its line number and any close vault match (for example, `[[Writing TRRs for TSIs]]` -> `[[Writing TRRs for TSI]]`). Distinguish likely typos/plural mismatches from intentionally uncreated stub concepts.
  - Flag `WARN_DRAFT` targets: the file exists locally in `content/`, **but has `draft: true`**, so Quartz (`RemoveDrafts`) will exclude it and the link will 404 on the published site unless that page is also published.
  - Flag `WARN_CASE` (Quartz `shortest` resolution is case-sensitive on slugs), `WARN_ANCHOR` (target `#Heading` not found), `WARN_AMBIGUOUS`, and syntax issues (empty `[]()` or missing reference definition).
  - Report any undefined footnote references (`[^n]` with no `[^n]:`) or unused footnote definitions.
- **External links** (`http://` and `https://`):
  - Report every `BROKEN` URL (`404`, `410`, `5xx`, DNS, TLS, or timeout failure) with line numbers and exact status/error.
  - Report `UNVERIFIED` URLs (`401`, `403`, `429`, `999` — bot protection, login wall, or rate limit) separately as needing a quick manual browser check. Never claim bot-blocked URLs are dead, and never attempt to bypass CAPTCHAs or anti-bot gates.
  - Highlight meaningful redirects (for example, moved canonical paths or redirects to a sign-in wall) when worth updating.
  - Summarize how many internal and external links resolved cleanly (`OK`).

Present results as:

```markdown
### Link validation

- **Internal links**: X checked — Y OK, Z issue(s)
  1. L12: `[[Broken Link]]` (`BROKEN`) - no matching page; closest match: `[[Actual Page]]`
  2. L33: `[[Draft Page]]` (`WARN_DRAFT`) - target has `draft: true` and will 404 when published
- **External links**: X unique URLs checked — Y OK, Z broken, W unverified (bot-blocked)
  1. L45: `https://example.com/404` (`BROKEN HTTP 404`)
  2. L52: `https://example.com/protected` (`UNVERIFIED HTTP 403`) - verify manually
- **Footnotes**: All references matched (or list issues)
```

### 4. Grammar and Phrasing Review

Review the post body (everything after the frontmatter) for grammar, spelling, punctuation, awkward phrasing, and clarity issues.

Explicitly list every correction in the report **and** apply them in Step 8 so each change can be reviewed in the Antigravity diff interface. Do not make silent, unlisted edits. Present corrections as:

```markdown
### Grammar & phrasing corrections
1. "original text" -> "corrected text" - reason
2. "original text" -> "corrected text" - reason
```

Preserve the author's natural voice. If no issues are found, say so explicitly.

### 5. SEO Description

Check the frontmatter `description` field and its character count from `validate_post.py`. If it is missing, empty, or outside 70-110 characters, draft a new one.

Description rules:
- Must be 70-110 characters long. Verify the exact character count before presenting.
- Must not repeat or closely paraphrase the page `title`.
- Should summarize the post's core insight or value proposition.
- Should be compelling for search engine snippets.
- Use sentence case and no trailing period.

Present the proposed description with its exact character count, or confirm the existing description meets all rules.

### 6. Missing Obsidian Links

Using the vault page list from Step 1, identify concepts in the post that could link to other vault pages but currently do not.

- Compare vault page titles (and aliases) against concepts, terms, and themes clearly discussed in the post body.
- Do not suggest links that already exist in the post.
- Do not suggest links to the post itself.
- Do not suggest links to `people/` pages unless the person is mentioned by name without a link.
- Do not suggest links to `index.md`, `templates/`, or `AGENTS.md`.
- Note if a suggested target currently has `draft: true`.

Present suggestions as:

```markdown
### Suggested Obsidian links
1. "phrase in post" -> `[[Page Title]]` or `[[Page Title|display text]]` - why this link is relevant
```

If no links are missing, say so.

### 7. LinkedIn Preview

Only generate this section if frontmatter has `promoted: false`.

If `promoted` is `true` or missing, skip this section and note briefly why it was skipped.

Style rules:
- Hook with a concrete scenario or pain point the audience recognizes.
- Bridge to the article's core argument in 1-2 short paragraphs, sharing enough substance to be valuable on its own while leaving depth for the post.
- Close with engagement by asking a direct question about the reader's experience or inviting perspective, with `[LINK]` to the full post.
- Keep total length to 400-800 characters (verify count).
- No hashtags, no emojis, and no bullet-point walls.
- First person, conversational but professional — sound like the author's natural voice, not content marketing.

Present the LinkedIn post in a fenced code block for easy copying.

### 8. Apply Edits for Diff Review, Re-Validate, and Summarize

By default, **automatically apply all high-confidence edits directly to the target post file** using targeted replacements (not a full-file overwrite) so every change appears cleanly in the Antigravity diff interface (**Files Changed** in the Antigravity App or inline diff overlays in the Antigravity IDE/extensions):

- **Apply automatically**:
  - High-confidence placeholder replacements from Step 2.
  - Clear internal link typo, plural, or case fixes from Step 3 (only when the intended existing vault page is unambiguous).
  - Grammar and phrasing corrections from Step 4 (preserving the author's natural voice).
  - Drafted SEO `description` from Step 5 when missing, empty, or outside 70-110 characters.
  - Clear, high-confidence missing Obsidian links from Step 6 whose target exists and is **not** `draft: true` (leave `draft: true` targets as suggestions only unless confirmed).
- **Do NOT apply automatically**:
  - Uncertain placeholders needing author input (counts, stats, unpublished URLs, unwritten prose sections, placeholder footnotes, original claims). Leave them untouched in the file.
  - Changes to other files (for example, never flip `draft: false` on a `WARN_DRAFT` target automatically).
  - Intentionally uncreated stub wikilinks or uncertain `BROKEN` external URLs (leave them for the author's decision).

After applying edits:
- Re-run `validate_post.py` on the updated post to verify zero regressions and confirm that newly inserted links and descriptions validate cleanly.
- If the user asks *not* to modify the file yet (review-only mode), skip editing and present the proposed changes as text instead.

End the review with a concise summary of:
1. What was **applied directly to the file** (grouped by category) and a reminder to review and accept/reject each hunk in the Antigravity diff interface before committing or publishing (noting that `npx quartz build --serve` will hot-reload the edited working copy immediately).
2. Any remaining **blocking pre-publication items** (unresolved placeholders, broken links, `draft: true` link targets, leftover `type/stub` tag on a full article, or unverified bot-blocked URLs).
3. Direct questions for every uncertain placeholder needing the author's input.

**Once the user answers your questions for any remaining uncertain placeholders**, apply those edits with targeted replacements and re-run `validate_post.py` to confirm zero unresolved placeholders remain.

## Output Structure

Use these headings, omitting `LinkedIn preview` when Step 7 skips it:

```markdown
## Post Review: [Post Title]

### Placeholder elements

### Link validation

### Grammar & phrasing corrections

### SEO description

### Suggested Obsidian links

### LinkedIn preview

### Summary
```

## Guardrails

- Apply high-confidence edits automatically using targeted replacements (never full-file overwrites) so changes appear cleanly in the Antigravity diff interface — unless the user asks for review-only mode. **Never** guess values for uncertain placeholders or modify other vault files (e.g., `draft: true` targets) automatically; always ask first.
- Do not invent claims, metrics, citations, URLs, or substantive technical content.
- Never attempt to bypass CAPTCHAs, login walls, or anti-bot checks when validating external links; report `401`/`403`/`429`/`999` as needing manual verification.
- Keep feedback specific to the provided post and this Thriving Defense vault.
- Recognize that intentionally uncreated stub concepts are normal on this site, while clearly flagging likely link typos and `draft: true` targets that would 404 on publish.
