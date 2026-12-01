# ExpiryPilot — Product requirements v0.1
Status: proposed; Arbiter Hacks V1, Rethinking Waste.
## Problem and user
Independent grocery inventory managers need to act on perishable batches before sale eligibility ends. The hypothesis is that expiry-aware demand estimates plus bounded markdowns reduce avoidable waste without sacrificing contribution. No interviews or real-world results are claimed.
## Core workflow
Import CSV → validate and reconcile batches and sales → forecast remaining demand with uncertainty → estimate unsold units → optimize markdown → manager approves → update internal sandbox price transactionally → record sales/disposal → compare outcomes.
## P0 acceptance
- Import batch ID, SKU, quantity, unit mass, currency, price, cost, sale cutoff, and daily sales; reject invalid rows with actionable errors, never silently overwrite.
- Predict demand using only data available at decision time; display interval and abstain on insufficient evidence.
- Choose among approved discounts (0, 10, 20, 30, 40 percent by default); respect price floor, cutoff, inventory and manager policy.
- Approval requires authenticated manager and current proposal version. Apply atomically to internal price book; no external POS writes in MVP.
- Persist before/after price, policy/model versions, actor, timestamp and outcome; reversal is a new audited action, not deletion.
- Show observed waste separately from counterfactual simulated avoided waste.
## Non-goals
External POS, donation matching, transfers, automatic food safety certification, mobile app, general-purpose chatbot.
## Success
Target >=20% relative waste reduction against fixed markdown baseline on held-out simulations, non-decreasing aggregate contribution, zero invalid actions. Targets are not findings; publish failures too. Real retailer validation remains open.
## Differentiation hypothesis
Low-infrastructure CSV onboarding, uncertainty-aware intervention, reproducible policy comparison and reversible actions. Existing dynamic pricing products already exist; uniqueness and adoption claims require validation.
