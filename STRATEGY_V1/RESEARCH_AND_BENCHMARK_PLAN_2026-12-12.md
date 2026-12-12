# Adaptive Multi-Evidence Strategy V1 — Research & Benchmark Plan

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Status: LITERATURE REVIEW / DESIGN PROPOSAL — NOT A VALIDATED STRATEGY

## 1. Research conclusion

Do not build a weighted checklist that counts trend + support/resistance + candle pattern + chart pattern + volume as five independent votes. These signals are often correlated descriptions of the same price move. The proposed design is a regime-conditioned set of distinct setup families, with evidence roles separated and incremental value measured by ablation.

No published result below is a performance forecast for this project. The papers use different samples, horizons, instruments, data vendors, transaction costs, and execution assumptions.

## 2. What the research says

### FX technical rules are condition-dependent
Hsu, Taylor & Wang (Journal of International Economics, 2016) studied more than 21,000 technical rules across 30 currencies and 45 years, used data-snooping safeguards and out-of-sample validation, and found that profitability varied across time and currency groups. This supports testing adaptive/regime-aware rules rather than assuming one fixed rule works everywhere.
Source: https://doi.org/10.1016/j.jinteco.2016.03.012

Coakley, Marzano & Nankervis (International Review of Financial Analysis, 2016) examined 113,148 FX technical rules across 22 currencies. Their results reinforce the need to correct for data snooping and not select a winner from a huge parameter search.
Source: https://doi.org/10.1016/j.irfa.2016.03.010

### Support/resistance has empirical rationale, but not universal strength
Carol Osler's Federal Reserve Bank of New York study (2000) found that published support/resistance levels helped predict intraday trend interruptions, but predictive power varied by exchange rate and provider. A separate Osler study links clustered take-profit and stop-loss orders to reversals near levels and accelerated moves after breaks.
Sources:
- https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html
- https://www.newyorkfed.org/research/staff_reports/sr125

Implication: support/resistance should be represented as zones with provenance and tested separately for bounce and breakout behavior. A level touch alone is not an entry.

### Candlestick/chart patterns can add information, but transaction costs and pair differences matter
Alanazi, Alanazi & McMillan (Cogent Economics & Finance, 2020) tested piercing-line and dark-cloud-cover patterns on 24 currency pairs using daily candles from 2000-2018. Their results varied materially by pair and reward/risk exit assumptions; spread and rollover costs had a large effect. Their reported aggregate results must not be transplanted into this project.
Source: https://doi.org/10.1080/23322039.2020.1768648

Alanazi (European Journal of Finance, 2020) studied engulfing patterns across 24 pairs and included in-sample and out-of-sample periods. This is a reason to test objective, reproducible candle definitions—not to assume engulfing is inherently profitable.
Source: https://doi.org/10.1080/1351847X.2020.1748679

### FX volume is not a single consolidated spot-market tape
The BIS describes spot FX as an opaque OTC market with multiple venues and execution methods:
https://www.bis.org/publ/work1094.htm

A 2021 Review of Financial Studies paper using a novel OTC FX volume dataset found information in volume for next-day currency returns. That does not mean broker/platform tick volume equals global traded volume.
Source: https://academic.oup.com/rfs/article-abstract/35/5/2386/6359835

Implication: use volume only with a declared source, availability flag, vendor/symbol coverage, and a test of incremental value. Tick count is a provider-specific activity proxy, not centralized spot volume. Missing volume must remain missing, not be filled with zeros or fabricated.

## 3. Benchmark systems and what to learn from them

This is a comparison of engineering/test capabilities, not a claim that any commercial bot is profitable.

| Platform / system | Useful capability | Lesson for our project | Limitation relative to our objective |
|---|---|---|---|
| MetaTrader 5 Strategy Tester / Expert Advisors | Multi-symbol testing, real-tick modes, visual testing, forward testing, optimization | Use MT5 later as execution/compatibility target and independent tester | EA format is not itself a governed evidence/knowledge Decision Brain |
| QuantConnect LEAN | Modular research/backtest/live engine; customizable brokerage, fee, fill and slippage models | Strong reference for modular architecture and realistic execution models | Requires explicit data and brokerage model configuration; does not supply our book-governance semantics |
| TradingView Strategy Tester | Broker emulator with commission, slippage, order delay and fill assumptions | Useful for quick visual prototyping and checking execution assumptions | Chart-based strategy results are sensitive to emulator and bar-fill assumptions; not a substitute for full multi-symbol governed replay |

Official references:
- MT5 tester: https://www.metatrader5.com/en/terminal/help/algotrading/testing
- MT5 forward/optimization: https://www.metatrader5.com/en/terminal/help/algotrading/strategy_optimization
- QuantConnect LEAN: https://www.quantconnect.com/docs/v2/lean-engine/getting-started
- QuantConnect reality models: https://www.quantconnect.com/docs/v2/writing-algorithms/reality-modeling/key-concepts
- TradingView broker emulator: https://www.tradingview.com/support/solutions/43000786181-broker-emulator/

The project should retain its own source-backed research and governance spine. MT5 should be treated as a later execution/validation target, not as the authority for strategy semantics.

