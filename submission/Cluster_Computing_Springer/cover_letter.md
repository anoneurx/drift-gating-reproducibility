Dear Editor-in-Chief,

We submit "Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol" for consideration as an original research article in *Cluster Computing*.

The paper concerns the caches that cluster, cloud and distributed storage systems depend on: block-storage caches, content-delivery caches, key-value caches and photo caches, and how run-time switching between their replacement policies should be evaluated. Its evidence comes from 53 production traces from these systems, two independent trace sources and a live Redis server. *Cluster Computing* has recently published adaptive and learned replacement schemes for scientific applications (APR), MapReduce execution and systems with non-volatile main memory (ELAP); our protocol gives authors of such schemes a way to test whether a reported gain over a static policy survives live, state-carrying execution. We cite these papers in Section 2.

This work has not been published before in a journal, conference or workshop, and it is not under review elsewhere. Two earlier drafts, neither peer reviewed, are in archives of our code repository on Zenodo: 10 December 2026 (DOI 10.5281/zenodo.25062563) and 13 December 2026 (DOI 10.5281/zenodo.25141199); drafts also appear in the repository history. The version submitted to another journal, with the same results in another page layout, is archived there as well (DOI 10.5281/zenodo.25158713).

Policy-switching caches are usually evaluated by trace replay: each candidate policy is replayed on its own, and a hindsight schedule over the per-policy miss counts is read as the gain that switching could deliver. We show that this estimate can be materially wrong for individual workloads even where its average error is small, and we give a protocol that tells where. On 53 held-out production traces, executing the replay oracle's schedule live missed its replay value by at least our materiality margin of 0.02 miss ratio on 24 of 159 trace-capacity pairs (15%, 95% CI 9-23%, by up to 0.087; this per-pair count was added after the study, whose pre-specified test checked only the mean, and went from 29 to 49 to 24 across two later corrections); the average error was +0.0085, and live execution was on average worse than the best static policy. On Redis the margin was reached on 8 of 159 pairs and with byte capacities on 11 of 159. On two further sources outside that collection, each pre-specified before download, six of six (UMass SPC) and five of six (web logs and Azure Functions) decision rules held, and none of their 165 pairs reached the margin. In a planted control whose optimum is known exactly, replay reported false headroom on 18 of 18 traces and the live audit rejected all 18. The Headroom Audit Protocol (HAP) gives every step a validity condition and a decision rule, and ships as a one-command tool with all code, data and analysis scripts.

Applied to a published switching rule (WAKMan), in an audit pre-specified in a public commit before any code was written, HAP shows that on the held-out corpus its gain over LRU becomes a loss of 0.0160 miss ratio against the best static policy. The reversal holds across interval lengths, shadow warm-ups and a five-policy pool, and disappears with a shadow design the WAKMan paper does not describe; on the two independent sources the rule matches static S3-FIFO. A second pre-specified audit finds the same reversal for CACHEUS on two of three corpora. We reimplemented WAKMan's rule from its description because no code was released, and we test the rule on storage, CDN and key-value traces; we did not test it in WAKMan's own vLLM setting.

The held-out study was pre-specified in a public git commit before its traces were downloaded; it was not registered with an external registry. After the pre-specified runs we made two changes and repeated every affected run: we replaced our S3-FIFO by a version that matches libCacheSim, and we corrected an error in the access counts handed over at a switch. The paper and Online Resource 1 report the main results before and after each change. All live results and HAP's achievable gain concern one migration mechanism, and that gain is a lower bound on what switching can achieve.

The authors declare no competing interests. No funding was received for this work.

Suggested reviewers (none authored a policy that the paper audits; institutional e-mail addresses are entered in the submission system):
- Lieven Eeckhout, Ghent University (statistically rigorous performance evaluation)
- Tomas Kalibera (rigorous benchmarking methodology)
- Carl A. Waldspurger (cache modeling: SHARDS, miniature simulation)
- Nathan Beckmann, Carnegie Mellon University (cache replacement: LHD)
- Daniel S. Berger (learned caching: LRB)

Sincerely,

Mohsin Ghaffar Ghouri (corresponding author), mohsin.ghouri@umt.edu.pk, on behalf of all authors
Department of Artificial Intelligence, School of Artificial Intelligence (SAI), University of Management and Technology (UMT), C-II Johar Town, Lahore 54770, Pakistan
