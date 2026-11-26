# Prose rules

After writing, check every `.brief`, `p.summary`, and `data-tip` against these rules and rewrite each failure as a whole line. Judge wording only, by the ordinary prose norms of the page language.

## Title (`.brief`)

A natural noun phrase naming the result, as a person would write on a label. Fails if it ends on a finite verb, sounds unnatural in the page language, or only becomes a noun phrase by tacking on a stock nominalizing suffix.

## Summary (`p.summary`)

Two or three full sentences, clipped and formal: input, output, and why. Fails if it is chatty, shortened into title style, or still unclear to someone who has not read the function.

## Tooltip (`data-tip`)

Must be clear while looking at one statement, without decoding the syntax. Fails if it:

- restates tokens ("calls X") without saying what goes in, what comes out, and why
- stacks clauses so the result is hard to find
- uses an unexplained term where a plain word exists

Keep the source's function names; make the surrounding words plain.

## Vocabulary

One function, one name (its source name) across titles, summaries, and tips. One action, one word; no rotating synonyms. Never rename an identifier to sound softer.
