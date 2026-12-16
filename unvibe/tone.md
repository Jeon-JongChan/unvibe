# Prose rules

After writing, review every `.brief`, `p.summary`, `data-tip`, and summary tab entry against these rules. Rewrite each failing item as a whole to fit its rule, following the ordinary prose norms of the page language.

## Title (`.brief`)

Use a natural noun phrase naming the result, as a person would write on a label. Avoid finite verbs or clause fragments forced into noun form.

## Summary (`p.summary`)

Explain input, output, and reason in one to three complete sentences (keep simple helpers to one sentence rather than padding). Avoid chatty tone or clipped title fragments; it must be clear to someone who has not read the function.

## Tooltip (`data-tip`)

Explain the statement's input, output, and reason in one or two concise sentences so it is clear without decoding syntax. Ground every tooltip in the statement's own identifiers and role in this code; if the same sentence fits another statement unchanged, rewrite it. For declarations that do not run (types, interfaces, constants, imports, static configs), state what the name stands for and why this code declares it here—naming the consumer when not obvious—based only on evidence in the traced code. Align with any accurate comment directly above the statement without copying it verbatim; never use a section banner comment as an explanation. For nested calls, explain only what is needed to understand the statement's role. For early returns, state what is returned and why. Avoid:

- empty filler that only says the step executes, or restating tokens ("calls X") without explaining input, output, and reason
- reused template sentences across distinct statements, or generic language-mechanics commentary ("fixes the shape", "assigns a value") unless the mechanic itself is the point
- stacking clauses so the result is hard to find
- unexplained jargon where a plain word works
- copying an entire call, object/table literal, configuration block, or long argument list into the explanation; summarize its role and group related settings by purpose instead, naming individual values only when essential to understand the behavior

Prefer one compact sentence that reads naturally beside code. Do not pad it with generic sentences about how the next statement uses a variable; use a second sentence only when it adds necessary context.

## Summary tab (`libraries` / `algorithms`)

- **`libraries`**: describe each library's role in the traced code in one or two direct sentences.
- **`algorithms`**: write two concise parts grounded in the traced code so a reader unfamiliar with the algorithm name still understands both the concept and the design choice:
  - `summary`: explain what the algorithm or data structure is and how it works in plain terms (never just restate its name).
  - `why`: explain why it is used here—the problem, constraint, or trade-off in the traced code that makes it fit.

## Vocabulary

Use the exact source identifier for each function consistently across titles, summaries, and tooltips. Use one word per action instead of rotating synonyms, and never rename an identifier.
