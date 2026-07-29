# Reproducing the downstream geometry of sparse-autoencoder features

Sparse autoencoders break a neural network’s internal activity into individual features that can often be described in human terms. The paper asks a deeper question: when one of those features activates, does it also steer the model’s later computation in a simple, repeatable direction—acting like a function as well as representing a concept? This reproduction tested that distinction in Gemma 2 2B using two controlled tasks, three feature-extraction architectures, and repeated random seeds.

## Verdict

**The central qualitative claim is reproduced, with an important qualification.** Across ten successful 16-shard Kubernetes runs, causally relevant features in the list-sorting task had diffuse downstream effects, while value-like features in the factual-recall task frequently had directional or low-dimensional effects. However, the measured prevalence of this structure fell sharply when a feature was required to have more supporting contexts, so the result supports a task-dependent distinction rather than a universal structured-feature rate.

![](images/figure1_architecture_screen.svg)

**How to read the primary result.** Each blue bar counts structured effects among every geometry row; each orange bar restricts the denominator to rows with enough effect evidence and a defined geometry. In the successful architecture screen, all three sparse-autoencoder families produced nonzero structured effects. Among evidence-bearing rows, the rates were 46.0% for ReLU, 72.4% for TopK, and 68.8% for Matryoshka.

## What was tested

All experiments used Gemma 2 2B and features from the layer-12 residual stream. Three sparse-autoencoder designs were compared: ordinary rectified-linear features, a TopK model that keeps a fixed number of activations, and a Matryoshka model trained to work at several sparsity levels.

Two tasks supplied complementary tests:

- **List sorting with context (LSC)** identifies features whose ablation harms a pointer-like sorting computation. The question is whether those causally important features have simple downstream effect directions.
- **RAVEL factual recall** uses city attributes such as country, continent, and language. It identifies value-like features, then measures how each feature changes the model’s final residual representation across contexts.

A geometry row was called **structured** when its effects fit a directed ray, an antipodal axis, a low-dimensional residual family, a global directional subspace, or a stable directional mixture. Rows without enough effect evidence or without a defined geometry were kept separate. Successful confirmatory runs used 16 seeds; the architecture screen divided its 16 successful shards across 6 ReLU, 5 TopK, and 5 Matryoshka seeds.

## Structured RAVEL effects are robust, but their frequency is conditional

Full-profile 16-seed confirmations closely supported the screen: TopK produced 3,944 structured rows out of 21,892 (18.02% overall; 64.58% of 6,107 evidence-bearing rows), while Matryoshka produced 4,890 out of 30,860 (15.85% overall; 58.72% of 8,328 evidence-bearing rows).

![](images/figure2_support_sensitivity.svg)

Requiring stronger context support changed the apparent prevalence substantially. For TopK, the structured fraction among all rows fell from 18.02% at 8 contexts to 5.92% at 16 and 1.53% at 32; among evidence-bearing rows it fell from 64.58% to 47.51% and 25.57%. Matryoshka showed the same direction from 8 to 16 contexts: 15.85% to 3.78% overall, and 58.72% to 35.33% among evidence-bearing rows. This is not an architecture change—the upstream feature selections are identical—but a stricter requirement on which feature-context bundles can support geometry fitting.

![](images/figure3_geometry_composition.svg)

The composition view explains the drop. Higher thresholds move many rows into “insufficient effect evidence,” and the remaining structured segment shrinks as well. The successful measurements therefore support the existence of structured downstream functions, but any quoted prevalence must state the support threshold and denominator.

## The signal is not driven by unstable feature selection

![](images/figure4_seed_stability.svg)

Across 16 successful seeds, TopK selected a mean of 576.0 value-like features (range 545–608), while Matryoshka selected 837.5 (range 813–867). The counts are unchanged across support-threshold runs because thresholding occurs during the later geometry stage. This separates the sensitivity result from seed-to-seed drift or changing upstream feature discovery.

## LSC provides the contrasting causal case

![](images/figure5_lsc_diagnostic.svg)

The LSC features mattered causally: ablating selected features reduced task score more than ablating random features for all three architectures. Yet the successful full-context geometry run classified 0 of 278 rows as structured; 81 were diffuse or unresolved and 197 had undefined geometry. Increasing the evaluation set fourfold to 512 examples reproduced the distribution—0 of 160 structured, 47 diffuse, and 113 undefined—while preserving the causal ablation advantage. Thus “no structured label” here does not mean “no causal effect”; it means the effect was not captured by the tested simple directional families.

## Interpretation and limitations

The strongest supported interpretation is that sparse-autoencoder features can encode both content and reusable computational actions, but the downstream geometry depends on task and evidence regime. RAVEL value-like features often act through coherent directions or subspaces; LSC pointer-like features are causally useful without exhibiting those geometries.

This is a targeted reproduction, not a complete re-evaluation of every paper setting. The architecture screen used a time-bounded repeated-fit profile and unequal per-architecture seed counts, although the TopK and Matryoshka conclusions were confirmed with matched 16-seed full profiles. Percentages aggregate feature–seed rows rather than unique semantic concepts. The cancelled full ReLU run and cancelled Matryoshka min-32 refill emitted no aggregate measurement and are excluded; failed runs, including the partial min-64 attempt, are also excluded from every claim.

Exact aggregate measurements are in [aggregate_results.csv](aggregate_results.csv), and the terminal reconciliation is in [run_audit.csv](run_audit.csv). The figures are reproducible with [make_figures.py](make_figures.py).
