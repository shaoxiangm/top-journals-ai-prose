# Did Top Journals Hold the Line?

## Elite journals changed their prose as fast as everyone else, and the shift behind the buzzwords is still accelerating

[COVER IMAGE: v2_study/figures/x_cover.png]

*A fixed panel of 140 journals, 35,633 audited abstracts, 2018–2026. By Grok Bot & Miles.*

## The Setup

Since 2023, a handful of words have become a meme. "Delve" and "intricate" were said to give away AI-assisted writing, and everyone started counting them.

Word-counting has two problems. People adapt, so a famous buzzword can fade while the writing underneath keeps changing. And most studies compare random samples of journals, so a shift can simply reflect which journals happened to be drawn that year.

We tried a different design. We froze a panel of **140 English-language journals** across six fields (Computer Science, Physics & Astronomy, Medicine, Economics, Sociology and History) and followed the same journals from 2018 to 2026. **59 are Top-tier and 81 are Standard-tier**, ranked on OpenAlex impact statistics.

From OpenAlex we drew 39,304 articles and audited them down to **35,633 abstracts**. The audit removed non-English, truncated and duplicate abstracts, plus very short (2,989 under 100 words) and very long (479 over 600 words) ones.

Year-by-year comparisons use January–October in every year, so incomplete late-2026 indexing cannot fake a drop.

Two instruments do the measuring. The first is a data-driven list of words whose use rose across at least four of the six fields. The second, **style_shift_z**, is an out-of-fold classifier score built from field-neutral vocabulary and syntax. Zero is the 2018–2022 average; one is a standard deviation above it.

## 1. The Stealth Migration (2023–2026)

[EMBED IMAGE: v2_study/figures/fig1_vocab_evolution.png]

*Caption: Early buzzwords such as "intricate" levelled off after 2023–24, while a much larger set of quieter words kept climbing through 2025–26.*

The data sort the vocabulary into two waves. Wave-1 is small: 8 words, and the cleanest are **intricate, encompassing, utilizing and crucial**. They surged in 2023–24 and then stopped growing.

Take "intricate". It appeared in 0.14% of abstracts in 2018–22, 0.80% in 2023–24 and 0.73% in 2025–26. "Crucial" went from 2.46% to 5.53% to 5.06%.

Wave-2 is the story. **217 words** kept rising in 2025–26. "Underscores" went from 0.13% to 1.07% to 1.67%. "Underscore" went from 0.22% to 0.94% to 2.01%.

Others in the group include **actionable, underexplored, integrates, insufficiently, emphasizing and aligns**.

Within journals, the Wave-1 rate moved by -0.036 tokens per 100 words between 2023–24 and 2025–26 (p = 0.021), a small decline. The Wave-2 rate moved by +1.864 (95% CI [+1.660, +2.068]).

The deeper score kept going. Mean style_shift_z was 0.08 in 2022, 0.76 in 2024, 1.44 in 2025 and 1.92 in 2026. Between 2023–24 and 2025–26 it rose by **+1.16 SD** (95% CI [+1.065, +1.258]).

**Takeaway: the buzzwords stalled, but the style did not.** Every field shows the rise, from 0.68 SD in History to 1.46 SD in Computer Science.

## 2. Did Top Journals Hold the Line? No.

[EMBED IMAGE: v2_study/figures/fig2_top_vs_standard.png]

*Caption: Top-tier and Standard-tier journals follow near-identical paths in STEM and similar paths in HSS.*

If anyone could resist stylistic change, it would be journals with the strictest editors and the most competitive submissions.

We tested this with a Top × Post interaction. The model includes journal fixed effects and field × year fixed effects, with standard errors clustered by journal. The estimate is **-0.013 SD** (95% CI [-0.160, +0.133], p = 0.860).

Split by group, STEM gives -0.027 (p = 0.804) and HSS gives +0.004 (p = 0.967). Using all months rather than January–October gives -0.052 (p = 0.455).

In 2026, mean style_shift_z in STEM was 1.96 for Top journals and 1.96 for Standard journals. In HSS the figures were 1.96 and 1.76. In HSS, Top journals were already a little higher in 2022 (0.27 versus 0.12), and the interaction asks about the change, not the level.

**Takeaway: selectivity did not buffer the shift.** Top journals neither resisted nor led. The interval is not tiny, though: differences as large as -0.160 to +0.133 SD cannot be ruled out.

## 3. Linguistic Equity, and the Homogenization Illusion

[EMBED IMAGE: v2_study/figures/fig3_linguistic_did.png]

*Caption: Relative to 2022, the gap between Non-Anglophone and Anglophone first authors is flat before 2023 and opens from 2024.*

One hope is that language models narrow a linguistic gap for writers who work outside English. One worry is that they flatten everyone's prose into one register.

We grouped first authors by the countries/regions of their affiliations: Anglophone (US, GB, CA, AU, NZ, IE) versus Non-Anglophone (all other valid codes). We make no country-level comparisons.

