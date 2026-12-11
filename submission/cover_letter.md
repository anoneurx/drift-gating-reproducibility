Dear Editor-in-Chief,

We submit "Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol" for consideration as a regular paper in *IEEE Transactions on Parallel and Distributed Systems*.

Policy-switching caches are usually evaluated by trace replay: each candidate policy is replayed on its own, and a hindsight schedule over the per-policy miss counts is read as the gain that switching could deliver. We show that this estimate can be wrong in both directions, and we give a protocol that tells which. On 53 held-out production traces, executing the replay oracle's schedule live was worse than replay on 130 of 159 pairs and worse than the best static policy; in a planted control, replay instead missed achievable gains; the overstatement recurred on a Redis server and with byte capacities. On two further independent sources outside that collection, each pre-specified before download, four of six (UMass SPC) and five of six (web logs and Azure Functions) decision rules held. On UMass the overstatement did not replicate and replay instead understated achievable gain; we report all three failed rules as failures. Concurrent systems and studies rely on exactly these replay estimates (Section 2). The Headroom Audit Protocol (HAP) gives every step a validity condition and a decision rule, and ships as a one-command tool with all code, data and analysis scripts.

Applied to a published switching rule (WAKMan), in an audit pre-specified in a public commit before any code was written, HAP shows that its gain over LRU becomes a loss of 0.0137 miss ratio against the best static policy, because its replay estimator ties and keeps LRU whenever the cache outgrows one interval; the reversal holds across interval lengths, shadow warm-ups, a five-policy pool and on UMass (on the web/Azure source the rule merely matches S3-FIFO), and disappears only with a shadow design the WAKMan paper does not describe. A second pre-specified audit finds the same reversal for CACHEUS (its gains over ARC and LeCaR become losses against the best static policy) on two of three corpora. We reimplemented WAKMan's rule from its description because no code was released; we test the rule on storage, CDN and key-value traces, not WAKMan in its own vLLM setting, and we state that the reversal depends on reading its shadow caches as starting empty. We would welcome the WAKMan authors' implementation to repeat the audit.

We state the strength of the evidence precisely. The held-out study was pre-specified in a public git commit before its traces were downloaded; it was not registered with an external registry, and its traces come from the same public collection as 18 traces of our exploratory corpus. Follow-up analyses on Redis and with object sizes were pre-specified after that corpus had been used. Our first planted control failed its primary criterion, and one criterion of the second could not be evaluated; both are reported. The live-versus-replay loss arises because one cache cannot carry every policy's private state, and HAP's achievable gain is a lower bound for one migration mechanism, not an upper bound. Two policies in our pools (CAR, LFU-A) disagree with an independent implementation; we disclose this and report checks without CAR.

The manuscript is not under consideration elsewhere. As required by IEEE policy, the Acknowledgments disclose that the authors used Claude (Anthropic), an AI system, to help revise the text, search and summarize related literature, and write and run analysis and simulation code; the authors reviewed all AI-generated text and code and take full responsibility for the content. The authors declare no competing interests.

Suggested reviewers (none authored a policy that the paper audits; contact details to be entered in the submission system):
- Lieven Eeckhout, Ghent University (statistically rigorous performance evaluation)
- Tomas Kalibera (rigorous benchmarking methodology)
- Carl A. Waldspurger (cache modeling: SHARDS, miniature simulation)
- Nathan Beckmann, Carnegie Mellon University (cache replacement: LHD)
- Daniel S. Berger (learned caching: LRB)

Sincerely,

Muhammad Qasim (corresponding author), on behalf of all authors
University of Management and Technology (UMT) and Anoneurx Research Lab, Lahore, Pakistan
itskashie@anoneurx.com
