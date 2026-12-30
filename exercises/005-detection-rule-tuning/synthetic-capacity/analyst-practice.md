# Interview practice · Five analyst decisions

[Español](analyst-practice.es.md) · [Analyst case](analyst-case.md) · [Experiment and checks](README.md)

**Synthetic self-assessment only.** Rehearse how to explain what the verified fictional evidence shows and what is still unknown in a junior SOC interview. No real incident, disk operation, operational recovery or SOC employment is claimed. Take five to ten minutes; answer before opening the key. Structure every response as **evidence → decision → limit**.

1. Both fictional warnings fire at minute 3. Lifecycle then measures exactly 15% at minute 4. The rule warns below 15% for two minutes. What changes? What does this not prove?
2. Compare `stale` (explicit staleness) with `_` (omitted samples). What does `absent(...) = 1` tell you? Why can merely omitted samples behave differently?
3. In two separate fixtures minute 4 is 110% or −5%, and neither warning fires. Can you call storage healthy? What evidence would support changing your decision?
4. At minute 3 the omitted-sample fixture still fires, the query returns 14%, and the sample age is 120 seconds. At minute 5 it returns 35% with age zero. What changed in the evidence and what remains unknown?
5. In another scenario the warning stops because the series becomes stale. Give a two-sentence simulated L2 handoff: your disposition at minute 4, evidence and a specific investigation question. What would justify operational closure?

<details>
<summary>Answer key and self-scoring (open after answering)</summary>

1. Exactly 15% is outside the strict `<15` condition; the warning is not firing. This is measured threshold clearance, not sustained recovery, service health or real remediation.
2. Explicit `stale` makes the series absent in the tested case (`absent = 1`). Omitted samples can leave an earlier value visible within the query lookback. Missing data is unknown; neither warning state alone proves normal capacity.
3. Both values are outside the possible percentage range. No warning does not establish health. Both supplemental cases directly verify 35% with age zero at minute 5; that supports measured clearance, not operational closure.
4. The old 14% can still fire; age 120 means it is not a new sample. The later 35% is directly queried with age zero. This supports a fresh measured return within the fictional series; actual storage health, cause and service impact remain unknown.
5. Example: “At minute 4 the warning stopped but the series was explicitly stale (`absent = 1`); capacity is inconclusive and the simulated case remains open. Can L2 confirm the intended filesystem and measurement path and establish service impact during the gap?” Operational closure requires consistent fresh samples, scrape continuity, documented impact and disposition, and verification of any authorized corrective action. No real handoff occurred.

### Self-score (15 points)

For **each** response, add one point each for (a) accurate evidence or cited test result, (b) a justified decision, and (c) an explicit limit or unknown. Total /15; no certification or pass threshold. If an answer equates absence with health or claims real recovery, review it before using the example in an interview. Revisit the [analyst case](analyst-case.md) and [test evidence](README.md#evidence--30-december-2026).

</details>
