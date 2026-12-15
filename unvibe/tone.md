# Prose rules

After writing, review every `.brief`, `p.summary`, `data-tip`, and summary tab entry against these rules. Rewrite each failing item as a whole to fit its rule, following the ordinary prose norms of the page language.

## Title (`.brief`)

Use a natural noun phrase naming the result, as a person would write on a label. Avoid finite verbs or clause fragments forced into noun form.

## Summary (`p.summary`)

Explain input, output, and reason in one to three complete sentences (keep simple helpers to one sentence rather than padding). Avoid chatty tone or clipped title fragments; it must be clear to someone who has not read the function.

## Tooltip (`data-tip`)

Explain the statement's input, output, and reason in one or two concise sentences so it is clear without decoding syntax. Align with any accurate comment directly above the statement without copying it verbatim; never use a section banner comment as an explanation. For nested calls, explain only what is needed to understand the statement's role. For early returns, state what is returned and why. Avoid:

- empty filler that only says the step executes, or restating tokens ("calls X") without explaining input, output, and reason
- stacking clauses so the result is hard to find
- unexplained jargon where a plain word works

## Summary tab (`libraries` / `algorithms`)

- **`libraries`**: describe each library's role in the traced code in one or two direct sentences.
- **`algorithms`**: write two concise parts grounded in the traced code so a reader unfamiliar with the algorithm name still understands both the concept and the design choice:
  - `summary`: explain what the algorithm or data structure is and how it works in plain terms (never just restate its name).
  - `why`: explain why it is used here—the problem, constraint, or trade-off in the traced code that makes it fit.

## Vocabulary

Use the exact source identifier for each function consistently across titles, summaries, and tooltips. Use one word per action instead of rotating synonyms, and never rename an identifier.