## 4. Proposed strategy architecture for research

### Layer A — Market regime (eligibility gate)
Classify market state using only source-backed OHLC-derived features:
- directional trend;
- range / compression;
- volatility expansion;
- transition / uncertain state.

This layer decides which setup families may be evaluated. It does not create a trade by itself. Existing Regime V2 diagnostic scores are not substitutes for the missing six-TF MTF producer.

### Layer B — Context map
Represent:
- swing structure and confirmed pivots;
- support/resistance zones;
- breakout boundaries;
- volatility/range context;
- session/time context where timestamp provenance supports it.

Pivots must be confirmed only after the required right-side bars have closed. No future-bar pivot leakage.

### Layer C — Setup families (test independently)
1. Trend pullback / continuation: trade with a confirmed higher-level trend after a defined pullback and renewed price-action confirmation.
2. Breakout and retest: trade a confirmed close beyond a pre-existing zone, then a retest/acceptance condition.
3. Range rejection: fade only in a validated range regime at a pre-existing boundary, with rejection evidence.
4. Reversal setup: evaluate only at a pre-existing major zone and require independent confirmation; never infer reversal from a single candle.
5. Classical chart patterns: implement objective geometric definitions and test each pattern family separately before any aggregation.

No thresholds, lookbacks, tolerances, or entry rules are approved by this document. They require source/contract review and must be pre-registered before evaluation.

### Layer D — Confirmation, not vote counting
- Price action/candlesticks: describe the trigger or rejection event.
- Volume: optional contextual confirmation only when source-backed and available.
- Chart pattern: structural context; avoid counting the same swing geometry again as independent evidence.
- Murphy: existing technical context/evidence.
- Nison: confirmation or contradiction only.
- Similarity/history: evidence about comparable past contexts only; never directional authority.
- TIZ: process/psychology boundary only.

### Layer E — Decision and risk
The new strategy research layer may propose a setup candidate with full evidence/provenance. Existing Decision Brain evaluates evidence under its unchanged contract. Existing canonical Risk Engine remains the final non-overridable gate. No execution connection is authorized at this stage.

## 5. Research matrix and ablation plan

Test the following variants independently on identical data and execution assumptions:
- B0: simple trend baseline.
- B1: support/resistance only.
- B2: price-action trigger only.
- B3: objective chart-pattern only.
- B4: trend + support/resistance.
- B5: trend + price action.
- B6: trend + support/resistance + price action.
- B7: B6 plus volume, only on data with verified volume provenance.
- B8: regime-conditioned selection among the independently tested setup families.

Compare each with:
- matched random-entry / matched holding-period control;
- simple moving-average trend baseline;
- simple range-reversion baseline;
- the project's existing candidate baseline only as a separately labelled research comparator (not as an official baseline).

A feature is retained only if it adds stable net-of-cost value beyond its simpler parent model, not because it improves in-sample win rate.

## 6. Evaluation protocol

### Data split
- Candidate discovery and limited design work: 2016-2023.
- Frozen within-development confirmation: 2024, using the predeclared protocol and no retuning after seeing its result.
- 2025: fully locked OOS; no inspection for strategy choice, tuning, calibration, threshold/feature selection, or implementation selection.
- 2026: no historical training/tuning unless a separately governed live-forward protocol is approved; do not mix it into the 2016-2024 historical study.

### Costs and fills
Use bid/ask-aware entries and exits where available; include spread, commission, slippage, financing/swap, latency and conservative intrabar stop/target ambiguity. Record the source and model for every cost. If bid/ask or cost inputs are unavailable, label the result diagnostic and do not call it executable profitability.

### Metrics
- net expectancy in R and currency;
- profit factor and average win/loss;
- maximum drawdown and time under water;
- Sharpe/Sortino/Calmar where statistically meaningful;
- trade count and frequency by pair/regime/setup;
- turnover, spread/commission/swap share;
- tail loss, consecutive losses, exposure/currency concentration;
- sensitivity to realistic cost stress;
- stability across pairs and time segments.

Use multiple-testing controls (e.g. White's Reality Check / Hansen SPA or a justified equivalent), parameter stability checks, and walk-forward analysis. Keep the number of candidate variants small and log every attempted variant.

## 7. Required gates before implementation

1. Complete raw OHLCV inventory for all seven major pairs and the 2016-2024 window.
2. Verify timestamp, timezone, duplicates, missing bars, weekend/session gaps, OHLC integrity, bid/ask availability, and volume provenance.
3. Resolve missing original Market Structure / MTF and Similarity producers or keep those evidence fields quarantined.
4. Reconcile the documented 2R candidate geometry with the canonical minimum 3R Risk contract; do not alter Risk.
5. Freeze objective setup definitions and a finite experiment plan before performance evaluation.
6. Pass data-leakage, costs, robustness, and pair-by-pair validation gates.
7. Only then implement a separate strategy research module and adapter on an isolated branch. No existing runtime edits are implied.

## 8. Current disposition

Research supports testing these evidence families, but does not prove that a combined strategy is profitable. The compatibility audit is still partial because full seven-pair data and original feature-producer provenance are not yet established. Implementation and any all-pair profitability claim remain blocked.
