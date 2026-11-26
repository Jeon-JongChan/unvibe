# Prose rules

After writing, review every `.brief`, `p.summary`, and `data-tip` against these rules. Rewrite each failing item as a whole to fit its rule, following the ordinary prose norms of the page language.

## Title (`.brief`)

Use a natural noun phrase naming the result, as a person would write on a label. Avoid finite verbs or clause fragments forced into noun form.

## Summary (`p.summary`)

Explain input, output, and reason in two or three complete sentences. Avoid chatty tone or clipped title fragments; it must be clear to someone who has not read the function.

## Tooltip (`data-tip`)

Explain the statement's input, output, and reason in about two sentences so it is clear without decoding syntax. Align with any accurate comment directly above the statement without copying it verbatim; never use a section banner comment as an explanation. For nested calls, explain only what is needed to understand the statement's role. For early returns, state what is returned and why. Avoid:

- empty filler that only says the step executes, or restating tokens ("calls X") without explaining input, output, and reason
- stacking clauses so the result is hard to find
- unexplained jargon where a plain word works

## Vocabulary

Use the exact source identifier for each function consistently across titles, summaries, and tooltips. Use one word per action instead of rotating synonyms, and never rename an identifier.