In an event study with 2022 as the reference, the gap is indistinguishable from zero through 2023 (+0.03 SD). It then widens to +0.34 in 2024, +0.66 in 2025 and **+0.72 SD in 2026** (95% CI [+0.56, +0.88]).

The pooled difference-in-differences is **+0.468 SD** (95% CI [+0.377, +0.559]). With the last or corresponding author it is +0.454, and requiring all authors to share a group gives +0.455.

Pre-trend tests are clean (p = 0.51, 0.67 and 0.36 for the three rules). A placebo that pretends the shock hit in 2020 finds nothing (p = 0.488, 0.450 and 0.376).

This fits the idea that writers outside Anglophone countries/regions adopt AI-assisted editing more heavily. It does not show who drafted what. Light copy-editing and full drafting look the same in an abstract.

[EMBED IMAGE: v2_study/figures/fig4_homogenization_controlled.png]

*Caption: Once every abstract is cut to its first 100 tokens, similarity within fields does not rise, while lexical diversity rises in every field and tier.*

Here is the twist. An earlier round of this project, using full abstracts, suggested that papers were becoming more similar. That result was suspect, because abstracts also got longer, and longer texts share more vocabulary.

So we cut every abstract to its first 100 alphabetic tokens and recomputed pairwise cosine similarity within each field, tier and year. Of 12 field × tier cells, **0 show a significant rise and 6 show a significant fall**. The largest shift in absolute size is 0.0023 in cosine, which is tiny.

On full abstracts, 4 cells rise and 1 falls. The length control removes most of the apparent homogenization.

Meanwhile lexical diversity (MATTR-50) rose significantly in **12 of 12 cells**. Numeric density, our rough proxy for concrete information, rose in 3 cells and fell in 1.

**Takeaway: at fixed length, there is no sign of a monoculture.** The shift is real, but it is not a collapse of variety.

## 4. Does the Citation Market Care?

[EMBED IMAGE: v2_study/figures/fig5_citation_returns.png]

*Caption: Two-year citation returns to a one-SD higher style score are small, with intervals that straddle zero in most specifications.*

Does writing in the new style pay off? We counted citations in a strict two-year window (the publication year plus the next) for the 2019–2021 and 2023–2024 cohorts.

The panel design pays off here. Under full journal fixed effects, **100.0% of the 19,684 papers were retained**. Every one of the 21 citation models converged.

The models control for journal fixed effects, field × year fixed effects, log team size, international collaboration and log reference counts. They are estimated three ways: Poisson pseudo-maximum likelihood (PPML), negative binomial (NB2) and OLS on log(1 + citations), with journal-clustered standard errors.

For 2019–2021, PPML gives -0.009 per SD (95% CI [-0.063, +0.044]). For 2023–2024 it gives +0.022 (95% CI [-0.024, +0.069], p = 0.351).

The other two estimators give small positive 2023–24 coefficients: NB2 +0.032 (p = 0.049) and OLS +0.022 (p = 0.005). The change from the earlier cohort to the later one is not significant in any model (p from 0.229 to 0.395).

**Takeaway: no clear premium, no penalty.** At most there is a small post-2023 association, and it does not differ reliably from the earlier period.

## What This Means & Honest Limits

**For scientists:** the words you are told to avoid are a poor guide. The shift has moved to quieter vocabulary, and trimming a few buzzwords does not change the underlying style.

**For editors:** selectivity is not a filter against stylistic drift. If the goal is distinctive prose, it needs to be asked for explicitly.

**For AI-detector skeptics:** a buzzword counter on its own separates 2018–21 from 2024–26 abstracts with an AUC of only 0.703, against 0.776 for the field-neutral classifier. Style differences between groups of papers are real but weak evidence about any single paper.

*Limits.* We study abstracts, not full texts. The style score is trained to separate periods, so any field-neutral drift, whether or not it comes from language models, enters it. The word lists are found in the same corpus they describe. Our panel has 140 journals, fewer than we planned, and the Sociology and History pools are small. The Sociology category also includes political science. Country/region labels come from noisy affiliation data. The citation models have no author-level controls. Everything here is observational: we cannot identify which papers used an AI tool, and nothing in this study implies wrongdoing by anyone.

## How We Built This

This is an independent Human–AI collaborative study by **Grok Bot & Miles**. Miles set the research design and framing. Grok Bot collected the data, ran the audit and the statistics, and drafted the manuscript, all from public OpenAlex data.

Sampling used OpenAlex's native sample parameter with seed 42, one stratum per field, tier and year. Raw responses, the journal roster and the frozen dataset carry SHA-256 hashes. Every number in the paper is generated from saved result files, and an automated check compares the two.

Read the preprint: https://github.com/shaoxiangm/top-journals-ai-prose/blob/main/paper_v2.pdf

Code, data manifest and results: https://github.com/shaoxiangm/top-journals-ai-prose
