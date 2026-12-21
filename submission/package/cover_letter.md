20 December 2026

To the Editor-in-Chief, Journal of Systems Architecture

Dear Editor,

Please consider our manuscript "What the old policy leaves behind: a measurement study of runtime cache-policy switching in Redis, Valkey and Linux" for publication as an original research article in the Journal of
Systems Architecture.

Redis, Valkey and Linux let an operator change the cache replacement policy of a running system. Such
a change reconfigures one level of the memory hierarchy in software, and the new policy has to work
with the state the old one left in every cached object or page. The manuscript measures what that
state costs, how much of the cost a translation at the switch removes, and whether switching pays
off.

The main findings are:

- Redis and Valkey do not convert their per-object metadata. After an LRU to LFU switch they missed
2.46 and 2.40 percentage points more than a server that had always run LFU, over 100 seconds. Four other machines, two of them with ARM processors, gave 2.39 to 2.49 points.

- A patch that translates the metadata, with no per-object memory, removed 63% to 66% of this, and 81% with a higher limit for the translated counter, tested on new seeds. Its
lazy variant pauses the server for under 10 ms at four million keys.

- On 14 production traces, neither a switching schedule nor any of five online controllers beat the
better of the two static policies on average. On 25 further traces, a controller designed from these
results came within 0.14 points of it, closer than always using either policy, but our planned tests
did not confirm this advantage. On 90 more traces, with the controller unchanged, they did: it missed 0.60 points less
than always using LFU and 1.27 less than always using LRU, though it stayed 0.27 points behind the better static policy. On 50 more traces, with a lower switching price fixed
in advance, it again beat both and came within 0.13 points of the better static policy, inside our planned margin of 0.25.

- Toggling the multi-generational LRU in Linux under load raised the p99 request latency around the
toggle by a factor of 3 to 26. On an unmodified Linux 6.6.165 kernel, repeated toggles under memory
pressure ended in an out-of-memory kill in 20 of 20 guests. The race behind this is known and fixed
upstream; with the fix no guest was killed.

We draw design rules from these results for system software that changes policy at runtime. The work
concerns the operating-system and system-software level, which the journal covers, and matters for Linux in embedded
and time-critical systems, where a pause or a kill during a change of settings is a hazard. It goes beyond
one program: it compares two servers and a kernel that solve the same handover problem in different
ways.

The plans for the main experiments were public before the runs. Earlier and exploratory
experiments are marked as such, and negative results are reported.

This manuscript has not been published and is not under consideration elsewhere. It follows an
earlier study by our group, the HAP study, which is not yet published; its repository is cited in
the manuscript. That study measured whether switching policies pays off on recorded traces. This
manuscript asks a different question, what state a switch leaves behind and whether translating it
helps, and its results come from new experiments. We reuse only application traces from that
repository, in an early experiment. All authors have approved the submission. The code, patches and raw results are available
at https://github.com/anoneurx/runtime-policy-switching.

Sincerely,

Mohsin Ghaffar Ghouri (corresponding author)
Department of Artificial Intelligence, School of Artificial Intelligence (SAI)
University of Management and Technology (UMT), C-II Johar Town, Lahore 54770, Pakistan
mohsin.ghouri@umt.edu.pk
