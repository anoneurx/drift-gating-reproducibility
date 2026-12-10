Dear Editor-in-Chief,

We submit "Auditing Policy-Switching Headroom in Page Replacement: A Reproducible Evaluation Protocol" for consideration as a methodology article in *ACM Transactions on Storage*.

The gain from switching between cache replacement policies can be estimated by replaying a trace under each policy independently. We show that this estimate can be wrong in both directions: on 53 held-out production traces, executing the replay oracle's schedule live was worse than replay by 0.0084 miss ratio, while a state-aware search beat the replay value. We propose the Headroom Audit Protocol (HAP), seven steps with validity conditions and decision rules, and release all code, data and analysis scripts.

We state the strength of the evidence precisely. The held-out study was pre-specified in a public git commit before its traces were downloaded; it was not registered with an external registry, and its traces come from the same public collection as 18 traces of our exploratory corpus. Follow-up analyses on Redis and with object sizes were pre-specified after that corpus had been used. Our first planted control failed its primary criterion, and one criterion of the second could not be evaluated; both are reported. HAP's achievable gain is a lower bound for one lossy migration mechanism, not an upper bound. Two policies in our pools (CAR, LFU-A) disagree with an independent implementation; we disclose this and report a check without CAR.

The manuscript is not under consideration elsewhere. [AUTHORS: add the generative-AI disclosure required by ACM policy.] The authors declare no competing interests.

Sincerely,

Muhammad Qasim (corresponding author), on behalf of all authors
University of Management and Technology (UMT) and Anoneurx Research Lab, Lahore, Pakistan
itskashie@anoneurx.com
