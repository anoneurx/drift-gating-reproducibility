19 December 2026

To the Editor-in-Chief, Journal of Systems Architecture

Dear Editor,

Please consider our manuscript "What the old policy leaves behind: switching cache policies at
runtime in Redis and the Linux kernel" for publication as an original research article in the Journal of Systems
Architecture.

Production systems let operators change their cache replacement policy while they run: Redis
through its eviction-policy setting, and Linux by turning the multi-generational LRU on or off.
The manuscript examines what the old policy leaves behind at such a switch and when switching pays
off. We show from the Redis source and with direct probes that per-object metadata is not
converted, measure the resulting miss-ratio penalty, and present a patch that translates the
metadata at the switch with no per-object memory cost. The patch removes about two thirds of the
penalty in the direction where it occurs; its lazy variant pauses the server for under 10 ms at four
million keys. We also measure the cost of the Linux MGLRU toggle in a KVM testbed with verified
memory pressure, and compare static, oracle and online switching in both systems. All experiments
were specified before they were run, and we report every result, including the negative ones:
online switching did not beat the best static policy overall, and our LFU-to-LRU translations were
slightly worse than no translation.

The work concerns operating-system memory management and the system software of in-memory caches,
which fall within the journal's scope.

This manuscript has not been published and is not under consideration elsewhere. It follows an
earlier study by our group, the HAP study, which is not yet published; its repository is cited in
the manuscript. That study measured whether switching policies pays off on recorded traces. This
manuscript asks a different question, what state a switch leaves behind and whether translating it
helps, and its results come from new experiments. We reuse only application traces from that
repository. All authors have approved the submission. The code, patch and raw results are available
at https://github.com/anoneurx/runtime-policy-switching.

Sincerely,

Mohsin Ghaffar Ghouri (corresponding author)
Department of Artificial Intelligence, School of Artificial Intelligence (SAI)
University of Management and Technology (UMT), C-II Johar Town, Lahore 54770, Pakistan
mohsin.ghouri@umt.edu.pk
