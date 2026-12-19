# Structural AI-writing tells catalog & before/after examples

Scan drafts for **structural patterns**, not just banned buzzwords.

## 1. Twenty structural tells to cut or rewrite

1. **Negative parallelism:** *"It's not just X — it's Y."* -> State Y directly.
2. **Em-dash addiction:** three em-dashes per paragraph as fake dramatic pause. -> Use periods, commas, or parentheses.
3. **Participle tack-ons (`-ing`):** *"...ensuring seamless alignment, highlighting key synergies, underscoring our commitment."* -> Cut the tail or make it a real verb with evidence.
4. **Copula avoidance:** *"serves as"*, *"stands as"*, *"boasts"*, *"represents a testament to"*. -> Use *"is"*, *"has"*.
5. **Rule-of-three padding:** *"fast, reliable, and scalable"* when only one trait is actually true/measured.
6. **False profundity closer:** *"In today's fast-paced world..."*, *"At the end of the day..."*, *"Only time will tell."* -> End on the last concrete fact or ask.
7. **Throat-clearing opener:** *"Let's dive in"*, *"Here's the thing:"*, *"It's worth noting that..."*.
8. **Promotional puffery:** *"groundbreaking"*, *"game-changing"*, *"seamless"*, *"elevate"*, *"unlock"*, *"delve"*, *"tapestry"*, *"robust"*, *"comprehensive"*, *"leverage"*.
9. **Synonym cycling:** rotating *"the tool / the platform / the solution / the offering"* every sentence to avoid repeating a noun.
10. **Hollow transitions:** *"Furthermore"*, *"Moreover"*, *"Additionally"*, *"Importantly"* stacked at sentence starts.
11. **Symmetric sentence length:** every sentence 14–18 words with identical subject-verb rhythm.
12. **Fake nuance hedging:** *"While there are certainly challenges, the opportunities are equally compelling."* -> Pick a stance or name the real trade-off.
13. **Excessive bold-colon lists:** every bullet formatted as `**Buzzword:** generic restatement of the buzzword`.
14. **Passive responsibility dodging:** *"Mistakes were identified"* -> *"We missed the rate limit."*
15. **Signposting fluff:** *"Below, we will outline..."* before a 3-bullet list.
16. **Over-explanation of obvious terms** the audience already uses daily.
17. **Artificial enthusiasm:** exclamation marks on routine updates or corporate cheerleading.
18. **Abstract nouns instead of actors:** *"Implementation of optimization"* -> *"We cut query time."*
19. **Redundant summary tail:** *"In conclusion, by doing X we achieve Y."* repeating paragraph 1.
20. **Fabricated specificity:** inventing cute anecdotes or quirks the author never supplied.

## 2. Register-matched before/after examples

### Client email
- **Before:** *"I hope this email finds you well! I wanted to delve into our latest milestone, which isn't just an update — it's a testament to seamless collaboration, ensuring optimal alignment. In conclusion, let me know your thoughts!"*
- **After:** *"We finished the CSV import milestone on Thursday. Imports under 50k rows take 12 seconds on staging; the one open issue is duplicate email handling (#412). Can you confirm by Tuesday whether duplicates should overwrite or skip?"*

### Technical RFC
- **Before:** *"Our current caching architecture boasts significant flexibility but serves as a bottleneck during peak traffic, underscoring the need for a robust, scalable solution."*
- **After:** *"Redis hits 92% CPU during Tuesday peak (4,200 req/s) because every search misses on user-scoped keys. Splitting the index key from the ACL filter drops hit misses from 64% to 9% in load tests."*

### Launch note
- **Before:** *"Today we're thrilled to unlock a groundbreaking new workflow that elevates how teams leverage reviews!"*
- **After:** *"PR reviews now flag missing auth checks before CI finishes. Early runs caught 7 unprotected routes across 3 repos in the first week."*
