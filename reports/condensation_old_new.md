# Condensation record: OLD -> NEW, per main-text section

Generated 2026-12-10. OLD = `main_acmart_template.tex.bak-20261210-condense`; NEW = current `main_acmart_template.tex`.
Every number in NEW was checked to occur in the previous manuscript or supplement (none new). Every condensed OLD paragraph is preserved verbatim in Supplement Section "Full Text of Paragraphs Condensed in the Main Text" (label `sec:supp-moved-full`). The tables for state-aware search, the oracle counterexamples, the noise floor (with its figure) and LeCaR/CACHEUS moved to the supplement unchanged.

| Section | OLD words | NEW words |
|---|---|---|
| Background and Related Work | 306 | 179 |
| The Headroom Audit Protocol (HAP) | 1301 | 1147 |
| Replay Versus State-Carrying Execution | 976 | 706 |
| Evaluation Design | 623 | 616 |
| Simulator and Oracle Validation | 498 | 346 |
| Planted Controls: Known Ground Truth (Synthetic) | 979 | 662 |
| Confirmatory Study: HAP on a Held-Out Production Corpus | 1103 | 885 |
| Real-System and Object-Size Checks | 1155 | 815 |
| Exploratory Case Study: HAP on the 88-Trace Corpus | 2324 | 1311 |
| Statistical Analysis of the Controllers | 729 | 365 |
| Applying HAP to Published Policy Claims | 757 | 394 |
| Discussion, Threats to Validity, and Limitations | 1493 | 1473 |
| Reproducibility and Conclusion | 271 | 250 |
| Dataset and Trace Conversion Methodology | 289 | 0 |

---

## Background and Related Work (`sec:related`)

### OLD

```latex
\section{Background and Related Work}
\label{sec:related}


Adaptive cache replacement spans three paradigms: (i)~continuous internal adaptation, such as ARC~\cite{arc}, CAR~\cite{car}, and DIP set-dueling~\cite{dip}; (ii)~online expert weighting, including ACME's use of multiple experts~\cite{acme02}, LeCaR~\cite{lecar}, and CACHEUS~\cite{cacheus}; and (iii)~epoch-based discrete policy switching driven by drift detectors (CUSUM~\cite{page}, Page--Hinkley~\cite{page}, ADWIN~\cite{adwin}, Gama et al.~\cite{gama}) and sampled shadow caches (SHARDS~\cite{shards}, miniature simulations~\cite{mini}). Recent learned and learning-augmented policies---including Hawkeye~\cite{hawkeye}, LRB~\cite{lrb}, 3L-Cache~\cite{l3cache}, LPR~\cite{lpr}, EACLOCK~\cite{eaclock}, Clock2Q+~\cite{clock2q}, and S4FIFO~\cite{s4fifo}---target single-policy robustness, while S3-FIFO~\cite{s3fifo} and SIEVE~\cite{sieve} demonstrate that lightweight FIFO-based scan resistance rivals complex adaptive structures. HAP also follows the literature on rigorous performance evaluation, which asks for repeated measurements, interval estimates that respect the experimental structure, and explicit reporting rules~\cite{georges07,kalibera13,hoefler15}; HAP applies these principles to the specific case of policy-switching claims. Large-scale studies such as Twitter's cache analysis~\cite{twitter} motivate evaluating across diverse workload regimes, and emerging GPU/eBPF memory schedulers~\cite{msched,gpuext} revive interest in runtime policy selection. More broadly, this problem relates to metrical task systems, learning-augmented caching with predictor switching~\cite{chledowski}, and expert-tracking/combination algorithms~\cite{mts,blumburch,hedge}. In particular, learning-augmented caching~\cite{lykouris,rohatgi} combines machine-learned next-request predictions with worst-case robust eviction rules (such as Marker or LRU) to achieve both consistency when predictions are accurate and robustness when they fail. Wei~\cite{wei} shows that combining \code{BlindOracle} with LRU is optimal among deterministic algorithms for learning-augmented caching, and Ch{\l}\k{e}dowski \emph{et al.}~\cite{chledowski} evaluate predictor-vs-robust switching empirically. Unlike online predictor-vs-robust algorithms that balance consistency and worst-case competitive ratios without hindsight, our DP observes all per-window policy losses and provides an empirical, model-relative hindsight benchmark rather than a new adaptive algorithm.

\textbf{Connection to expert tracking.} The DP used here is the standard offline tracking-the-best-expert problem with a switching cost: it uses the observed per-window miss counts for every candidate and selects the minimum-cost schedule. It is an evaluation oracle, not a new online tracking algorithm or a regret guarantee. The connection to tracking a changing best expert is classical~\cite{herbsterwarmuth}.
```

### NEW

```latex
\section{Background and Related Work}
\label{sec:related}


Adaptive cache replacement spans three paradigms: (i)~continuous internal adaptation, such as ARC~\cite{arc}, CAR~\cite{car} and DIP set-dueling~\cite{dip}; (ii)~online expert weighting, including ACME~\cite{acme02}, LeCaR~\cite{lecar} and CACHEUS~\cite{cacheus}; and (iii)~epoch-based discrete policy switching driven by drift detectors (CUSUM and Page--Hinkley~\cite{page}, ADWIN~\cite{adwin}; see the survey~\cite{gama}) and sampled shadow caches~\cite{shards,mini}. Learned and learning-augmented policies---Hawkeye~\cite{hawkeye}, LRB~\cite{lrb}, 3L-Cache~\cite{l3cache}, LPR~\cite{lpr}, EACLOCK~\cite{eaclock}, Clock2Q+~\cite{clock2q} and S4FIFO~\cite{s4fifo}---target single-policy robustness, while S3-FIFO~\cite{s3fifo} and SIEVE~\cite{sieve} show that lightweight FIFO-based scan resistance rivals complex adaptive structures. Large-scale workload studies~\cite{twitter} motivate evaluating across diverse regimes, and GPU/eBPF memory schedulers~\cite{msched,gpuext} revive interest in runtime policy selection. On the theory side the problem relates to metrical task systems~\cite{mts,blumburch}, expert combination~\cite{hedge}, and learning-augmented caching, which combines predictions with robust eviction rules to obtain consistency and robustness guarantees~\cite{lykouris,rohatgi,wei} and has been evaluated empirically~\cite{chledowski}. Those online algorithms act without hindsight. HAP's P1 is the standard offline tracking-the-best-expert computation with a switching cost~\cite{herbsterwarmuth}, used as an evaluation oracle, not as an algorithm or a regret guarantee. HAP applies the principles of rigorous performance evaluation---repeated measurement, intervals that respect the experimental structure, explicit reporting rules~\cite{georges07,kalibera13,hoefler15}---to policy-switching claims.
```

---

## The Headroom Audit Protocol (HAP) (`sec:protocol`)

### OLD

```latex
\section{The Headroom Audit Protocol (HAP)}
\label{sec:protocol}


\subsection{Definitions}
\label{sec:problem}
Let a trace be a sequence of page references $r_1, \dots, r_N$ with working-set size $\text{WSS} = |\{r_1,\dots,r_N\}|$ and cache capacity $C = \max(1, \operatorname{round}(f \cdot \text{WSS}))$ for capacity fraction $f \in \{0.01, 0.05, 0.10, 0.25, 0.50\}$. After a warm-up prefix of $N_{\text{warm}} = \min(100{,}000, \lfloor 0.1 N \rfloor)$ references, the remaining $N_{\text{eval}} = N - N_{\text{warm}}$ references are partitioned into $T = \lfloor N_{\text{eval}} / W \rfloor$ complete windows of length $W$ (trailing incomplete references $N_{\text{eval}} \bmod W$ are omitted so every window has equal weight).

We use \emph{static} to mean that the policy class is fixed for the entire trace/capacity evaluation; \emph{self-adaptive} policies (e.g., ARC, CAR, LeCaR, S3-FIFO) adapt internal state but are static in this sense because no policy-class switch occurs. We use \emph{externally switched} for a controller that changes the active policy class at runtime. We distinguish four quantities for a candidate policy pool $\mathcal{P}$ (HAP is defined for any pool; the case studies use three pools, Section~\ref{sec:method}):
\begin{itemize}
\item \textbf{Best Global Static Policy:} The single policy $p_{\text{glob}}^* \in \mathcal{P}$ minimizing mean miss ratio across all trace--capacity pairs $(i, f)$ of the corpus.
\item \textbf{Per-Pair Best Static Policy:} $p_{i,f}^* = \arg\min_{p \in \mathcal{P}} \text{MR}_{i,f,p}$, chosen ex post for each trace--capacity pair. By Jensen's inequality, $\mathbb{E}[\min_p \text{MR}_{i,f,p}] \le \min_p \mathbb{E}[\text{MR}_{i,f,p}]$.
\item \textbf{Independent-Replay Hindsight Oracle:} The minimum-cost schedule $(p_1,\dots,p_T) \in \mathcal{P}^T$ computed over independently replayed per-window miss counts $m_{t,p}$ with fixed transition penalty $c_{\text{switch}}$. We call its miss-ratio gain over the per-pair best static policy the \emph{independent-replay oracle gain}; it is a model-relative reference, not a universal bound on state-carrying execution (Section~\ref{sec:model}).
\item \textbf{State-Carrying Switching Execution:} Executing a schedule $(p_1,\dots,p_T)$ in a single live cache where switching at window boundaries transfers resident page IDs and coarse recency/frequency metadata via \code{switchTo()}.
\end{itemize}

\subsection{Protocol Steps}
\label{sec:hap-steps}
HAP is a seven-step protocol (P1--P7; P7 is optional and exploratory) for deciding whether discrete policy switching beats the best static policy on a trace corpus. Figure~\ref{fig:hap_pipeline} shows the order of the steps and Table~\ref{tab:hap-steps} gives, for every step, its input, its output, the condition under which the output is valid, and the decision rule that uses it. Throughout, $\delta$ is a materiality margin on the miss ratio that the analyst fixes before running HAP (we use $\delta=0.02$).

\textbf{Inputs and assumptions.} HAP takes a trace corpus $\mathcal{D}$ partitioned into workload families (clusters), capacity fractions $f$, a candidate pool $\mathcal{P}$, a window length $W$ (after warm-up $N_{\text{warm}}$), normalized switch costs $c_{\text{switch}}=\beta C$ with $\beta\in[0,1]$, and the margin $\delta$. Traces within a family may be correlated; distinct families are treated as independent. The pool should contain only policies whose implementations have been cross-checked, because implementation error of a few hundredths of a miss ratio is larger than the effects HAP is meant to detect (Section~\ref{sec:validation}).

\begin{figure}[t]
\centering
\small
\begin{tabular}{@{}p{0.96\columnwidth}@{}}
\toprule
\textbf{Inputs:} corpus $\mathcal{D}$ in families, capacities $f$, pool $\mathcal{P}$, window $W$, switch cost $c_{\text{switch}}=\beta C$, margin $\delta$. \\
$\downarrow$ \textbf{P1} Independent-replay oracle (Viterbi DP over per-window misses $m_{t,p}$). \\
$\downarrow$ \textbf{P2} Live state-carrying audit of the P1 schedule. \\
$\downarrow$ \textbf{P3} Noise-floor controls (stationary Zipf; shuffles as sensitivity). \\
$\downarrow$ \textbf{P4} Headroom decomposition (per-trace static, per-pair static, within-trace switching). \\
$\downarrow$ \textbf{P5} Family-cluster inference, Holm adjustment, non-superiority/equivalence at margin $\delta$. \\
$\downarrow$ \textbf{P6} State-aware beam search (achievable schedules; lower bound). \\
$\downarrow$ \textbf{P7} (optional, exploratory) one-time prefix selector. \\
\textbf{Outputs:} a decision per Table~\ref{tab:hap-steps}: material switching headroom found (with an achievable schedule), not found, or undetermined. \\
\bottomrule
\end{tabular}
\caption{The Headroom Audit Protocol (HAP) pipeline.}
\Description{A vertical flow list from the HAP inputs through steps P1 to P7 to the HAP decision.}
\label{fig:hap_pipeline}
\end{figure}

\begin{table*}[t]
\centering
\footnotesize
\caption{HAP steps: input, output, validity condition, and decision rule. $\delta$ is the materiality margin fixed in advance; ``gain'' is a miss-ratio reduction relative to the per-pair best static policy in the same pool unless stated.}
\label{tab:hap-steps}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.17\textwidth}>{\raggedright\arraybackslash}p{0.19\textwidth}>{\raggedright\arraybackslash}p{0.20\textwidth}>{\raggedright\arraybackslash}p{0.245\textwidth}@{}}
\toprule
Step & Input & Output & Validity condition & Decision rule \\
\midrule
P1 Independ\-ent-replay oracle & Per-window misses $m_{t,p}$ of every $p\in\mathcal{P}$, each replayed alone from warm state; $\beta$ & Minimum-cost schedule $\sigma^*$ and gain $g(\beta)$ & Model-relative: bounds state-carrying execution in neither direction (Prop.~\ref{prop:nobound}) & Never report $g(\beta)$ as achievable or as a ceiling. Use it to pick pairs and costs for P2/P6 and as input to P3/P4. \\
P2 Live audit & $\sigma^*$ from P1 & Live miss ratio of $\sigma^*$ in one state-carrying cache; $d=\text{live}-\text{replay}$ & Needed whenever switching cannot carry all policy state (ghost lists, private metadata) & Report pairs with $d>0$, $d<0$, $d=0$ and a CI for mean $d$. If the CI excludes 0, P1 values must not be quoted as switching gains. \\
P3 Noise floor & Stationary Zipf controls matched in length, WSS, $C$, $W$ & P1 gain distribution on controls; corrected gain & Controls must lack phase structure; block shuffles keep block structure and are sensitivity only & If the corrected gain is below $\delta$, or if more than 5\% of control pairs reach $\delta$, treat P1 headroom as selection noise. \\
P4 Decomposition & Static miss ratios per pair; P1 miss ratio & Shares of the gap over $p^*_{\text{glob}}$: per-trace static, per-pair static, within-trace switching & Descriptive; components are not noise-corrected & If the per-trace static share exceeds the within-trace share (CI of the difference above 0), recommend per-workload static selection before switching. \\
P5 Inference & Per-pair differences, family labels & Family-cluster bootstrap CIs, Holm-adjusted $p$, MDE, non-superiority and equivalence at $\delta$ & At least about 20--30 independent clusters; families independent & Claim a controller gain only if its Holm-adjusted test rejects and the CI lies below 0. Claim ``no material gain'' only if the lower CI bound exceeds $-\delta$ (non-superiority). Claim equivalence only if both bounds lie within $\pm\delta$. \\
P6 State-aware beam & Pool, $\beta$, beam width $B$ & Feasible state-carrying schedule $\hat\sigma$ and gain $\hat g$ & $\hat g$ is an achievable lower bound for the migration mechanism used (Prop.~\ref{prop:beam}); not an upper bound & If $\hat g\ge\delta$ on a pair, material switching headroom exists there, with $\hat\sigma$ as witness. If $\hat g<\delta$ everywhere, report ``none found'', not ``none exists''. \\
P7 Prefix selector (optional) & First 10\% of each trace & Static policy chosen on the prefix, scored on the rest & Exploratory; no cross-validation & Use only as a baseline that a switching controller should beat. \\
\bottomrule
\end{tabular}
\end{table*}

\textbf{Step details.} P1 solves the Viterbi DP of Section~\ref{sec:model} in $\mathcal{O}(TP)$ time and space. P2 executes $\sigma^*$ with the same \code{switchTo()} migration used by the online controllers. P3 uses stationary iid and support-matched Zipf controls as the primary null; block-shuffled controls are a sensitivity because they keep $W$-reference blocks. P4 splits the gap between the global best static policy and the P1 oracle into the per-trace, per-pair, and within-trace components reported in Supplement Section~\ref{S-sec:res_ablation} and Table~\ref{tab:pool-headroom-split}. P5 resamples families, not pairs, because capacities of one trace and traces of one family are correlated. P6 carries the actual cache state along each beam path at a cost of $\mathcal{O}(TBP)$ window replays. P7 is the ``select, don't switch'' baseline.

\subsection{Practitioner Guidance: How to Use HAP}
\label{sec:practitioner}
\begin{enumerate}[leftmargin=*]
\item \textbf{Fix $\delta$, the pool and the hypotheses before running anything.} Cross-check every pool policy against an independent implementation first.
\item \textbf{Screen with P1 and P3.} If the noise-corrected P1 gain is below $\delta$ at every cost of interest, stop: there is no material headroom under the replay model either.
\item \textbf{Never quote P1 as a switching gain.} Run P2. When live and replay disagree, use P6 to find achievable schedules.
\item \textbf{Decompose (P4).} If most of the gap is per-trace static choice, a per-workload static selector (P7) is the cheaper target.
\item \textbf{Infer at the family level (P5)} and state non-superiority or equivalence at $\delta$, not just ``no significant difference''.
\end{enumerate}
```

### NEW

```latex
\section{The Headroom Audit Protocol (HAP)}
\label{sec:protocol}


\subsection{Definitions}
\label{sec:problem}
A trace is a sequence of page references $r_1, \dots, r_N$ with working-set size $\text{WSS} = |\{r_1,\dots,r_N\}|$; the cache capacity is $C = \max(1, \operatorname{round}(f \cdot \text{WSS}))$ for capacity fraction $f \in \{0.01, 0.05, 0.10, 0.25, 0.50\}$. After a warm-up prefix of $N_{\text{warm}} = \min(100{,}000, \lfloor 0.1 N \rfloor)$ references, the remaining references are split into $T$ complete windows of length $W$; a trailing incomplete window is omitted so that every window has equal weight. A policy is \emph{static} if its policy class is fixed for the whole trace--capacity evaluation; self-adaptive policies such as ARC or S3-FIFO are static in this sense. A controller is \emph{externally switched} if it changes the active policy class at run time. For a candidate pool $\mathcal{P}$ we distinguish:
\begin{itemize}
\item the \textbf{global best static policy} $p_{\text{glob}}^*$, with the lowest mean miss ratio over all trace--capacity pairs;
\item the \textbf{per-pair best static policy} $p_{i,f}^* = \arg\min_{p} \text{MR}_{i,f,p}$, chosen ex post for each pair;
\item the \textbf{independent-replay hindsight oracle}: the minimum-cost schedule $(p_1,\dots,p_T)\in\mathcal{P}^T$ over independently replayed per-window miss counts $m_{t,p}$ with transition penalty $c_{\text{switch}}$; its gain over $p_{i,f}^*$ is model-relative, not a bound on state-carrying execution (Section~\ref{sec:model});
\item \textbf{state-carrying execution}: running a schedule in one live cache, where a switch at a window boundary transfers resident page IDs and coarse recency/frequency metadata via \code{switchTo()}.
\end{itemize}

\subsection{Protocol Steps}
\label{sec:hap-steps}
HAP has seven steps (P1--P7; P7 is optional and exploratory) for deciding whether discrete policy switching beats the best static policy on a trace corpus (Figure~\ref{fig:hap_pipeline}). Table~\ref{tab:hap-steps} gives, for every step, its input, its output, when the output is valid, and the decision rule that uses it. $\delta$ is a materiality margin on the miss ratio, fixed before running HAP (we use $\delta=0.02$, which is lenient; Section~\ref{sec:discussion}). HAP takes a corpus $\mathcal{D}$ partitioned into workload families (traces within a family may be correlated; families are treated as independent), capacity fractions $f$, a pool $\mathcal{P}$, a window length $W$, normalized switch costs $c_{\text{switch}}=\beta C$ with $\beta\in[0,1]$, and $\delta$. The pool should contain only cross-checked implementations, because implementation error of a few hundredths of a miss ratio exceeds the effects HAP is meant to detect (Section~\ref{sec:validation}).

\begin{figure}[t]
\centering
\small
\begin{tabular}{@{}p{0.96\columnwidth}@{}}
\toprule
\textbf{Inputs:} corpus $\mathcal{D}$ in families, capacities $f$, pool $\mathcal{P}$, window $W$, switch cost $c_{\text{switch}}=\beta C$, margin $\delta$. \\
$\downarrow$ \textbf{P1} Independent-replay oracle (Viterbi DP over per-window misses $m_{t,p}$). \\
$\downarrow$ \textbf{P2} Live state-carrying audit of the P1 schedule. \\
$\downarrow$ \textbf{P3} Noise-floor controls (stationary Zipf; shuffles as sensitivity). \\
$\downarrow$ \textbf{P4} Headroom decomposition (per-trace static, per-pair static, within-trace switching). \\
$\downarrow$ \textbf{P5} Family-cluster inference, Holm adjustment, non-superiority/equivalence at margin $\delta$. \\
$\downarrow$ \textbf{P6} State-aware beam search (achievable schedules; lower bound). \\
$\downarrow$ \textbf{P7} (optional, exploratory) one-time prefix selector. \\
\textbf{Outputs:} a decision per Table~\ref{tab:hap-steps}: material switching headroom found (with an achievable schedule), not found, or undetermined. \\
\bottomrule
\end{tabular}
\caption{The Headroom Audit Protocol (HAP) pipeline.}
\Description{A vertical flow list from the HAP inputs through steps P1 to P7 to the HAP decision.}
\label{fig:hap_pipeline}
\end{figure}

\begin{table*}[t]
\centering
\footnotesize
\caption{HAP steps: input, output, validity condition, and decision rule. $\delta$ is the materiality margin fixed in advance; ``gain'' is a miss-ratio reduction relative to the per-pair best static policy in the same pool unless stated.}
\label{tab:hap-steps}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.17\textwidth}>{\raggedright\arraybackslash}p{0.19\textwidth}>{\raggedright\arraybackslash}p{0.20\textwidth}>{\raggedright\arraybackslash}p{0.245\textwidth}@{}}
\toprule
Step & Input & Output & Validity condition & Decision rule \\
\midrule
P1 Independ\-ent-replay oracle & Per-window misses $m_{t,p}$ of every $p\in\mathcal{P}$, each replayed alone from warm state; $\beta$ & Minimum-cost schedule $\sigma^*$ and gain $g(\beta)$ & Model-relative: bounds state-carrying execution in neither direction (Prop.~\ref{prop:nobound}) & Never report $g(\beta)$ as achievable or as a ceiling. Use it to pick pairs and costs for P2/P6 and as input to P3/P4. \\
P2 Live audit & $\sigma^*$ from P1 & Live miss ratio of $\sigma^*$ in one state-carrying cache; $d=\text{live}-\text{replay}$ & Needed whenever switching cannot carry all policy state (ghost lists, private metadata) & Report pairs with $d>0$, $d<0$, $d=0$ and a CI for mean $d$. If the CI excludes 0, P1 values must not be quoted as switching gains. \\
P3 Noise floor & Stationary Zipf controls matched in length, WSS, $C$, $W$ & P1 gain distribution on controls; corrected gain & Controls must lack phase structure; block shuffles keep block structure and are sensitivity only & If the corrected gain is below $\delta$, or if more than 5\% of control pairs reach $\delta$, treat P1 headroom as selection noise. \\
P4 Decomposition & Static miss ratios per pair; P1 miss ratio & Shares of the gap over $p^*_{\text{glob}}$: per-trace static, per-pair static, within-trace switching & Descriptive; components are not noise-corrected & If the per-trace static share exceeds the within-trace share (CI of the difference above 0), recommend per-workload static selection before switching. \\
P5 Inference & Per-pair differences, family labels & Family-cluster bootstrap CIs, Holm-adjusted $p$, MDE, non-superiority and equivalence at $\delta$ & At least about 20--30 independent clusters; families independent & Claim a controller gain only if its Holm-adjusted test rejects and the CI lies below 0. Claim ``no material gain'' only if the lower CI bound exceeds $-\delta$ (non-superiority). Claim equivalence only if both bounds lie within $\pm\delta$. \\
P6 State-aware beam & Pool, $\beta$, beam width $B$ & Feasible state-carrying schedule $\hat\sigma$ and gain $\hat g$ & $\hat g$ is an achievable lower bound for the migration mechanism used (Prop.~\ref{prop:beam}); not an upper bound & If $\hat g\ge\delta$ on a pair, material switching headroom exists there, with $\hat\sigma$ as witness. If $\hat g<\delta$ everywhere, report ``none found'', not ``none exists''. \\
P7 Prefix selector (optional) & First 10\% of each trace & Static policy chosen on the prefix, scored on the rest & Exploratory; no cross-validation & Use only as a baseline that a switching controller should beat. \\
\bottomrule
\end{tabular}
\end{table*}

P1 solves the DP of Section~\ref{sec:model} in $\mathcal{O}(TP)$ time. P2 uses the same \code{switchTo()} migration as the online controllers. P3's primary null is stationary iid and support-matched Zipf controls; block shuffles keep $W$-reference blocks and are a sensitivity only. P5 resamples families, not pairs, because the capacities of one trace and the traces of one family are correlated. P6 costs $\mathcal{O}(TBP)$ window replays. P7 is the ``select, don't switch'' baseline.

\subsection{Practitioner Guidance}
\label{sec:practitioner}
\begin{enumerate}[leftmargin=*]
\item \textbf{Fix $\delta$, the pool and the hypotheses before running anything.} Cross-check every pool policy against an independent implementation first.
\item \textbf{Screen with P1 and P3.} If the noise-corrected P1 gain is below $\delta$ at every cost of interest, stop: there is no material headroom under the replay model either.
\item \textbf{Never quote P1 as a switching gain.} Run P2. When live and replay disagree, use P6 to find achievable schedules.
\item \textbf{Decompose (P4).} If most of the gap is per-trace static choice, a per-workload static selector (P7) is the cheaper target.
\item \textbf{Infer at the family level (P5)} and state non-superiority or equivalence at $\delta$, not just ``no significant difference''.
\end{enumerate}
```

---

## Replay Versus State-Carrying Execution (`sec:model`)

### OLD

```latex
\section{Mathematical Model}
\label{sec:model}


Under the independent-replay model, each policy $p \in \mathcal{P}$ processes the full trace $[1, N_{\text{warm}} + TW]$ with its own warm cache state, producing integer per-window miss counts $m_{t,p} \in \{0,\dots,W\}$ for $t = 1,\dots,T$. Given normalized switch penalty $c_{\text{switch}} = \beta C$ ($\beta \in [0, 1]$, measured in miss-equivalents), the Viterbi dynamic program solves:
\begin{align}
\text{dp}[1][p] &= m_{1,p}, \label{eq:dp_init}\\
\text{dp}[t][p] &= m_{t,p} + \min_{q \in \mathcal{P}} \Bigl(\text{dp}[t-1][q] + c_{\text{switch}} \cdot \mathbf{1}[p \ne q]\Bigr), \label{eq:dp_rec}
\end{align}
for $t = 2,\dots,T$. Initial policy selection at $t=1$ is free. Ties in $\text{stay} \le \text{switch}$ break in favor of staying ($\mathbf{1}[p \ne q]=0$) to avoid zero-gain switches. Using running best and second-best predecessors $(q_1, q_2)$ per window, \eqref{eq:dp_rec} runs in $\mathcal{O}(TP)$ time and $\mathcal{O}(TP)$ space. Defining $S = \sum_{t=2}^T \mathbf{1}[p_t^* \ne p_{t-1}^*]$, the oracle objective ratio is $J^* = (\sum_{t=1}^T m_{t,p_t^*} + S \cdot c_{\text{switch}}) / (TW)$, and the net gain over the per-pair best static policy is $g(c_{\text{switch}}) = \text{MR}(p_{i,f}^*) - J^*$.

\textbf{Model scope and counterexample.} In the independent-replay model, every candidate policy replays the complete trace continuously with its own warm state; the DP chooses among its per-window miss counts and charges the specified switching cost. It does not simulate resident-state transfer. The DP returns an exact minimizer of this offline tracking objective (checked against brute force in \texttt{make test}), but independent replay is \emph{not} a universal bound on a single state-carrying cache. For $C=2$ and segments $r^{(1)}=(1,2,3,4)$ and $r^{(2)}=(1,4,5,4,5)$, full-trace replay gives 6 independent-DP misses, while state-carrying \code{MRU} $\to$ \code{LRU} gives 5 (Table~\ref{tab:oracle-counterexamples}). In the case study, state-carrying execution of the zero-cost DP schedule has more misses than independent replay on 151 of 264 pairs in the \code{all21} sensitivity pool (fewer on 9, ties on 104) and on 89 of 264 in the primary \code{controller6} pool (fewer on 36, ties on 139; Section~\ref{sec:results}). The idealized parallel-state result is an idealized counterfactual, not a shared-resident-set migration mechanism. Therefore, $g(c_{\text{switch}})$ is model-relative and should not be read as a bound for arbitrary state-carrying executions. The state-aware beam search in Section~\ref{sec:method} instead evaluates feasible state-carrying schedules directly, so its reported gains are achievable lower bounds rather than model-relative oracle values.

\subsection{Formal Properties of the Oracle and the Beam Search}
\label{sec:propositions}
HAP relies on three properties, stated here with proofs. Let $\mathcal{M}$ be the state-carrying mechanism of Section~\ref{sec:problem}: one cache of capacity $C$; when the schedule changes policy at a window boundary, the resident page IDs (ordered by last access) and coarse access counts are loaded into the new policy. For a schedule $\sigma=(\sigma_1,\dots,\sigma_T)$ with $S(\sigma)$ switches, let $J_{\text{IR}}(\sigma)=\sum_t m_{t,\sigma_t}+S(\sigma)\,c_{\text{switch}}$ be its independent-replay objective, and let $J_{\mathcal{M}}(\sigma)$ be the misses of executing $\sigma$ under $\mathcal{M}$ plus $S(\sigma)\,c_{\text{switch}}$. All example numbers below are asserted in \texttt{tests/validate\_oracle\_bound.cpp} and checked by \texttt{make test}.

\begin{proposition}[Independent replay bounds state-carrying execution in neither direction]\label{prop:nobound}
(a) There are instances with $\min_\sigma J_{\mathcal{M}}(\sigma) < \min_\sigma J_{\text{IR}}(\sigma)$; hence the independent-replay oracle gain is not an upper bound on achievable state-carrying gain. (b) There are instances in which the independent-replay minimizer $\sigma^*$ satisfies $J_{\mathcal{M}}(\sigma^*) > J_{\text{IR}}(\sigma^*)$; hence the oracle value need not be achievable, even by its own schedule.
\end{proposition}
\begin{proof}
(a) Take $C=2$, the two-policy pool \code{MRU} and \code{LRU}, $c_{\text{switch}}=0$, and segments $r^{(1)}=(1,2,3,4)$, $r^{(2)}=(1,4,5,4,5)$. Under independent replay each policy processes the whole trace with its own state. \code{MRU} misses all four references of $r^{(1)}$, holds $\{1,4\}$, and then misses on $5,4,5$ in $r^{(2)}$. \code{LRU} misses all four references of $r^{(1)}$, holds $\{3,4\}$, and then misses on $1$ and $5$. The per-segment counts are $(4,3)$ and $(4,2)$, so $\min_\sigma J_{\text{IR}}=4+2=6$. Under $\mathcal{M}$, run \code{MRU} on $r^{(1)}$ (4 misses; resident $\{1,4\}$) and switch to \code{LRU} with that resident set. \code{LRU} hits $1$ and $4$, misses once on $5$ (evicting $1$), then hits $4$ and $5$. The total is $4+1=5<6$.
(b) Take the $C=6$ instance in the test file (four windows of $W=20$, pool \code{LRU}, \code{MRU}, \code{S3-FIFO}, \code{ARC}; $c_{\text{switch}}=0$). The independent-replay minimizer is (\code{LRU}, \code{MRU}, \code{MRU}, \code{MRU}) with $J_{\text{IR}}=39$; executing it under $\mathcal{M}$ costs $63$ misses.
\end{proof}
The same file also contains a $C=4$ instance in which executing the oracle's own schedule under $\mathcal{M}$ gives fewer misses than the oracle value ($20$ vs.\ $27$). In the case study both directions occur: see Section~\ref{sec:results} for the pair counts per pool.

\begin{proposition}[Break-even condition]\label{prop:breakeven}
Let $\sigma^*$ minimize $J_{\text{IR}}$ for a switch cost $c_{\text{switch}}\ge 0$. Split $[1,T]$ into maximal dwells $D_1,\dots,D_{S+1}$ on which $\sigma^*$ is constant, with policies $q_1,\dots,q_{S+1}$ and $q_k\ne q_{k+1}$. Then every dwell entered by a switch saves at least $c_{\text{switch}}$ misses compared with staying on the previous policy:
\[
\Delta M_k=\sum_{t\in D_k}\bigl(m_{t,q_{k-1}}-m_{t,q_k}\bigr)\;\ge\;c_{\text{switch}},\qquad k=2,\dots,S+1 .
\]
With $L_k=|D_k|$ windows, the mean miss-ratio reduction over the dwell is therefore at least $\beta C/(W L_k)$, which is the break-even condition of Supplement Eq.~\eqref{S-eq:breakeven}. Moreover, $\sigma^*$ has positive net gain over a static policy $p$ if and only if $\sum_{t}(m_{t,p}-m_{t,\sigma^*_t})>S\,c_{\text{switch}}$.
\end{proposition}
\begin{proposition}[The state-aware beam value is an achievable lower bound]\label{prop:beam}
Fix a pair, a pool, and $c_{\text{switch}}$. Let $p^*$ be the per-pair best static policy, $\hat\sigma$ the schedule returned by the state-aware beam search, and $\hat g=J_{\mathcal{M}}(p^*)-J_{\mathcal{M}}(\hat\sigma)$ the reported gain. Let $G^*_{\mathcal{M}}=\max_\sigma\bigl[J_{\mathcal{M}}(p^*)-J_{\mathcal{M}}(\sigma)\bigr]$ over all window-boundary schedules. Then $0\le\hat g\le G^*_{\mathcal{M}}$.
\end{proposition}
Proofs of Propositions~\ref{prop:breakeven} and~\ref{prop:beam}, the break-even intuition behind Proposition~\ref{prop:breakeven}, and a worked example are in Supplement Section~\ref{S-sec:supp-proofs}.

\textbf{What is not claimed.} (i)~$\hat g$ is not an upper bound on $G^*_{\mathcal{M}}$: the beam keeps only $B\in\{1,4\}$ prefixes and may prune the best schedule. (ii)~$G^*_{\mathcal{M}}$ is specific to $\mathcal{M}$: a migration that also transfers ghost lists or full policy metadata is a different mechanism and may achieve more. (iii)~Switch points are restricted to window boundaries; finer switch points may achieve more. (iv)~By Proposition~\ref{prop:nobound}, the independent-replay oracle gain is not an upper bound either. This paper therefore gives no upper bound on state-carrying switching headroom. Belady's MIN gap ($0.0868$, Section~\ref{sec:discussion}) is reported only as an offline reference; we do not use it as a switching bound.
```

### NEW

```latex
\section{Replay Versus State-Carrying Execution}
\label{sec:model}


Under independent replay, each policy $p\in\mathcal{P}$ processes the whole trace with its own warm cache, producing per-window miss counts $m_{t,p}$. With $c_{\text{switch}} = \beta C$ in miss-equivalents, the Viterbi dynamic program is
\begin{align}
\text{dp}[1][p] &= m_{1,p}, \label{eq:dp_init}\\
\text{dp}[t][p] &= m_{t,p} + \min_{q \in \mathcal{P}} \Bigl(\text{dp}[t-1][q] + c_{\text{switch}} \cdot \mathbf{1}[p \ne q]\Bigr), \label{eq:dp_rec}
\end{align}
for $t = 2,\dots,T$, with ties broken in favour of staying. With $S$ switches, the oracle objective ratio is $J^* = (\sum_{t} m_{t,p_t^*} + S \cdot c_{\text{switch}}) / (TW)$ and the net gain is $g(c_{\text{switch}}) = \text{MR}(p_{i,f}^*) - J^*$. The DP is an exact minimizer of this offline objective (checked against brute force), but it does not simulate resident-state transfer, so it is not a bound on a single state-carrying cache.

\subsection{Properties Used by HAP}
\label{sec:propositions}
Let $\mathcal{M}$ be the state-carrying mechanism of Section~\ref{sec:problem}: one cache of capacity $C$; at a policy change, the resident page IDs (ordered by last access) and coarse access counts are loaded into the new policy. For a schedule $\sigma$ with $S(\sigma)$ switches, let $J_{\text{IR}}(\sigma)=\sum_t m_{t,\sigma_t}+S(\sigma)\,c_{\text{switch}}$ be its independent-replay objective and $J_{\mathcal{M}}(\sigma)$ the misses of executing $\sigma$ under $\mathcal{M}$ plus $S(\sigma)\,c_{\text{switch}}$. All example numbers are asserted in \texttt{tests/validate\_oracle\_bound.cpp} and checked by \texttt{make test} (Supplement Table~\ref{S-tab:oracle-counterexamples}).

\begin{proposition}[Independent replay bounds state-carrying execution in neither direction]\label{prop:nobound}
(a) There are instances with $\min_\sigma J_{\mathcal{M}}(\sigma) < \min_\sigma J_{\text{IR}}(\sigma)$; hence the independent-replay oracle gain is not an upper bound on achievable state-carrying gain. (b) There are instances in which the independent-replay minimizer $\sigma^*$ satisfies $J_{\mathcal{M}}(\sigma^*) > J_{\text{IR}}(\sigma^*)$; hence the oracle value need not be achievable, even by its own schedule.
\end{proposition}
\begin{proof}
(a) Take $C=2$, the two-policy pool \code{MRU} and \code{LRU}, $c_{\text{switch}}=0$, and segments $r^{(1)}=(1,2,3,4)$, $r^{(2)}=(1,4,5,4,5)$. Under independent replay each policy processes the whole trace with its own state. \code{MRU} misses all four references of $r^{(1)}$, holds $\{1,4\}$, and then misses on $5,4,5$ in $r^{(2)}$. \code{LRU} misses all four references of $r^{(1)}$, holds $\{3,4\}$, and then misses on $1$ and $5$. The per-segment counts are $(4,3)$ and $(4,2)$, so $\min_\sigma J_{\text{IR}}=4+2=6$. Under $\mathcal{M}$, run \code{MRU} on $r^{(1)}$ (4 misses; resident $\{1,4\}$) and switch to \code{LRU} with that resident set. \code{LRU} hits $1$ and $4$, misses once on $5$ (evicting $1$), then hits $4$ and $5$. The total is $4+1=5<6$.
(b) Take the $C=6$ instance in the test file (four windows of $W=20$, pool \code{LRU}, \code{MRU}, \code{S3-FIFO}, \code{ARC}; $c_{\text{switch}}=0$). The independent-replay minimizer is (\code{LRU}, \code{MRU}, \code{MRU}, \code{MRU}) with $J_{\text{IR}}=39$; executing it under $\mathcal{M}$ costs $63$ misses.
\end{proof}
The test file also contains a $C=4$ instance in which the oracle's own schedule executed under $\mathcal{M}$ has fewer misses than the oracle value ($20$ vs.\ $27$). Both directions occur on real traces (Sections~\ref{sec:holdout} and~\ref{sec:results}).

\begin{proposition}[Break-even condition]\label{prop:breakeven}
Let $\sigma^*$ minimize $J_{\text{IR}}$ for a switch cost $c_{\text{switch}}\ge 0$. Split $[1,T]$ into maximal dwells $D_1,\dots,D_{S+1}$ on which $\sigma^*$ is constant, with policies $q_1,\dots,q_{S+1}$ and $q_k\ne q_{k+1}$. Then every dwell entered by a switch saves at least $c_{\text{switch}}$ misses compared with staying on the previous policy:
\[
\Delta M_k=\sum_{t\in D_k}\bigl(m_{t,q_{k-1}}-m_{t,q_k}\bigr)\;\ge\;c_{\text{switch}},\qquad k=2,\dots,S+1 .
\]
With $L_k=|D_k|$ windows, the mean miss-ratio reduction over the dwell is therefore at least $\beta C/(W L_k)$, which is the break-even condition of Supplement Eq.~\eqref{S-eq:breakeven}. Moreover, $\sigma^*$ has positive net gain over a static policy $p$ if and only if $\sum_{t}(m_{t,p}-m_{t,\sigma^*_t})>S\,c_{\text{switch}}$.
\end{proposition}
\begin{proposition}[The state-aware beam value is an achievable lower bound]\label{prop:beam}
Fix a pair, a pool, and $c_{\text{switch}}$. Let $p^*$ be the per-pair best static policy, $\hat\sigma$ the schedule returned by the state-aware beam search, and $\hat g=J_{\mathcal{M}}(p^*)-J_{\mathcal{M}}(\hat\sigma)$ the reported gain. Let $G^*_{\mathcal{M}}=\max_\sigma\bigl[J_{\mathcal{M}}(p^*)-J_{\mathcal{M}}(\sigma)\bigr]$ over all window-boundary schedules. Then $0\le\hat g\le G^*_{\mathcal{M}}$.
\end{proposition}
Propositions~\ref{prop:breakeven} and~\ref{prop:beam} are elementary; their proofs and a worked example are in Supplement Section~\ref{S-sec:supp-proofs}.

\textbf{What is not claimed.} (i)~$\hat g$ is not an upper bound on $G^*_{\mathcal{M}}$: the beam keeps only $B\in\{1,4\}$ prefixes and may prune the best schedule. (ii)~$G^*_{\mathcal{M}}$ is specific to $\mathcal{M}$: a migration that also transfers ghost lists or full policy metadata is a different mechanism and may achieve more. (iii)~Switch points are restricted to window boundaries; finer switch points may achieve more. (iv)~By Proposition~\ref{prop:nobound}, the independent-replay oracle gain is not an upper bound either. This paper therefore gives no upper bound on state-carrying switching headroom. Belady's MIN gap ($0.0868$) is reported only as an offline reference (Table~\ref{tab:threats}).
```

---

## Evaluation Design (`sec:method`)

### OLD

```latex
\section{Experimental Methodology}
\label{sec:method}


All experiments run in a single-file C++17 simulator (\code{src/pathA_sim.cpp}, approximately 2,060 lines) implementing 21 policies: \code{S3-FIFO}~\cite{s3fifo}, \code{SIEVE}~\cite{sieve}, \code{ARC}~\cite{arc}, \code{CAR}~\cite{car}, \code{LIRS}~\cite{lirs}, \code{W-TinyLFU}~\cite{wtinylfu}, \code{2Q}~\cite{twoq}, \code{CLOCK-Pro}~\cite{clockpro}, \code{LeCaR}~\cite{lecar}, \code{CACHEUS}~\cite{cacheus}, \code{LHD}~\cite{lhd}, \code{DIP-set-duel}~\cite{dip}, \code{LPR-style}~\cite{lpr}, \code{3L-style}~\cite{l3cache}, \code{MGLRU-style}~\cite{mglru}, \code{LRB-style} (online SGD~\cite{lrb}, seed \code{4242}), \code{LRU}, \code{FIFO}, \code{CLOCK}, \code{LFU-A}, and \code{MRU}. Belady's MIN algorithm~\cite{belady} gives the offline optimal miss ratio for a fixed cache capacity and is computed across all 264 primary \code{(trace, capacity)} pairs (\code{results/reproduced_statistics/belady_min.csv}).

We evaluate 17 pre-specified online switching controllers (listed in the protocol file committed before the first run; not externally registered): \code{CUSUM}, \code{Page-Hinkley}, \code{ADWIN}, \code{Periodic} and \code{Random} triggers at three budgets each, plus \code{OracleTrig} (oracle switch boundaries) and \code{ContShadow} (every 10 epochs), all on the 6-policy \code{controller6} pool (\code{LRU}, \code{LFU-A}, \code{2Q}, \code{MRU}, \code{S3-FIFO}, \code{ARC}; \code{LFU-A} disagrees with \code{libCacheSim}, Section~\ref{sec:validation}). Four controllers were added after the first results (2026-12-04) and are post hoc throughout: two bandit selectors and two epoch-level expert-weighted adaptations of the ideas behind LeCaR and CACHEUS (\code{LeCaR-EW}, \code{CACHEUS-EW}), which are not the original algorithms. Controllers rank candidates with sampled shadow caches. In \code{switchTo()}, resident page IDs sorted by last access timestamp and access counts are loaded into the new policy; policy-specific ghost lists (\code{S3-FIFO} ghost, \code{ARC} $B_1/B_2$, \code{2Q} $A_{1\text{out}}$) cannot be preserved across heterogeneous policies. Budgets, shadow-sampling parameters, the post-hoc controllers' definitions and the shadow ablations are in Supplement Section~\ref{S-sec:supp-moved-controllers}.

\textbf{Matched oracle pools.} To separate the controller-pool restriction from switching headroom, we run the offline DP on three pools over the same trace-capacity pairs and per-window losses: \code{controller6} is the pool of the pre-specified controller study (Supplement Table~\ref{S-tab:h2} and Table~\ref{tab:state-aware}); it uses the six controller candidates; \code{LFU-A} disagrees with \code{libCacheSim}. \code{modern6} (whose policies all match our second implementation; all but \code{CAR} also match \code{libCacheSim}) shares \code{LRU}, \code{2Q}, \code{S3-FIFO}, and \code{ARC}, replacing \code{LFU-A} and \code{MRU} with \code{CAR} and \code{SIEVE}; and \code{all21} uses all implemented policies. The per-pair best static policy is computed within its pool. The global best static policy is the policy with the lowest mean miss ratio across the 264 primary pairs, also within its pool. We use equal pair weights and resample workload families for confidence intervals.

\textbf{Switch-cost modeling.} The primary normalized-cost sensitivity range is $\beta \in \{0$, $0.02$, $0.05$, $0.10$, $0.25\}$, with $\beta=0.50$ and the full-refill case $\beta=1$ reported as stress tests. These are assumed miss-equivalent costs, not measured hardware penalties; an empirical proxy calibrated from live execution is in Supplement Section~\ref{S-sec:supp-moved-calib}. 

\textbf{State-aware beam search (exploratory).} To measure what is achievable when switching preserves real cache state, we search over schedules at window boundaries while carrying the actual cache state along each candidate path. Each beam node stores the complete active-policy cache after executing its prefix. Staying advances that cache with the current policy; switching migrates resident page IDs, sorted by last access, plus coarse access counts into the new policy through the same \code{load()} path used by live execution. Beam width $B \in \{1,4\}$ retains the $B$ lowest-objective prefixes, where the objective is total misses plus $c_{\text{switch}}$ per switch. We evaluate $\beta \in \{0,0.05,0.10,0.25,1\}$ on the \code{controller6} and \code{all21} pools; the intermediate costs form a sensitivity sweep, with $\beta=0$ and $\beta=1$ as the primary endpoints. The beam is a heuristic, not an exhaustive optimum; because every retained path is feasible, its returned value is an achievable schedule and therefore a lower bound on achievable gain, not a universal upper bound. A no-switch best-static schedule is evaluated ex post and kept when the beam does not beat it, so the reported value is never worse than the best static policy. \code{controller6} is the pool of the pre-specified controller study, and we report the beam search for it, for \code{modern6}, and for \code{modern5}. All six candidates expose \code{resident()}/\code{load()}; \code{all21} is a sensitivity because policies without those hooks cold-start when entered.
\input{noise_floor_method}
```

### NEW

```latex
\section{Evaluation Design}
\label{sec:method}


\textbf{Simulator and policies.} All simulations except Section~\ref{sec:bytes} run in a single-file C++17 simulator (\code{src/pathA_sim.cpp}, approximately 2,060 lines) implementing 21 policies: \code{S3-FIFO}~\cite{s3fifo}, \code{SIEVE}~\cite{sieve}, \code{ARC}~\cite{arc}, \code{CAR}~\cite{car}, \code{LIRS}~\cite{lirs}, \code{W-TinyLFU}~\cite{wtinylfu}, \code{2Q}~\cite{twoq}, \code{CLOCK-Pro}~\cite{clockpro}, \code{LeCaR}~\cite{lecar}, \code{CACHEUS}~\cite{cacheus}, \code{LHD}~\cite{lhd}, \code{DIP-set-duel}~\cite{dip}, \code{LPR-style}~\cite{lpr}, \code{3L-style}~\cite{l3cache}, \code{MGLRU-style}~\cite{mglru}, \code{LRB-style} (online SGD~\cite{lrb}, seed \code{4242}), \code{LRU}, \code{FIFO}, \code{CLOCK}, \code{LFU-A}, and \code{MRU}. Belady's MIN~\cite{belady} is computed for all 264 primary case-study pairs as an offline reference.

\textbf{Pools.} \code{controller6} (\code{LRU}, \code{LFU-A}, \code{2Q}, \code{MRU}, \code{S3-FIFO}, \code{ARC}) is the pool of the pre-specified controller study. \code{modern6} replaces \code{LFU-A} and \code{MRU} with \code{CAR} and \code{SIEVE}; all its policies match our second implementation and all but \code{CAR} match \code{libCacheSim}. \code{modern5} is \code{modern6} without \code{CAR}, and \code{all21} uses every implemented policy as a sensitivity. Best static policies are computed within each pool, with equal pair weights.

\textbf{Controllers.} We evaluate 17 pre-specified online switching controllers (listed in the protocol file committed before the first run; not externally registered): \code{CUSUM}, \code{Page-Hinkley}, \code{ADWIN}, \code{Periodic} and \code{Random} triggers at three budgets each, plus \code{OracleTrig} (oracle switch boundaries) and \code{ContShadow} (every 10 epochs), all on \code{controller6}. Four controllers were added after the first results (2026-12-04) and are post hoc throughout: two bandit selectors and two epoch-level expert-weighted adaptations of the ideas behind LeCaR and CACHEUS (\code{LeCaR-EW}, \code{CACHEUS-EW}), which are not the original algorithms. Controllers rank candidates with sampled shadow caches. In \code{switchTo()}, resident page IDs sorted by last access and access counts are loaded into the new policy; policy-specific ghost lists (\code{S3-FIFO} ghost, \code{ARC} $B_1/B_2$, \code{2Q} $A_{1\text{out}}$) cannot be preserved across heterogeneous policies. Budgets, shadow settings and shadow ablations are in Supplement Section~\ref{S-sec:supp-moved-controllers}.

\textbf{Switch costs and state-aware search.} The primary normalized-cost range is $\beta \in \{0, 0.02, 0.05, 0.10, 0.25\}$, with $\beta=0.50$ and full refill ($\beta=1$) as stress tests. These are assumed miss-equivalent costs, not measured hardware penalties; an empirical proxy calibrated from live execution is in Supplement Section~\ref{S-sec:supp-moved-calib}. P6 searches window-boundary schedules while carrying the actual cache along each path: staying advances the cache with the current policy, and switching migrates resident IDs and coarse counts through the same \code{load()} path as live execution. Beam width $B\in\{1,4\}$ keeps the lowest-objective prefixes (misses plus $c_{\text{switch}}$ per switch). The no-switch best static schedule is evaluated ex post and kept when the beam does not beat it. Every retained path is feasible, so the value is an achievable lower bound, not an upper bound. We run $\beta \in \{0,0.05,0.10,0.25,1\}$ ($\beta=0$ and $1$ primary) on \code{controller6}, \code{modern6}, \code{modern5} and \code{all21}; \code{all21} is a sensitivity because policies without \code{resident()}/\code{load()} cold-start when entered.
\input{noise_floor_method}

\textbf{Exploratory case-study corpus.} The exploratory case study uses 88 traces from 30 workload families (Table~\ref{tab:sources}). Most are not production traces: 60 ($68.2\%$) are page traces of 15 instrumented program kernels that we wrote and ran ourselves (0.30M references each, median WSS 3,907), and they yield only $2$--$5$ windows at $W=50\text{k}$--$100\text{k}$. Because the kernels dominate, the case-study magnitudes are not representative of production workloads, and the kernels attenuate measured headroom (Supplement Table~\ref{S-tab:corpus-skew}); all confirmatory claims rest on the held-out production corpus (Section~\ref{sec:holdout}), which contains no kernel traces. The other 28 traces are 10 real-application page traces captured with \code{LD_PRELOAD} (\code{SQLite}, \code{git}, Python ETL; 0.31M--2.29M references; post-map page faults are not captured), 12 public FIU block-I/O traces~\cite{fiu,pdl} (median WSS 156,736; $\ge 31\%$ compulsory first-touch misses) and 6 public PDL storage/cache traces~\cite{pdl,msr,twitter} (1.00M-reference prefixes, median WSS 171,824). Both public sets were obtained from the CMU PDL cacheDatasets collection~\cite{pdl}; their records are mapped to dense IDs in first-touch order, discarding request size and read/write flags. The primary evaluation uses $W=50\text{k}$ at $1\%$--$10\%$ WSS (264 pairs); results are reported trace-weighted, family-macro (30 families) and source-equal (4 sources).

\begin{table}[t]
\centering
\footnotesize
\caption{Exploratory case-study corpus (88 traces, 30 families; 60 traces are self-generated kernel traces)}
\label{tab:sources}
\resizebox{\columnwidth}{!}{\input{table_sources}}
\end{table}
```

---

## Simulator and Oracle Validation (`sec:validation`)

### OLD

```latex
\section{Simulator and Oracle Validation}
\label{sec:validation}


We implemented both internal validation (\code{tests/validate_simulator.cpp}, \code{tests/run_tests.py}) and a cross-check against a second implementation written by the authors (\code{tests/external_validation/}):
\begin{itemize}
\item \textbf{Hand-worked \& invariant checks:} Exact hit/miss matches for \code{LRU} (10 misses), \code{FIFO} (9 misses), and \code{MRU} (7 misses) on $\{1,2,3,4,1,2,5,1,2,3,4,5\}$ ($C=3$), repeated-reference checks ($C=1,2$), scan resistance, and capacity monotonicity.
\item \textbf{Viterbi DP vs.\ brute force:} Exhaustive $P^T$ enumeration ($P=4, T=5$, $1{,}024$ schedules) matched \code{solveDPOracle()} to $10^{-12}$ across $c_{\text{switch}} \in \{0, 15, 35, 100\}$.
\item \textbf{State-carrying vs.\ independent replay:} These models need not order schedules in one direction. Table~\ref{tab:oracle-counterexamples} reports a $C=2$ full-trace warm-state example (6 independent-replay misses versus 5 for state-carrying \code{MRU}$\to$\code{LRU}), a $C=6$ case where the independent DP schedule has 39 misses but its state-carrying execution has 63, and a three-phase case where both have 62. At $C=6$ and $c_{\text{switch}}=C$, the DP schedule has no switch and both models have 43 misses. All table values are generated from and asserted by \code{tests/validate\_oracle\_bound.cpp}.
\item \textbf{Third-party cross-check against \code{libCacheSim}~\cite{libcachesim} (matched measurement span).} On six traces (three instrumented kernels, one SQLite trace, MSR and FIU homes) at $1\%$, $5\%$ and $10\%$ WSS (18 configurations), with miss counts compared over the same evaluation span (Supplement Table~\ref{S-tab:lcs-matched}), \code{LRU}, \code{FIFO}, \code{CLOCK}, \code{ARC}, \code{SIEVE}, \code{2Q} and \code{MRU} pass all 18 configurations (maximum difference $0.0001$). \code{S3-FIFO} passes 13 of 18; each of the five differences disappears when a single \code{libCacheSim} implementation choice is switched to ours. \code{CAR} passes 2 of 18 (maximum difference $0.052$), although it matches our second implementation exactly; neither our \code{CAR} nor \code{libCacheSim}'s is exactly the published algorithm~\cite{car}. Because HC4's global best static policy is our \code{CAR}, we reran HC4 on the held-out corpus without it (pool \code{modern5}, exploratory): per-trace static choice is $56.9\%$ of the gap and within-trace switching $27.4\%$, and their difference $0.0023$ $[0.0004, 0.0044]$ still excludes 0. Replacing our \code{S3-FIFO} baseline by \code{libCacheSim}'s leaves all 17 pre-specified controllers non-superior on the held-out corpus, even at a margin of $0.005$ (exploratory). \code{LeCaR} passes 12 of 18 (randomised); \code{LFU-A}, \code{LIRS}, \code{CLOCK-Pro}, \code{CACHEUS}, \code{W-TinyLFU} and \code{LHD} pass at most 3 of 18 (differences up to $0.95$). Our \code{CACHEUS} is degenerate: it reproduces \code{LRU} exactly on all 264 pairs, appears only in the \code{all21} sensitivity pool, and the published-claim audit (Section~\ref{sec:published}) uses \code{libCacheSim}'s \code{CACHEUS} instead. \code{DIP-set-duel}, \code{LRB-style} and the other ``-style'' approximations have no counterpart. Consequences: \code{controller6} contains one policy that fails (\code{LFU-A}); \code{modern6} contains one (\code{CAR}); the \code{all21} pool contains seven failing and five uncheckable policies and stays a sensitivity analysis. The full diagnosis is in Supplement Sections~\ref{S-sec:supp-moved-lcs} and~\ref{S-sec:supp-diag}.
\item \textbf{Second implementation:} \code{LRU}, \code{FIFO}, \code{ARC}, \code{SIEVE}, \code{2Q} and \code{CAR} match our Python reference exactly in 11 configurations; \code{S3-FIFO} (which enforces $|S|+|M|\le C$) matches exactly in 10 of the 11 and differs by 42 misses ($0.0002$ miss ratio) in the remaining one (Supplement Table~\ref{S-tab:extval}). Because the second implementation was written by the same authors, this check guards against coding slips, not against a shared misreading of a policy's specification; the \code{libCacheSim} check below does that.
\end{itemize}

\input{oracle_counterexamples}
```

### NEW

```latex
\section{Simulator and Oracle Validation}
\label{sec:validation}


\textbf{Internal checks.} Hand-worked traces give exact hit/miss counts for \code{LRU}, \code{FIFO} and \code{MRU}; invariant tests cover repeated references, scan resistance and capacity monotonicity; and exhaustive enumeration of all $1{,}024$ schedules ($P=4$, $T=5$) matched the DP to $10^{-12}$ (\code{tests/validate_simulator.cpp}, \code{tests/run_tests.py}). A second implementation written by the authors matches \code{LRU}, \code{FIFO}, \code{ARC}, \code{SIEVE}, \code{2Q} and \code{CAR} exactly in 11 configurations and \code{S3-FIFO} in 10 of 11 (Supplement Table~\ref{S-tab:extval}); because it has the same authors, it guards against coding slips, not against a shared misreading of a policy.

\textbf{Third-party cross-check against \code{libCacheSim}~\cite{libcachesim}.} On six traces (three instrumented kernels, one SQLite trace, MSR and FIU homes) at $1\%$, $5\%$ and $10\%$ WSS (18 configurations), with miss counts compared over the same evaluation span (Supplement Table~\ref{S-tab:lcs-matched}), \code{LRU}, \code{FIFO}, \code{CLOCK}, \code{ARC}, \code{SIEVE}, \code{2Q} and \code{MRU} pass all 18 configurations (maximum difference $0.0001$). \code{S3-FIFO} passes 13 of 18; each of the five differences disappears when a single \code{libCacheSim} implementation choice is switched to ours. \code{CAR} passes 2 of 18 (maximum difference $0.052$), although it matches our second implementation exactly; neither our \code{CAR} nor \code{libCacheSim}'s is exactly the published algorithm~\cite{car}. Because HC4's global best static policy is our \code{CAR}, we reran HC4 on the held-out corpus without it (pool \code{modern5}, exploratory): per-trace static choice is $56.9\%$ of the gap and within-trace switching $27.4\%$, and their difference $0.0023$ $[0.0004, 0.0044]$ still excludes 0. Replacing our \code{S3-FIFO} baseline by \code{libCacheSim}'s leaves all 17 pre-specified controllers non-superior on the held-out corpus, even at a margin of $0.005$ (exploratory). \code{LeCaR} passes 12 of 18 (randomised); \code{LFU-A}, \code{LIRS}, \code{CLOCK-Pro}, \code{CACHEUS}, \code{W-TinyLFU} and \code{LHD} pass at most 3 of 18 (differences up to $0.95$). Our \code{CACHEUS} is degenerate: it reproduces \code{LRU} exactly on all 264 pairs, appears only in the \code{all21} sensitivity pool, and the published-claim audit (Section~\ref{sec:published}) uses \code{libCacheSim}'s \code{CACHEUS} instead. \code{DIP-set-duel}, \code{LRB-style} and the other ``-style'' approximations have no counterpart. \emph{Consequences:} \code{controller6} contains one policy that fails (\code{LFU-A}); \code{modern6} contains one (\code{CAR}); \code{all21} contains seven failing and five uncheckable policies and stays a sensitivity analysis. The full diagnosis is in Supplement Sections~\ref{S-sec:supp-moved-lcs} and~\ref{S-sec:supp-diag}.
```

---

## Planted Controls: Known Ground Truth (Synthetic) (`sec:planted`)

### OLD

```latex
\section{Planted Controls: Known Ground Truth (Synthetic, Not Real-Workload Results)}
\label{sec:planted}


A protocol that finds no headroom on real traces must also be shown to find headroom where it exists. We therefore ran two synthetic controls with known phase structure. Both were specified, with their pass criteria, and committed before any planted trace was generated; v2 was also pushed publicly before it was run.

\subsection{Planted Control v1: Pass/Fail}
\label{sec:res_planted}
We pre-stated a planted control and its pass criteria before running it (\code{PLANTED_CONTROL_SPEC.md}). Each synthetic trace joins two phase types with disjoint pages. Phase A is a cyclic loop over $1.5C$ pages. Phase B reuses a hot set of $0.5C$ pages (80\% of references) mixed with one-time cold pages. Phase boundaries are known. We used four layouts (A$\to$B aligned, A$\to$B mid-window, B$\to$A, and A/B/A/B), $C\in\{1000,4000\}$, and three seeds: 24 planted traces of $1.1$M references. Twelve single-phase traces (A only, B only) are negative controls with no phase change. P1 used the simulator's full pool; P2 executed the P1 schedule in one live cache.

\textbf{The primary criterion failed.} At $\beta=0$ and $W=50{,}000$, the independent-replay oracle found a gain above $0.02$ on only $6/24$ planted traces; we required at least $16/24$. All six are A/B/A/B traces (three phase changes). With a single phase change, the best static policy in the pool (\code{DIP-set-duel} on 16 traces, \code{LIRS} on 8) adapts to both phases, and the oracle gain is $0.0002$--$0.0159$. At $W=5{,}000$ the oracle exceeds $0.02$ on $15/24$ planted traces. Gain does not increase with $\beta$ for any trace (mean $0.0121$ at $\beta=0$ vs.\ $0.0080$ at $\beta=1$, $W=50{,}000$), as the DP objective guarantees.

\textbf{Negative controls.} All 12 single-phase traces stay at or below $0.02$ at $W=50{,}000$ (maximum $0.0022$). At $W=5{,}000$, however, 6 of 12 exceed $0.02$ (maximum $0.0573$, a deterministic loop with no phase change). This is a small-window false positive with a known null, and it supports HAP's caution about small windows (P3). The existing stationary Zipf controls (Table~\ref{tab:noise-floor-controls}) give $0/1{,}584$ observations at or above $0.02$ at $\beta=0$ for both $W=50{,}000$ and $W=5{,}000$.

\textbf{Live execution (descriptive).} Executing the planted P1 schedules in one state-carrying cache (P2) retained a gain above $0.02$ on $0/24$ traces; on average the live miss ratio was $0.0651$ \emph{worse} than the best static policy. On this generator, the independent-replay oracle overstates achievable switching gain, which is the failure mode P2 is designed to catch.

\textbf{Reading.} The control shows that P1 detects planted switching gain only when phases recur often enough that no single adaptive policy covers them, and that P2 can reverse an apparent gain. It does not show that HAP has high power to detect a single regime change against a strong self-adaptive pool. Script: \code{reproduction/pathA_study/planted_control.py}; outputs: \code{results/planted_control/}.

\subsection{Planted Control v2: Detection Rate vs.\ Ground Truth}
\label{sec:res_planted_v2}
v1 asked a pass/fail question with a single phase pair and the \code{all21} pool. v2 (\code{PLANTED_CONTROL_V2_SPEC.md}) measures how often HAP detects planted gain as a function of the number of phase changes $K\in\{1,3,7,15\}$ and of a ground-truth gain computed without HAP's search steps. Three phase types use disjoint pages: A (cyclic loop over $1.5C$ pages), B (80\% of references to $0.5C$ hot pages, 20\% to never-reused pages), and D (every page referenced exactly twice, $0.5C$ references apart). Traces alternate between two types, (A,B), (A,D) or (B,D), over $1.6$M evaluated references with phase boundaries on window boundaries; $C\in\{1000,4000\}$, three seeds: 72 planted traces and 18 single-type negative controls. \emph{Ground truth} $g_{\text{true}}$: for each phase type we pick the pool policy with the fewest replay misses on that type's windows, execute the resulting phase-aligned schedule in one state-carrying cache, and compare it with the best static policy. The pre-stated criteria (\code{modern6}, $W=50{,}000$) are PV1, P6 detects gain $\ge 0.02$ on at least 80\% of planted traces with $g_{\text{true}}\ge 0.04$; PV2, P2 keeps the live gain below $0.02$ on at least 80\% of traces where P1 reports $\ge 0.02$ but $g_{\text{true}}<0.02$; PV3, neither P1 nor P6 reaches $0.02$ on any negative control.

\textbf{Pre-stated criteria.} \emph{PV1 passed}: all 18 planted traces with $g_{\text{true}}\ge 0.04$ (all of them (A,D) traces) were detected by P6, and also by P1 and P2. \emph{PV3 passed}: on the 18 negative controls P1 and P6 stay at $0.0000$ at $W=50{,}000$. \emph{PV2 was not evaluable} in \code{modern6}: no planted trace had P1 gain $\ge 0.02$ with $g_{\text{true}}<0.02$. In the \code{all21} sensitivity pool that set has 12 traces, and P2 keeps the live gain below $0.02$ on all 12, as intended. At $W=10{,}000$ one negative control reaches a P1 gain of $0.026$; P6 stays at $0$.

\textbf{An unplanned finding: replay understates achievable gain.} On (A,B) traces with $K\ge 3$, P6 found gains of $0.079$--$0.127$ ($W=50{,}000$; 18 of 18 traces), although $g_{\text{true}}<0.02$ and P1 reported less than $0.02$ on every one of them. The beam's schedules are phase-aligned: on one trace ($K=3$, $C=1000$) it runs \code{2Q} on loop phases and \code{SIEVE} on hot-set phases and reaches a live miss ratio of $0.372$, against $0.477$ for the best static policy. Our ground truth instead picked the hot-set policy by \emph{independent-replay} misses (\code{ARC}), which does poorly when entered live after a phase change. So in this generator, independent replay both chose the wrong policy and understated the achievable switching gain by about $0.1$, which is the direction of Proposition~\ref{prop:nobound}(a); only the state-aware search (P6) found it. With one phase change ($K=1$) no step detects gain on (A,B), because \code{2Q} is close to best on both phases. The (B,D) pair carries no planted gain in \code{modern6} ($g_{\text{true}}\le 0$), because \code{2Q} or \code{SIEVE} is near-best on both types.

\textbf{Reading.} v1 showed that P1 misses a single regime change against a strong adaptive pool. v2 shows that when material gain exists, HAP finds it (PV1), stays silent without phase structure (PV3), and needs P6, because replay-based steps can miss achievable state-carrying gain entirely. Per-$K$ detection rates for both pools and both windows are in the supplement. Script: \code{reproduction/pathA_study/planted_control_v2.py}; outputs \code{results/planted_control_v2/}.
```

### NEW

```latex
\section{Planted Controls: Known Ground Truth (Synthetic)}
\label{sec:planted}


A protocol that finds no headroom on real traces must also find headroom where it exists. Two synthetic controls with known phase structure were specified, with pass criteria, and committed before any planted trace was generated; v2 was also pushed publicly before it was run. Full designs and per-$K$ detection rates are in Supplement Sections~\ref{S-sec:supp-moved-full} and~\ref{S-sec:supp-planted-v2}.

\subsection{Planted Control v1: the Primary Criterion Failed}
\label{sec:res_planted}
Each trace joins two phase types with disjoint pages (A: a cyclic loop over $1.5C$ pages; B: 80\% of references to a $0.5C$ hot set, the rest one-time pages) in four layouts, $C\in\{1000,4000\}$ and three seeds: 24 planted traces of $1.1$M references and 12 single-phase negative controls, with the full pool. At $\beta=0$ and $W=50{,}000$, P1 found a gain above $0.02$ on only $6/24$ planted traces; we required at least $16/24$. All six are A/B/A/B traces. With a single phase change, the best static policy (\code{DIP-set-duel} on 16 traces, \code{LIRS} on 8) adapts to both phases and the oracle gain is $0.0002$--$0.0159$. At $W=5{,}000$, P1 exceeds $0.02$ on $15/24$ planted traces but also on 6 of 12 negative controls (maximum $0.0573$, a deterministic loop with no phase change): a small-window false positive with a known null, which P3 is meant to catch. At $W=50{,}000$ the negative controls stay at or below $0.02$ (maximum $0.0022$). Executed live (P2), the planted P1 schedules kept a gain above $0.02$ on $0/24$ traces and were on average $0.0651$ \emph{worse} than the best static policy. v1 therefore shows that P1 detects planted gain only when phases recur often enough that no single adaptive policy covers them, and that P2 can reverse an apparent gain. It does not show that HAP has high power against a single regime change with a strong self-adaptive pool.

\subsection{Planted Control v2: Detection Against Ground Truth}
\label{sec:res_planted_v2}
v2 varies the number of phase changes $K\in\{1,3,7,15\}$ over three phase types (A and B as above; D: every page referenced exactly twice, $0.5C$ references apart), alternating two types per trace over $1.6$M evaluated references: 72 planted traces and 18 single-type negative controls. The ground truth $g_{\text{true}}$ executes, in one state-carrying cache, the phase-aligned schedule that uses for each phase type the pool policy with the fewest replay misses on that type. Pre-stated criteria (\code{modern6}, $W=50{,}000$): PV1, P6 detects gain $\ge 0.02$ on at least 80\% of planted traces with $g_{\text{true}}\ge 0.04$; PV2, P2 keeps the live gain below $0.02$ on at least 80\% of traces where P1 reports $\ge 0.02$ but $g_{\text{true}}<0.02$; PV3, neither P1 nor P6 reaches $0.02$ on any negative control.

\emph{PV1 passed}: all 18 traces with $g_{\text{true}}\ge 0.04$ (all of them (A,D) traces) were detected by P6, and also by P1 and P2. \emph{PV3 passed}: P1 and P6 stay at $0.0000$ on the negative controls at $W=50{,}000$ (at $W=10{,}000$ one reaches a P1 gain of $0.026$; P6 stays at $0$). \emph{PV2 was not evaluable} in \code{modern6}: no planted trace had P1 gain $\ge 0.02$ with $g_{\text{true}}<0.02$. In the \code{all21} sensitivity pool that set has 12 traces, and P2 keeps the live gain below $0.02$ on all 12.

\textbf{Unplanned finding: replay understates achievable gain.} On (A,B) traces with $K\ge 3$, P6 found gains of $0.079$--$0.127$ on 18 of 18 traces, although $g_{\text{true}}<0.02$ and P1 reported less than $0.02$ on every one. On one trace ($K=3$, $C=1000$) the beam runs \code{2Q} on loop phases and \code{SIEVE} on hot-set phases and reaches a live miss ratio of $0.372$, against $0.477$ for the best static policy; our ground truth had picked \code{ARC} by replay misses, which does poorly when entered live after a phase change. Independent replay thus chose the wrong policy and understated the achievable gain by about $0.1$, the direction of Proposition~\ref{prop:nobound}(a); only P6 found it. With $K=1$ no step detects gain on (A,B), and (B,D) carries no planted gain in \code{modern6}. When material gain exists, HAP finds it (PV1) and stays silent without phase structure (PV3), but only because it includes P6.
```

---

## Confirmatory Study: HAP on a Held-Out Production Corpus (`sec:holdout`)

### OLD

```latex
\section{Confirmatory Study: HAP on a Held-Out Production Corpus}
\label{sec:holdout}


Every analysis of the 88-trace corpus beyond H1--H3 is exploratory, and HAP itself was assembled after those data were seen (Section~\ref{sec:results}). To test the fixed protocol on traces it had not touched (though from the same public collection as 18 of the case-study traces), we pre-specified a second study in a public commit before downloading any of its traces: the selection rule, settings, five hypotheses, decision rules, and secondary analyses were committed and pushed to the public repository first (\code{PREREGISTRATION_HOLDOUT.md}; the push time is the registration record), and the analysis script was committed and pushed before the first held-out simulation.

\textbf{Corpus.} The traces come from the public libCacheSim/CMU PDL trace collection~\cite{pdl,libcachesim}. From a snapshot of its listing, a seeded rule drew 8 traces each from MSR Cambridge~\cite{msr}, CloudPhysics, Twitter~\cite{twitter}, Alibaba block and Tencent block, and took every trace of Meta Storage, Meta CDN, Wikipedia and Tencent Photo, excluding every file used in the 88-trace study. Each trace contributes its first $5$M requests (accepted if it has at least $1$M requests and $10{,}000$ distinct objects); objects are unit-size, as before. All 53 drawn traces met the acceptance rule (no rejections): 8 each from MSR, CloudPhysics, Twitter, Alibaba and Tencent block, 5 Meta Storage, 3 Meta CDN, 3 Wikipedia and 2 Tencent Photo, giving 159 trace--capacity pairs and $259.9$M requests (median prefix $5$M requests, median WSS $1.77$M objects). Unlike the 88-trace corpus, every trace is a production trace and none is an instrumented kernel.

\textbf{Settings and hypotheses.} Capacities, warm-up and $W=50{,}000$ are as in Section~\ref{sec:problem}. The primary pool is \code{modern6}, whose six policies are all cross-checked; \code{controller6} is a sensitivity. The 17 pre-specified controllers run with \code{modern6} candidates. Inference resamples traces (each trace's three capacities form one cluster; $B=10{,}000$), with the nine strata as a sensitivity clustering. The confirmatory hypotheses are: \textbf{HC1} (P2) live execution of the $\beta=0$ replay schedule differs from replay (CI of the mean difference excludes 0); \textbf{HC2} (P6) the beam gain over the per-pair best static policy has upper CI bound below $\delta=0.02$; \textbf{HC3} (P5) all 17 controllers are non-superior to static \code{S3-FIFO} at margin $\delta$; \textbf{HC4} (P4) per-trace static choice exceeds within-trace switching (CI of the difference above 0); \textbf{HC5} (P3) at most 5\% of support-matched Zipf control pairs reach $\delta$.

\textbf{Results.} The outcomes met all five pre-specified decision rules (Table~\ref{tab:holdout}). This confirms less than the count suggests, for three reasons. First, the held-out traces were drawn from the same public collection (the CMU PDL cacheDatasets collection distributed with \code{libCacheSim}) as the 12 FIU and 6 PDL traces of the case study, and from some of the same sources (MSR, Twitter); no file was reused, but the study tests whether the case-study findings replicate on new traces from that collection, not on an independent population. Second, the direction of every hypothesis was known from the exploratory case study before HC1--HC5 were written, so they are replications of observed effects, not new predictions. Third, three of the five rules (HC2, HC3, HC5) compare against $\delta=0.02$, which is lenient; HC2 is not met at $\delta=0.005$ (Table~\ref{tab:margins}).

\begin{table*}[t]
\centering
\footnotesize
\caption{Pre-specified confirmatory results on the held-out production corpus (\texttt{modern6}, $W=50{,}000$, 159 pairs, 53 traces). Pair-weighted means with 95\% trace-cluster bootstrap CIs ($B=10{,}000$); the stratum-cluster sensitivity (9 clusters) is in brackets after the main CI. Source: \texttt{results/holdout/summary.json}. ``Rule met'' means the pre-specified decision rule was satisfied; Table~\ref{tab:margins} gives stricter margins.}
\label{tab:holdout}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.08\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.43\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}@{}}
\toprule
Hyp. & Decision rule & Result & Outcome \\
\midrule
HC1 (P2) & CI of mean (live $-$ replay) excludes 0 & $+0.0084$ $[0.0051, 0.0118]$ ($[0.0039, 0.0135]$); live worse on 130, better on 10, tied on 19 pairs & Rule met \\
HC2 (P6) & Upper CI bound of beam gain $<0.02$ & $0.0039$ $[0.0014, 0.0074]$ ($[0.0006, 0.0082]$); 9/159 pairs $\ge 0.02$ & Rule met \\
HC3 (P5) & All 17 controllers: lower CI bound of $\Delta$ vs.\ \code{S3-FIFO} $>-0.02$ & 17/17 non-superior; 17/17 also equivalent within $\pm0.02$; $\Delta$ from $+0.0019$ to $+0.0048$; largest compatible improvement $0.0018$; 7 CIs above 0 (worse) & Rule met \\
HC4 (P4) & CI of (per-trace static $-$ within-trace switching) $>0$ & Gap over global best static (\code{CAR}) $0.0090$: per-trace $0.0052$ ($57.5\%$), per-pair $0.0011$ ($12.4\%$), within-trace $0.0027$ ($30.2\%$); difference $0.0025$ $[0.0006, 0.0046]$ & Rule met \\
HC5 (P3) & $\le 5\%$ of control pairs reach $0.02$ & $0/159$ (maximum P1 gain $0.0008$) & Rule met \\
\bottomrule
\end{tabular}
\end{table*}

\textbf{Replay is neither achievable nor a ceiling on production traces.} Executing the zero-cost independent-replay schedule live gives a mean miss ratio of $0.5478$, which is worse than the per-pair best static policy ($0.5422$), not better (HC1). At the same time the state-aware search reaches $0.5382$, below the replay oracle's own value ($0.5394$), and finds $9$ pairs with gain $\ge 0.02$ where replay finds one. The largest achievable gain is $0.2018$ (MSR \code{prxy_0} at $1\%$ WSS). Both directions of Proposition~\ref{prop:nobound} therefore occur in production data: replay overstates what its own schedule achieves and understates what a state-aware schedule achieves, as in planted control v2. Achievable gain is concentrated by source: per-stratum mean beam gain is $0.0158$ on MSR, $0.0059$ on Alibaba, $0.0024$ on CloudPhysics, $0.0019$ on Tencent block, and $0.0000$ on Twitter, Meta Storage, Meta CDN, Wikipedia and Tencent Photo.

\textbf{Controllers.} On this corpus every pre-specified controller is within $\pm 0.02$ of static \code{S3-FIFO} (equivalence, not only non-superiority), and none is reliably better. Among the post-hoc controllers, \code{Bandit-EpsGreedy} is reliably worse ($+0.0080$ $[0.0031, 0.0128]$); \code{Bandit-UCB}, \code{LeCaR-EW} and \code{CACHEUS-EW} have CIs that include 0.

\textbf{Secondary analyses.} At full refill ($\beta=1$, S2) the live and replay schedules nearly coincide (difference $-0.0003$ $[-0.0010, 0.0000]$; 153 of 159 pairs tied), so the HC1 effect is specific to schedules that switch, and the beam gain falls to $0.0011$ $[0.0000, 0.0032]$. In the \code{controller6} pool (S1), HC1 and HC2 repeat in direction: live minus replay is $0.0131$ $[0.0099, 0.0164]$ (live worse on 135 of 159 pairs) and the beam gain is $0.0027$ $[0.0007, 0.0059]$. All 17 pre-specified controllers are reliably worse than static \code{S3-FIFO} in that pool (mean differences $0.015$--$0.030$; smallest lower CI bound $0.0079$), so non-superiority holds but equivalence does not. HC4 does not replicate there: with \code{S3-FIFO} as the global best static policy, per-trace static choice is $56.3\%$ of the gap and within-trace switching $32.8\%$, but their difference $0.0025$ $[-0.0005, 0.0058]$ has a CI that includes 0.

\textbf{Caveat.} HC4's global best static policy is \code{CAR}, which disagrees with \code{libCacheSim} (Section~\ref{sec:validation}); the decomposition is a statement about our implementations. Without \code{CAR} the conclusion is unchanged (Section~\ref{sec:validation}). The modern6 pool and all decision rules were fixed before the data were seen, as pre-specified.
```

### NEW

```latex
\section{Confirmatory Study: HAP on a Held-Out Production Corpus}
\label{sec:holdout}


HAP was assembled after the case-study data were seen (Section~\ref{sec:results}). To test the fixed protocol on traces it had not touched (though from the same public collection as 18 of the case-study traces), we pre-specified a second study in a public commit before downloading any of its traces: the selection rule, settings, five hypotheses, decision rules and secondary analyses were pushed first (\code{PREREGISTRATION_HOLDOUT.md}), and the analysis script was pushed before the first held-out simulation.

\textbf{Corpus.} From a snapshot of the libCacheSim/CMU PDL collection listing~\cite{pdl,libcachesim}, a seeded rule drew 8 traces each from MSR Cambridge~\cite{msr}, CloudPhysics, Twitter~\cite{twitter}, Alibaba block and Tencent block, and took every trace of Meta Storage (5), Meta CDN (3), Wikipedia (3) and Tencent Photo (2), excluding every file used in the case study. Each trace contributes its first $5$M requests; all 53 met the acceptance rule, giving 159 trace--capacity pairs and $259.9$M requests (median WSS $1.77$M objects). Objects are unit-size, and no trace is an instrumented kernel.

\textbf{Settings and hypotheses.} Capacities, warm-up and $W=50{,}000$ are as in Section~\ref{sec:problem}. The primary pool is \code{modern6}; \code{controller6} is a sensitivity. The 17 pre-specified controllers run with \code{modern6} candidates. Inference resamples traces (each trace's three capacities form one cluster; $B=10{,}000$), with the nine source strata as a sensitivity clustering. The hypotheses are: \textbf{HC1} (P2) live execution of the $\beta=0$ replay schedule differs from replay; \textbf{HC2} (P6) the beam gain over the per-pair best static policy has upper CI bound below $\delta=0.02$; \textbf{HC3} (P5) all 17 controllers are non-superior to static \code{S3-FIFO} at margin $\delta$; \textbf{HC4} (P4) per-trace static choice exceeds within-trace switching; \textbf{HC5} (P3) at most 5\% of support-matched Zipf control pairs reach $\delta$.

\textbf{Results.} The outcomes met all five pre-specified decision rules (Table~\ref{tab:holdout}). This confirms less than the count suggests, for three reasons. First, the held-out traces were drawn from the same public collection (the CMU PDL cacheDatasets collection distributed with \code{libCacheSim}) as the 12 FIU and 6 PDL traces of the case study, and from some of the same sources (MSR, Twitter); no file was reused, but the study tests whether the case-study findings replicate on new traces from that collection, not on an independent population. Second, the direction of every hypothesis was known from the exploratory case study before HC1--HC5 were written, so they are replications of observed effects, not new predictions. Third, three of the five rules (HC2, HC3, HC5) compare against $\delta=0.02$, which is lenient; HC2 is not met at $\delta=0.005$ (Table~\ref{tab:margins}).

\begin{table*}[t]
\centering
\footnotesize
\caption{Pre-specified confirmatory results on the held-out production corpus (\texttt{modern6}, $W=50{,}000$, 159 pairs, 53 traces). Pair-weighted means with 95\% trace-cluster bootstrap CIs ($B=10{,}000$); the stratum-cluster sensitivity (9 clusters) is in brackets after the main CI. Source: \texttt{results/holdout/summary.json}. ``Rule met'' means the pre-specified decision rule was satisfied; Table~\ref{tab:margins} gives stricter margins.}
\label{tab:holdout}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.08\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.43\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}@{}}
\toprule
Hyp. & Decision rule & Result & Outcome \\
\midrule
HC1 (P2) & CI of mean (live $-$ replay) excludes 0 & $+0.0084$ $[0.0051, 0.0118]$ ($[0.0039, 0.0135]$); live worse on 130, better on 10, tied on 19 pairs & Rule met \\
HC2 (P6) & Upper CI bound of beam gain $<0.02$ & $0.0039$ $[0.0014, 0.0074]$ ($[0.0006, 0.0082]$); 9/159 pairs $\ge 0.02$ & Rule met \\
HC3 (P5) & All 17 controllers: lower CI bound of $\Delta$ vs.\ \code{S3-FIFO} $>-0.02$ & 17/17 non-superior; 17/17 also equivalent within $\pm0.02$; $\Delta$ from $+0.0019$ to $+0.0048$; largest compatible improvement $0.0018$; 7 CIs above 0 (worse) & Rule met \\
HC4 (P4) & CI of (per-trace static $-$ within-trace switching) $>0$ & Gap over global best static (\code{CAR}) $0.0090$: per-trace $0.0052$ ($57.5\%$), per-pair $0.0011$ ($12.4\%$), within-trace $0.0027$ ($30.2\%$); difference $0.0025$ $[0.0006, 0.0046]$ & Rule met \\
HC5 (P3) & $\le 5\%$ of control pairs reach $0.02$ & $0/159$ (maximum P1 gain $0.0008$) & Rule met \\
\bottomrule
\end{tabular}
\end{table*}

\textbf{Replay is neither achievable nor a ceiling on production traces.} Executing the zero-cost replay schedule live gives a mean miss ratio of $0.5478$, worse than the per-pair best static policy ($0.5422$), not better (HC1). The state-aware search reaches $0.5382$, below the replay oracle's own value ($0.5394$), and finds $9$ pairs with gain $\ge 0.02$ where replay finds one; the largest achievable gain is $0.2018$ (MSR \code{prxy_0} at $1\%$ WSS). Both directions of Proposition~\ref{prop:nobound} therefore occur in production data, as in planted control v2. Achievable gain is concentrated by source: per-stratum mean beam gain is $0.0158$ on MSR, $0.0059$ on Alibaba, $0.0024$ on CloudPhysics, $0.0019$ on Tencent block, and $0.0000$ on the other five sources.

\textbf{Controllers and secondary analyses.} Every pre-specified controller is within $\pm 0.02$ of static \code{S3-FIFO} and none is reliably better; among the post-hoc controllers \code{Bandit-EpsGreedy} is reliably worse ($+0.0080$ $[0.0031, 0.0128]$). At full refill ($\beta=1$) live and replay nearly coincide ($-0.0003$ $[-0.0010, 0.0000]$; 153 of 159 pairs tied), so the HC1 effect is specific to schedules that switch, and the beam gain falls to $0.0011$ $[0.0000, 0.0032]$. In \code{controller6}, HC1 and HC2 repeat in direction (live minus replay $0.0131$ $[0.0099, 0.0164]$; beam gain $0.0027$ $[0.0007, 0.0059]$); all 17 controllers are reliably worse than \code{S3-FIFO} there (smallest lower CI bound $0.0079$), so non-superiority holds but equivalence does not; and HC4 does not replicate (difference $0.0025$ $[-0.0005, 0.0058]$). HC4's global best static policy in \code{modern6} is \code{CAR}, which disagrees with \code{libCacheSim}; without \code{CAR} the conclusion is unchanged (Section~\ref{sec:validation}).
```

---

## Real-System and Object-Size Checks (`sec:realsystem`)

### OLD

```latex
\section{Real-System and Object-Size Checks}
\label{sec:realsystem}


Every result so far comes from simulation with unit-size objects. To test whether the main findings survive a real cache and variable object sizes, we pre-specified three further analyses on the held-out corpus in an addendum committed and pushed before any of their outcomes was computed (\code{PREREG_ADDENDUM_REALSYSTEM.md}). Because the corpus had already been used, these analyses are \emph{pre-specified but not blind to the corpus}. Implementation corrections made during the runs (for example, a Redis capacity calibration that overshot on traces with few distinct keys early on) are logged with their reasons in \code{results/holdout/DEVIATIONS.md}; every affected run was repeated.

\subsection{Redis: P1--P3 on a Real Cache}
\label{sec:redis}

\textbf{Setup.} We replayed all 159 held-out pairs against \code{redis-server} 8.0.6, with a fresh server for every run and default settings apart from \code{maxmemory}. The pool is Redis's own \code{allkeys-lru}, \code{allkeys-lfu} and \code{allkeys-random}. Each request is a pipelined \texttt{SET key x NX GET} (a nil reply is a miss), paced at up to $100{,}000$ requests/s. Live switching uses \texttt{CONFIG SET maxmemory-policy} at window boundaries. The \code{maxmemory} value is calibrated per pair so that the cache holds $C$ keys; the achieved key count averaged $0.994\,C$ (it falls below $C$ only while the cache first fills). Every policy runs twice from scratch (repeats A and B). The $\beta=0$ replay-oracle schedule chosen on repeat A is then executed live. Here $R_A$ is the replay-oracle value on A, $R_B$ the same schedule's replay value on B, $L$ the live miss ratio, and $S_B$ the miss ratio on B of the static policy that was best on A. Inference uses the held-out bootstrap (trace clusters, $B=10{,}000$).

\textbf{Results.} The outcomes met all four pre-specified decision rules (Table~\ref{tab:realsystem}); these analyses were pre-specified after the corpus had been used, and RS4's rule is not met at $\delta=0.005$ (Table~\ref{tab:margins}). Executing the replay oracle's schedule live is worse than replay (RS1; live worse on 124, better on 31, tied on 4 pairs). Most of this is not selection on noise: against the independent repeat the gap is still $+0.0040$ (RS2), while selection on noise accounts for only $R_B-R_A=0.0005$ $[0.0002, 0.0008]$. Live switching is also worse than the best static policy: $S_B-L=-0.0028$ $[-0.0047, -0.0012]$ (RS3), and only 1 of 159 pairs gains $0.02$ or more (MSR \code{proj_0} at $1\%$ WSS, $0.0277$). The replay oracle's apparent gain over the best static policy on the same repeat, $0.0016$ $[0.0009, 0.0025]$, is close to the apparent gain from a pool holding the same policy twice, $0.0012$ $[0.0009, 0.0015]$, which never reaches $0.02$ (RS4; maximum $0.0072$). On a real cache, then, most of the replay oracle's gain is at the noise floor, and executing its schedule loses that gain and more. This repeats the simulated HC1 finding in a system we did not write.

\textbf{Descriptive.} Redis \code{allkeys-lru}, which samples 5 keys, had a median miss ratio $0.0016$ above our exact LRU. In an unpaced microbenchmark, switching between \code{lru} and \code{lfu} at every window left throughput at a median $0.989\times$ the static rate, and one \texttt{CONFIG SET} took a median of $49\,\mu$s, the same as a \texttt{PING} ($48\,\mu$s). In Redis, therefore, the switch itself costs almost nothing; the loss comes from the state the new policy inherits. The single server thread did not always sustain the target rate (the median run took $1.07\times$ its nominal duration, the slowest $1.49\times$). Per-policy results and per-stratum overheads are in Supplement Section~\ref{S-sec:supp-realsystem}.

\subsection{Object Sizes: P2 and P6 with Byte Capacity}
\label{sec:bytes}

\textbf{Setup.} We fetched the same 53 prefixes again, this time keeping each request's object size; an object keeps the size it has at first appearance. The capacity is $f\times$ byte-WSS, and the primary metric is the byte miss ratio. A new size-aware simulator (\code{src/bytesim.cpp}) implements the pool \code{size5} $=\{$\code{LRU}, \code{CLOCK}, \code{2Q}, \code{S3-FIFO}, \code{SIEVE}$\}$. With all sizes set to 1 it matches our validated simulator exactly for four policies and within $0.0003$ for \code{S3-FIFO}. At a switch the new policy starts empty and receives the old policy's most recently used objects that fit, each carrying its access count. We ran HAP's P1 (replay oracle), P2 (live execution of the replay schedule) and P6 (beam of width 4, $\beta=0$) on all 159 pairs.

\textbf{Results.} Both pre-specified decision rules were met (Table~\ref{tab:realsystem}); for the P6 value, BH2 is met only at margins of $0.01$ or more (Table~\ref{tab:margins}). Live execution of the replay schedule is worse than replay by $+0.0049$ byte miss ratio (BH1; live worse on 132, better on 9, tied on 18 pairs). BH2, as registered, scores the raw width-4 beam: its gain over the per-pair best static policy is $0.0021$, reaching $0.02$ on 4 pairs (maximum $0.0883$, MSR \code{web_2} at $10\%$). The raw beam can prune the static schedule and end worse than the best static policy, which happened on 50 pairs. P6 as defined in Table~\ref{tab:hap-steps}, and as implemented in our main simulator, falls back to the best static schedule in that case; the P6 value is therefore $0.0034$ $[0.0018, 0.0055]$, also far below $0.02$. Object miss ratio on the same runs gives the same picture: $+0.0052$ $[0.0034, 0.0073]$ for BH1 and $0.0031$ $[0.0008, 0.0061]$ for the raw beam. HAP's two central findings therefore do not depend on unit-size objects. The metric does matter, though: on $20.8\%$ of pairs the best static policy by byte miss ratio differs from the best by object miss ratio. HAP's P4 and P5 should therefore be run on the metric the system actually optimizes.

\begin{table*}[t]
\centering
\footnotesize
\caption{Pre-specified real-system (Redis, RS) and object-size (BH) results on the held-out corpus (159 pairs, 53 traces). Means with 95\% trace-cluster bootstrap CIs ($B=10{,}000$); the stratum-cluster sensitivity is in brackets after the main CI. RS3's quantity is a gain, so negative values mean that live switching is worse than the best static policy. ``Rule met'' means the pre-specified decision rule was satisfied; Table~\ref{tab:margins} gives stricter margins. Sources: \texttt{results/redis\_study/summary.json}, \texttt{results/bytesim/summary.json}.}
\label{tab:realsystem}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.41\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}@{}}
\toprule
Hyp. & Decision rule & Result & Outcome \\
\midrule
RS1 (P2) & CI of mean $(L-R_A)$ excludes 0 & $+0.0045$ $[0.0027, 0.0065]$ ($[0.0016, 0.0083]$); live worse on 124, better on 31 & Rule met \\
RS2 (P2) & CI of mean $(L-R_B)$ excludes 0 & $+0.0040$ $[0.0023, 0.0060]$ ($[0.0013, 0.0078]$); live worse on 115, better on 39 & Rule met \\
RS3 & Upper CI bound of $S_B-L$ $<0.02$ & $-0.0028$ $[-0.0047, -0.0012]$ ($[-0.0056, -0.0007]$); 1/159 pairs $\ge 0.02$ & Rule met \\
RS4 (P3) & Same-policy noise gain $\ge 0.02$ on $\le 5\%$ of pairs & $0/159$ (mean $0.0012$, max $0.0072$); oracle gain $G=0.0016$ & Rule met \\
BH1 (P2) & CI of mean (live $-$ replay), byte MR, excludes 0 & $+0.0049$ $[0.0033, 0.0069]$ ($[0.0024, 0.0078]$); live worse on 132, better on 9 & Rule met \\
BH2 (P6) & Upper CI bound of beam gain (byte MR) $<0.02$ & Raw beam (as registered): $0.0021$ $[0.0002, 0.0045]$ ($[0.0001, 0.0041]$); 4/159 pairs $\ge 0.02$. P6 with no-switch fallback: $0.0034$ $[0.0018, 0.0055]$ & Rule met \\
\bottomrule
\end{tabular}
\end{table*}
```

### NEW

```latex
\section{Real-System and Object-Size Checks}
\label{sec:realsystem}


To test whether the main findings survive a real cache and variable object sizes, we pre-specified further analyses on the held-out corpus in an addendum pushed before any outcome was computed (\code{PREREG_ADDENDUM_REALSYSTEM.md}). Because the corpus had already been used, these analyses are \emph{pre-specified but not blind to the corpus}. Implementation corrections made during the runs are logged in \code{results/holdout/DEVIATIONS.md}, and every affected run was repeated. Full setups are in Supplement Sections~\ref{S-sec:supp-moved-full} and~\ref{S-sec:supp-realsystem}.

\subsection{Redis: P1--P3 on a Real Cache}
\label{sec:redis}
We replayed all 159 pairs against \code{redis-server} 8.0.6 with its own \code{allkeys-lru}, \code{allkeys-lfu} and \code{allkeys-random} policies, a fresh server per run, and \code{maxmemory} calibrated so that the cache holds $C$ keys (achieved mean $0.994\,C$). Live switching uses \texttt{CONFIG SET maxmemory-policy} at window boundaries. Every policy runs twice (repeats A and B); the $\beta=0$ replay schedule chosen on A is executed live. $R_A$ is its replay value on A, $R_B$ its replay value on B, $L$ the live miss ratio, and $S_B$ the miss ratio on B of the static policy that was best on A.

The outcomes met all four pre-specified decision rules (Table~\ref{tab:realsystem}); RS4's rule is not met at $\delta=0.005$ (Table~\ref{tab:margins}). Live execution of the replay schedule is worse than replay (RS1), and most of this is not selection on noise: against the independent repeat the gap is still $+0.0040$ (RS2), while selection on noise accounts for only $R_B-R_A=0.0005$ $[0.0002, 0.0008]$. Live switching is also worse than the best static policy ($S_B-L=-0.0028$; RS3). The replay oracle's apparent gain over the best static policy, $0.0016$ $[0.0009, 0.0025]$, is close to the apparent gain from a pool holding the same policy twice, $0.0012$ $[0.0009, 0.0015]$ (RS4). On a real cache, then, most of the replay oracle's gain is at the noise floor, and executing its schedule loses that gain and more. A \texttt{CONFIG SET} took a median of $49\,\mu$s, the same as a \texttt{PING} ($48\,\mu$s), so the loss comes from the state the new policy inherits, not from the switch itself.

\subsection{Object Sizes: P2 and P6 with Byte Capacity}
\label{sec:bytes}
We fetched the same 53 prefixes with object sizes (each object keeps its size at first appearance), set capacity to $f\times$ byte-WSS, and scored the byte miss ratio with a size-aware simulator (\code{src/bytesim.cpp}) over the pool \code{size5} $=\{$\code{LRU}, \code{CLOCK}, \code{2Q}, \code{S3-FIFO}, \code{SIEVE}$\}$; with unit sizes it matches our validated simulator exactly for four policies and within $0.0003$ for \code{S3-FIFO}. At a switch the new policy receives the old policy's most recently used objects that fit, with their access counts.

Both pre-specified decision rules were met (Table~\ref{tab:realsystem}); for the P6 value, BH2 is met only at margins of $0.01$ or more (Table~\ref{tab:margins}). Live execution of the replay schedule is worse than replay by $+0.0049$ byte miss ratio (BH1). BH2, as registered, scores the raw width-4 beam, which can prune the static schedule and end worse than the best static policy (50 pairs); P6 as defined in Table~\ref{tab:hap-steps} falls back to the best static schedule, giving $0.0034$ $[0.0018, 0.0055]$. Object miss ratio gives the same picture. With byte capacities only the overstatement direction is shown: the beam does not beat the replay value. The metric matters: on $20.8\%$ of pairs the best static policy by byte miss ratio differs from the best by object miss ratio, so P4 and P5 should be run on the metric the system optimizes.

\begin{table*}[t]
\centering
\footnotesize
\caption{Pre-specified real-system (Redis, RS) and object-size (BH) results on the held-out corpus (159 pairs, 53 traces). Means with 95\% trace-cluster bootstrap CIs ($B=10{,}000$); the stratum-cluster sensitivity is in brackets after the main CI. RS3's quantity is a gain, so negative values mean that live switching is worse than the best static policy. ``Rule met'' means the pre-specified decision rule was satisfied; Table~\ref{tab:margins} gives stricter margins. Sources: \texttt{results/redis\_study/summary.json}, \texttt{results/bytesim/summary.json}.}
\label{tab:realsystem}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.41\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}@{}}
\toprule
Hyp. & Decision rule & Result & Outcome \\
\midrule
RS1 (P2) & CI of mean $(L-R_A)$ excludes 0 & $+0.0045$ $[0.0027, 0.0065]$ ($[0.0016, 0.0083]$); live worse on 124, better on 31 & Rule met \\
RS2 (P2) & CI of mean $(L-R_B)$ excludes 0 & $+0.0040$ $[0.0023, 0.0060]$ ($[0.0013, 0.0078]$); live worse on 115, better on 39 & Rule met \\
RS3 & Upper CI bound of $S_B-L$ $<0.02$ & $-0.0028$ $[-0.0047, -0.0012]$ ($[-0.0056, -0.0007]$); 1/159 pairs $\ge 0.02$ & Rule met \\
RS4 (P3) & Same-policy noise gain $\ge 0.02$ on $\le 5\%$ of pairs & $0/159$ (mean $0.0012$, max $0.0072$); oracle gain $G=0.0016$ & Rule met \\
BH1 (P2) & CI of mean (live $-$ replay), byte MR, excludes 0 & $+0.0049$ $[0.0033, 0.0069]$ ($[0.0024, 0.0078]$); live worse on 132, better on 9 & Rule met \\
BH2 (P6) & Upper CI bound of beam gain (byte MR) $<0.02$ & Raw beam (as registered): $0.0021$ $[0.0002, 0.0045]$ ($[0.0001, 0.0041]$); 4/159 pairs $\ge 0.02$. P6 with no-switch fallback: $0.0034$ $[0.0018, 0.0055]$ & Rule met \\
\bottomrule
\end{tabular}
\end{table*}
```

---

## Exploratory Case Study: HAP on the 88-Trace Corpus (`sec:results`)

### OLD

```latex
\section{Exploratory Case Study: HAP on the 88-Trace Corpus}
\label{sec:results}


\textbf{Pre-specified hypotheses for this case study.} Our primary hypotheses were recorded in a local git repository before analysis but were not externally registered; therefore we report them as pre-specified but unregistered. They were: \textbf{H1}, whether the independent-replay oracle clears a $0.02$ net miss-ratio gain on $\ge 2/3$ of traces in any family--capacity group (families have $\sim$3 traces, so this means at least 2 of 3 traces in a 3-trace family; the per-family count is reported in Supplement Table~\ref{S-tab:h1}); \textbf{H2}, whether any online controller beats the best static baseline; and \textbf{H3}, whether trace features predict zero-cost headroom on unseen families (its test is exploratory; see below).

\textbf{Confirmatory vs.\ exploratory analyses.} The protocol file committed locally as \code{ab5841c} (2026-11-26), before the first simulation run, fixed H1 (with $c_{\text{switch}}=C$ primary and $c_{\text{switch}}=0$ secondary), H2 for the controllers it lists, H3 with its leave-one-family-out design, the $0.02$ materiality threshold, the 21-policy pool, the three capacities, and $W=50{,}000$. We treat H1 and H2 as confirmatory. The protocol file did not fix H3's outcome definition ($g(0)\ge 0.005$), model or success criterion, so we report the H3 test as exploratory. Every analysis added later is \emph{exploratory}, with its first commit date: live state-carrying execution and Belady's MIN (2026-11-28), calibrated transition costs and idealized policy-local state (2026-12-02), the noise-floor controls (2026-12-02), the expert-weighted, bandit, and V2 controller variants (2026-12-04), the state-aware beam search (2026-12-05), the HAP packaging with the headroom decomposition, the naive-vs-HAP contrast, and the corpus-skew split (2026-12-07), and the non-superiority check (2026-12-09). The HAP protocol was therefore assembled after seeing the case-study data; Section~\ref{sec:res_planted} reports a synthetic positive control that was specified before it was run.

We validate the Headroom Audit Protocol (HAP) on the 88-trace corpus across four dimensions: (a)~null validation via noise-floor controls, (b)~contrasting naive evaluation against HAP, (c)~component ablation of P3--P5, and (d)~robustness across pools, corpus subsets, and switch-cost sweeps.

\subsection{Null Validation: Noise-Floor Controls}
\label{sec:res_null}

To verify that HAP does not report switching headroom where none exists, we evaluate P3 (stationary Zipf and shuffled controls):
\input{noise_floor_results}

\subsection{What Each Step Changes: a Step Ablation (Exploratory)}
\label{sec:res_naive}

To check that every HAP step is needed, we remove one step at a time and record the conclusion an analyst would reach on the same data without it. This is an ablation of HAP's own steps, not a reconstruction of any published evaluation. Table~\ref{tab:naive-vs-hap} gives one row per step. Removing P2 or P6 changes the sign or the size of the switching conclusion; removing P4 changes what the gain is attributed to; removing P5 changes the inferential verdict on all 17 pre-specified controllers. Removing P3 barely changes the case-study estimate ($0.0025$ to $0.0023$), but on planted negative controls at $W=5{,}000$ P1 exceeds $0.02$ on 6 of 12 traces with no phase change, and on Redis a pool that holds the same policy twice shows an apparent gain of $0.0012$ against the replay oracle's $0.0016$. A step that does little on one corpus can therefore matter on another, which is why HAP keeps all of them.

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Conclusion reached with and without each HAP step (same data; no new runs). Case study: \texttt{controller6} unless stated, $W=50{,}000$, 264 pairs; held-out: \texttt{modern6}, 159 pairs.}
\label{tab:naive-vs-hap}
\renewcommand{\arraystretch}{1.15}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.13\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.33\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}@{}}
\toprule
Step removed & Conclusion without the step & Conclusion with the step & Decision changes? \\
\midrule
P2 (live audit) & Zero-cost replay schedule reaches $0.5100$ (case study) / $0.5394$ (held-out) & Live execution gives $0.5110$ / $0.5478$, worse than the per-pair best static policy ($0.5107$ / $0.5422$); live worse on $89/264$ / $130/159$ pairs & Yes: the replay schedule loses to static \\
P6 (state-aware search) & Within-trace switching headroom $0.0008$ (Table~\ref{tab:pool-headroom-split}); held-out, 1 pair $\ge 0.02$; planted (A,B), $K\ge 3$: P1 $<0.02$ on all 18 & Achievable $0.0033$ $[0.0010, 0.0064]$; held-out, 9 pairs $\ge 0.02$; planted, $0.079$--$0.127$ & Yes: replay understates achievable gain \\
P3 (noise floor) & Case study: $0.0025$ is signal. Planted negatives at $W=5{,}000$: 6/12 show gain $>0.02$. Redis: oracle gain $0.0016$ & Corrected $0.0023$ / $0.0022$; P3 flags small windows; same-policy pool gives $0.0012$ & Case study: no. Small windows, Redis: yes \\
P4 (decomposition) & Gap over global best static, $0.0089$ (\texttt{all21}) / $0.0090$ (held-out), is all switching gain & Within-trace switching is $0.00168$ ($18.8\%$) / $0.0027$ ($30.2\%$); per-trace static choice $69.4\%$ / $57.5\%$ & Yes: attribution of the gain \\
P5 (cluster inference) & 17/17 controllers reliably worse than \texttt{S3-FIFO} (pair-level CI excludes 0); SIEVE beats ARC on byte MR (pair CI $[-0.0186, -0.0011]$) & 0/17 family-cluster CIs exclude 0; SIEVE vs.\ ARC not shown (trace-cluster CI $[-0.0238, 0.0029]$) & Yes, in both cases \\
\bottomrule
\end{tabular}
\end{table*}

\subsection{Robustness and Generality}
\label{sec:res_robustness}

We test HAP across three policy pools (\code{controller6}, \code{modern6}, \code{all21}), capacity scaling ($1\%$--$50\%$ WSS), corpus subsets ($88$ total: $28$ non-kernel and $60$ kernel traces), and the normalized switch-cost sweep ($\beta \in [0, 1]$).

\textbf{Headline cost range.} We lead with normalized switch costs $\beta \in \{0, 0.02, 0.05, 0.10, 0.25\}$; the measured empirical proxy is in Supplement Section~\ref{S-sec:supp-moved-calib}. The $\beta=0.50$ and full-refill $\beta=1$ settings are stress tests; the complete normalized-cost sensitivity appears in Supplement Table~\ref{S-tab:sweep}.
\textbf{H1: Independent-Replay Oracle Gain (model-relative reference).} Across 264 primary pairs ($1\%$--$10\%$ WSS, $W=50\text{k}$), \textbf{0 of 90} family--capacity groups clear $g(C) \ge 0.02$ on $\ge 2/3$ of traces at $c=C$ and $2/90$ clear it at $c=0$ (Supplement Table~\ref{S-tab:h1}). At the $\beta=1$ full-refill stress cost, trace-weighted mean $g(C)=0.0000$ ($0.000038$, max $0.0021$); at zero cost, $4/264$ pairs ($1.5\%$) clear $0.02$. Across the 30 independent families, family-macro mean $g(C)=0.0000$ ($g(0)=0.0025$); across 4 equal-weighted sources, $g(C)=0.0000$ ($g(0)=0.0032$). These are independent-replay DP results. Re-optimizing the switch points while carrying real cache state along each search path (Section~\ref{sec:method}) raises the \code{controller6} mean gain to $0.0033$ $[0.0010,0.0064]$ at $\beta=0$ and $0.0013$ $[0.0001,0.0032]$ at $\beta=1$; the corresponding counts are $13/264$ pairs and $4/90$ groups at $\beta=0$, and $5/264$ pairs and $1/90$ group at $\beta=1$. The \code{all21} sensitivity reports $0.0048$ $[0.0013,0.0100]$ and $0.0030$ $[0.0000,0.0081]$, but its $\beta=0$ mean is inflated by two $C=1$ \code{prog\_stringmatch} pairs; excluding the four $C=1$ pairs gives $0.0028$ $[0.0008,0.0053]$ and $12/264$ pairs. State-aware search therefore revises the independent-replay $0/90$ result at $c=C$, but material headroom remains narrow and group-concentrated rather than broadly available.

\textbf{Effect size and materiality.} The entire global-best-static-to-oracle gap is only $0.0089$ miss ratio, less than half of the $0.02$ materiality threshold used throughout this study and before any switching cost is charged. Even the zero-cost independent-replay oracle---a model-relative reference for this corpus and replay model, not a universal bound on state-carrying execution (Section~\ref{sec:model})---therefore barely moves the headline miss ratio, and the largest component ($69.4\%$) is a per-trace hindsight assignment that no evaluated online controller can make. Results should be read against this absolute scale rather than against the relative share of a small gap.





\textbf{Pool-matched headroom split ($W=50\text{k}$, $1\%$--$10\%$ WSS, $n=264$ pairs).} Table~\ref{tab:pool-headroom-split} and Supplement Table~\ref{S-tab:pool-comparison} show that the \code{all21} split pattern ($69.4\%$ per-trace static / $11.8\%$ per-pair static / $18.8\%$ within-trace switching) holds qualitatively in the validated pools, and is in fact even more skewed toward static per-trace selection: per-trace choice accounts for $76.2\%$ of the total gap in \code{controller6} and $80.4\%$ in \code{modern6}, while within-trace switching accounts for only $11.3\%$ ($0.0008$) and $8.1\%$ ($0.0005$), respectively. These are descriptive independent-replay results and are not noise-corrected. Only $1/264$ \code{controller6} pairs and $4/264$ \code{all21} pairs clear the per-pair $0.02$ gain threshold at zero cost; none do in \code{modern6}. At $\beta=0.25$, the mean switching headroom falls to $0.00018$, $0.00010$, and $0.00043$ for the three pools.

\begin{table*}[t]
\centering
\footnotesize
\caption{Headroom decomposition from global-best static to zero-cost oracle ($W=50{,}000$, $264$ pairs, $\beta=0$). Means and $95\%$ family-cluster bootstrap CIs ($3{,}000$ resamples, seed $20261201$, $n=30$ families).}
\label{tab:pool-headroom-split}
\resizebox{\textwidth}{!}{\begin{tabular}{llrrrr}
\toprule
Pool & Global Best Static & Total Gap [95\% CI] & Per-Trace Static [95\% CI] (Share) & Per-Pair Static [95\% CI] (Share) & Within-Trace Switch [95\% CI] (Share) \\
\midrule
controller6 & S3-FIFO ($0.5166$) & $0.0066$ $[0.0029, 0.0116]$ & $0.0050$ $[0.0017, 0.0093]$ ($76.2\%$) & $0.0008$ $[0.0002, 0.0017]$ ($12.5\%$) & $0.0008$ $[0.0003, 0.0014]$ ($11.3\%$) \\
modern6     & CAR ($0.5151$)     & $0.0066$ $[0.0029, 0.0124]$ & $0.0053$ $[0.0016, 0.0108]$ ($80.4\%$) & $0.0008$ $[0.0002, 0.0016]$ ($11.6\%$) & $0.0005$ $[0.0003, 0.0008]$ ($8.1\%$) \\
all21       & CAR ($0.5151$)     & $0.0089$ $[0.0046, 0.0148]$ & $0.0062$ $[0.0023, 0.0121]$ ($69.4\%$) & $0.0011$ $[0.0005, 0.0018]$ ($11.8\%$) & $0.0017$ $[0.0008, 0.0031]$ ($18.8\%$) \\
\bottomrule
\end{tabular}}
\end{table*}


\textbf{Scope of the 21-policy comparisons.} The all21 results describe the implemented candidate pool, not validated implementations of every named policy: only 7 of the 21 policies match the third-party \code{libCacheSim} implementation on all 18 cross-check configurations (and \code{S3-FIFO} on 13, for explained reasons), and four of the remaining entries are explicitly labeled ``-style'' approximations. We therefore interpret the all21 headroom estimates as implementation- and pool-conditional; they do not establish that the same ranking or gain holds for canonical implementations of all 21 algorithms.

\textbf{Live state-carrying execution.} Across the all21 zero-cost DP schedules, executing schedules in one live cache (\code{results/raw/live\_oracle.csv}) yields mean miss ratio $0.5120$ (higher than independent replay on $151/264$ pairs, tied on $104/264$, lower on $9/264$), with $+1{,}213$ extra misses per switched window; these counts use the \code{all21} pool. In the primary \code{controller6} pool the same check gives $89/264$ pairs worse, $36/264$ better, and $139/264$ tied (mean $0.5100$ replay vs.\ $0.5110$ live; \code{results/raw/state\_aware.csv}). At the full-refill cost, live and independent-replay execution agree ($0.5078$ vs.\ $0.5078$, tied on $245/264$ pairs).

\textbf{State-aware achievable scheduling.} We next ask how much independent-replay within-trace gain survives when the schedule itself is optimized for a single state-carrying cache rather than replayed independently. On the 264 primary pairs, the state-aware beam search ($B=4$, \code{controller6}) lowers the mean live miss ratio from $0.5110$ for the zero-cost independent-replay schedule to $0.5074$, a gain of $0.0033$ (95\% CI $[0.0010,0.0064]$) over the per-pair best static policy ($0.5107$). Gains are positive on $123/264$ pairs, tied on $141$, and negative on none, because the no-switch best-static schedule is retained as an ex-post fallback. At the pair level, $13/264$ pairs and $4/90$ family--capacity groups clear $0.02$; the largest pair gain is $0.1252$ on \code{fiu\_online.cs.fiu.edu} at $10\%$ WSS. The groups clearing $0.02$ at $\beta=0$ are \code{fiu\_madmax} at $5\%$ and $10\%$, \code{fiu\_webresearch} at $10\%$, and \code{matvec} at $10\%$; the \code{matvec} $10\%$ group is the only one that survives full refill. At $\beta=1$ the mean gain falls to $0.0013$ $[0.0001,0.0032]$, with $5/264$ pairs and $1/90$ groups clearing $0.02$. Beam width matters little for the mean: $B=1$ gives $0.0030$ $[0.0008,0.0060]$ at $\beta=0$ and $0.0010$ $[0.0000,0.0030]$ at $\beta=1$, and $B=4$ wins on only $24/264$ and $4/264$ pairs. All values are achievable state-carrying schedules and hence lower bounds on the gain attainable by this search, not universal bounds on switching headroom. In the \code{modern6} pool (exploratory; Table~\ref{tab:state-aware}), the same search gives $0.0031$ $[0.0011,0.0059]$ at $\beta=0$ ($12/264$ pairs and $4/90$ groups clear $0.02$) and $0.0014$ $[0.0000,0.0035]$ at $\beta=1$ ($5/264$ pairs, $1/90$ group). Live execution of the zero-cost replay schedule in \code{modern6} is worse than replay on $100/264$ pairs, better on $33$, and tied on $131$ (mean $0.5085$ replay vs.\ $0.5091$ live). Removing \code{CAR}, the one \code{modern6} policy that disagrees with \code{libCacheSim} (\code{modern5}, exploratory), gives $0.0030$ $[0.0009,0.0059]$ at $\beta=0$ ($11/264$ pairs, $3/90$ groups) and $0.0013$ $[0.0000,0.0034]$ at $\beta=1$, with live worse than replay on $83/264$ pairs (better on $38$). The three pools therefore agree: the achievable headroom does not depend on including \code{LFU-A}, \code{MRU} or \code{CAR}.

\begin{table*}[t]
\centering
\footnotesize
\caption{State-aware achievable scheduling on the 264 primary pairs ($W=50{,}000$). State-aware is the mean live miss ratio of the best state-carrying schedule found; Replay and Live are the independent-replay DP and its live execution. Gains are pair-weighted objective-ratio differences (miss ratio plus normalized switch cost), with family-cluster bootstrap 95\% CIs. $B$ is beam width and $\beta$ the normalized switch cost. Pairs/groups counts pairs and family--capacity groups with gain $\ge 0.02$. Every schedule is feasible and state-carrying, so gains are lower bounds on achievable gain. $^\dagger$\texttt{all21} includes policies without \texttt{resident()}/\texttt{load()} that cold-start on entry and is reported as a sensitivity; excluding the four $C=1$ pairs reduces its $\beta=0$ mean gain to $0.0028$.}
\label{tab:state-aware}
\resizebox{\textwidth}{!}{\input{state_aware_results}}
\end{table*}

\textbf{P7 baseline: ``select, don't switch'' (exploratory).} We evaluated a one-time static selector over the \code{modern6} pool. For each of 264 trace--capacity pairs, it selects the lowest-miss policy on the first 10\% prefix and scores that fixed choice on the remaining 90\%, with no cross-validation or mid-trace switching. The selected policy has mean miss ratio $0.5142$ on the suffix versus the suffix-scored static \code{S3-FIFO} baseline $0.5198$ (mean gain $+0.0056$, 95\% family-cluster CI $[0.0013,0.0106]$, $30/264$ pairs at least $0.02$); the suffix-scored \code{CAR} baseline is $0.5203$ (gain $+0.0061$, 95\% CI $[0.0010,0.0128]$, $13/264$ pairs at least $0.02$). These baselines differ from the $0.5166$ full-trace \code{S3-FIFO} mean used elsewhere. This is an exploratory one-time selector; the LOFO AUC/F1 results describe a separate feature-screening experiment.

\textbf{Moved to the supplement.} Calibrated transition costs, idealized policy-local state, capacity scaling to $50\%$ WSS, trace-only drift metrics, the \code{all21} state-aware details, the corpus-skew split, the step-ablation details, the post-hoc controller rows (with Table~\ref{S-tab:h2}), the window and switch-cost sweeps, and the controller failure modes are in Supplement Section~\ref{S-sec:supp-moved}; the text there is unchanged except for cross-references.

\textbf{H3 failed: trace features did not predict headroom.} H3 asked whether features computed from the reference sequence alone could tell, for a workload family not seen in training, whether a trace has zero-cost headroom ($g(0)\ge 0.005$, true for 13 of the 88 traces). Under leave-one-family-out evaluation an 11-feature logistic model ranked traces well (AUC $0.927$, PR-AUC $0.573$) but classified them poorly: at threshold $0.50$ it found 1 of the 13 positive traces ($\text{TP}=1$, $\text{FP}=2$, $\text{FN}=12$, $\text{TN}=73$; $F_1=0.125$, balanced accuracy $0.525$), and its accuracy was below the $0.852$ obtained by always predicting ``no headroom''. When the real-application family was held out (2 positive, 8 negative traces), AUC was $0.625$ and recall $0\%$. A single feature, \code{window_reuse_cv}, had a higher PR-AUC ($0.643$) than the full model. We found no way to predict switching headroom from trace features; an analyst who needs the answer has to measure it with HAP's replay, live and state-aware steps (P1, P2, P6). Details are in Supplement Section~\ref{S-sec:h3_supp}.
```

### NEW

```latex
\section{Exploratory Case Study: HAP on the 88-Trace Corpus}
\label{sec:results}


\textbf{Status of the hypotheses.} The protocol file committed locally as \code{ab5841c} (2026-11-26), before the first simulation run but not externally registered, fixed \textbf{H1} (whether the independent-replay oracle clears a $0.02$ net gain on $\ge 2/3$ of traces in any family--capacity group, with $c_{\text{switch}}=C$ primary and $c_{\text{switch}}=0$ secondary), \textbf{H2} (whether any listed controller beats the best static baseline), \textbf{H3} (whether trace features predict headroom on unseen families) with its leave-one-family-out design, the $0.02$ threshold, the 21-policy pool, the three capacities and $W=50{,}000$. We treat H1 and H2 as confirmatory. The protocol file did not fix H3's outcome definition ($g(0)\ge 0.005$), model or success criterion, so we report the H3 test as exploratory. Every later analysis is \emph{exploratory}, with its first commit date: live state-carrying execution and Belady's MIN (2026-11-28), calibrated transition costs and idealized policy-local state (2026-12-02), the noise-floor controls (2026-12-02), the expert-weighted, bandit, and V2 controller variants (2026-12-04), the state-aware beam search (2026-12-05), the HAP packaging with the headroom decomposition, the naive-vs-HAP contrast, and the corpus-skew split (2026-12-07), and the non-superiority check (2026-12-09). HAP was therefore assembled after seeing these data.

\subsection{Noise Floor (P3)}
\label{sec:res_null}
Subtracting matched stationary Zipf controls changes the real family-macro gain at $c=0$ from $0.0025$ to $0.0023$ (iid) or $0.0022$ (support-matched); including the stricter shuffle controls leaves $0.0012$/$0.0011$. The stationary Zipf controls give $0/1{,}584$ observations at or above $0.02$ at $\beta=0$, for both $W=50{,}000$ and $W=5{,}000$. The sign survives, but the magnitude depends on the null and stays below $\delta$. Per-control results are in Supplement Table~\ref{S-tab:noise-floor-controls}.

\subsection{What Each Step Changes: a Step Ablation}
\label{sec:res_naive}

To check that every HAP step is needed, we remove one step at a time and record the conclusion an analyst would reach on the same data without it. This is an ablation of HAP's own steps, not a reconstruction of any published evaluation. Table~\ref{tab:naive-vs-hap} gives one row per step. Removing P2 or P6 changes the sign or the size of the switching conclusion; removing P4 changes what the gain is attributed to; removing P5 changes the inferential verdict on all 17 pre-specified controllers. Removing P3 barely changes the case-study estimate ($0.0025$ to $0.0023$), but on planted negative controls at $W=5{,}000$ P1 exceeds $0.02$ on 6 of 12 traces with no phase change, and on Redis a pool that holds the same policy twice shows an apparent gain of $0.0012$ against the replay oracle's $0.0016$. A step that does little on one corpus can therefore matter on another, which is why HAP keeps all of them.

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Conclusion reached with and without each HAP step (same data; no new runs). Case study: \texttt{controller6} unless stated, $W=50{,}000$, 264 pairs; held-out: \texttt{modern6}, 159 pairs.}
\label{tab:naive-vs-hap}
\renewcommand{\arraystretch}{1.15}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.13\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.33\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}@{}}
\toprule
Step removed & Conclusion without the step & Conclusion with the step & Decision changes? \\
\midrule
P2 (live audit) & Zero-cost replay schedule reaches $0.5100$ (case study) / $0.5394$ (held-out) & Live execution gives $0.5110$ / $0.5478$, worse than the per-pair best static policy ($0.5107$ / $0.5422$); live worse on $89/264$ / $130/159$ pairs & Yes: the replay schedule loses to static \\
P6 (state-aware search) & Within-trace switching headroom $0.0008$ (Table~\ref{tab:pool-headroom-split}); held-out, 1 pair $\ge 0.02$; planted (A,B), $K\ge 3$: P1 $<0.02$ on all 18 & Achievable $0.0033$ $[0.0010, 0.0064]$; held-out, 9 pairs $\ge 0.02$; planted, $0.079$--$0.127$ & Yes: replay understates achievable gain \\
P3 (noise floor) & Case study: $0.0025$ is signal. Planted negatives at $W=5{,}000$: 6/12 show gain $>0.02$. Redis: oracle gain $0.0016$ & Corrected $0.0023$ / $0.0022$; P3 flags small windows; same-policy pool gives $0.0012$ & Case study: no. Small windows, Redis: yes \\
P4 (decomposition) & Gap over global best static, $0.0089$ (\texttt{all21}) / $0.0090$ (held-out), is all switching gain & Within-trace switching is $0.00168$ ($18.8\%$) / $0.0027$ ($30.2\%$); per-trace static choice $69.4\%$ / $57.5\%$ & Yes: attribution of the gain \\
P5 (cluster inference) & 17/17 controllers reliably worse than \texttt{S3-FIFO} (pair-level CI excludes 0); SIEVE beats ARC on byte MR (pair CI $[-0.0186, -0.0011]$) & 0/17 family-cluster CIs exclude 0; SIEVE vs.\ ARC not shown (trace-cluster CI $[-0.0238, 0.0029]$) & Yes, in both cases \\
\bottomrule
\end{tabular}
\end{table*}

\subsection{Headroom on the Case-Study Corpus}
\label{sec:res_robustness}

\textbf{H1 and achievable gain.} \textbf{0 of 90} family--capacity groups clear $g(C) \ge 0.02$ on $\ge 2/3$ of traces at $c=C$, and $2/90$ at $c=0$ (Supplement Table~\ref{S-tab:h1}); at zero cost $4/264$ pairs clear $0.02$, and the family-macro gain is $g(C)=0.0000$ ($g(0)=0.0025$). These are independent-replay results. Executing the zero-cost replay schedule live is worse than replay on $89/264$ \code{controller6} pairs (better on 36, tied on 139; $0.5110$ live vs.\ $0.5100$ replay) and on $151/264$ \code{all21} pairs, with $+1{,}213$ extra misses per switched window; at full refill live and replay agree. The state-aware search (\code{controller6}, $B=4$) reaches a gain of $0.0033$ $[0.0010,0.0064]$ over the per-pair best static policy at $\beta=0$ ($13/264$ pairs and $4/90$ groups clear $0.02$; largest pair gain $0.1252$, \code{fiu\_online.cs.fiu.edu} at $10\%$ WSS) and $0.0013$ $[0.0001,0.0032]$ at $\beta=1$ ($5/264$ pairs, $1/90$ group). Beam width matters little ($B=1$: $0.0030$ and $0.0010$). \code{modern6} gives $0.0031$ $[0.0011,0.0059]$ and \code{modern5} $0.0030$ $[0.0009,0.0059]$ at $\beta=0$, so the achievable headroom does not depend on including \code{LFU-A}, \code{MRU} or \code{CAR}. The \code{all21} sensitivity is inflated by two degenerate $C=1$ pairs; without the four $C=1$ pairs it gives $0.0028$ $[0.0008,0.0053]$. State-aware search therefore revises the $0/90$ replay result at $c=C$, but material headroom stays narrow and concentrated in a few groups (\code{fiu\_madmax}, \code{fiu\_webresearch}, \code{matvec}). The full table is Supplement Table~\ref{S-tab:state-aware}.

\textbf{Headroom decomposition (P4).} The whole gap from the global best static policy to the zero-cost oracle is small---$0.0089$ in \code{all21}, less than half of $\delta$ before any switching cost is charged---and most of it is per-trace static choice: $76.2\%$ in \code{controller6}, $80.4\%$ in \code{modern6} and $69.4\%$ in \code{all21}, against $11.3\%$, $8.1\%$ and $18.8\%$ for within-trace switching (Table~\ref{tab:pool-headroom-split}; descriptive and not noise-corrected). The \code{all21} rows describe our implementations, not canonical versions of all 21 policies (Section~\ref{sec:validation}).

\begin{table*}[t]
\centering
\footnotesize
\caption{Headroom decomposition from global-best static to zero-cost oracle ($W=50{,}000$, $264$ pairs, $\beta=0$). Means and $95\%$ family-cluster bootstrap CIs ($3{,}000$ resamples, seed $20261201$, $n=30$ families).}
\label{tab:pool-headroom-split}
\resizebox{\textwidth}{!}{\begin{tabular}{llrrrr}
\toprule
Pool & Global Best Static & Total Gap [95\% CI] & Per-Trace Static [95\% CI] (Share) & Per-Pair Static [95\% CI] (Share) & Within-Trace Switch [95\% CI] (Share) \\
\midrule
controller6 & S3-FIFO ($0.5166$) & $0.0066$ $[0.0029, 0.0116]$ & $0.0050$ $[0.0017, 0.0093]$ ($76.2\%$) & $0.0008$ $[0.0002, 0.0017]$ ($12.5\%$) & $0.0008$ $[0.0003, 0.0014]$ ($11.3\%$) \\
modern6     & CAR ($0.5151$)     & $0.0066$ $[0.0029, 0.0124]$ & $0.0053$ $[0.0016, 0.0108]$ ($80.4\%$) & $0.0008$ $[0.0002, 0.0016]$ ($11.6\%$) & $0.0005$ $[0.0003, 0.0008]$ ($8.1\%$) \\
all21       & CAR ($0.5151$)     & $0.0089$ $[0.0046, 0.0148]$ & $0.0062$ $[0.0023, 0.0121]$ ($69.4\%$) & $0.0011$ $[0.0005, 0.0018]$ ($11.8\%$) & $0.0017$ $[0.0008, 0.0031]$ ($18.8\%$) \\
\bottomrule
\end{tabular}}
\end{table*}

\textbf{P7 and H3.} A one-time selector that picks the lowest-miss \code{modern6} policy on the first 10\% of each trace beats suffix-scored static \code{S3-FIFO} by $+0.0056$ $[0.0013,0.0106]$ (exploratory, no cross-validation). \textbf{H3 failed: trace features did not predict headroom.} For zero-cost headroom ($g(0)\ge 0.005$, true for 13 of the 88 traces), a leave-one-family-out 11-feature logistic model ranked traces well (AUC $0.927$, PR-AUC $0.573$) but classified them poorly: at threshold $0.50$ it found 1 of the 13 positive traces ($F_1=0.125$, balanced accuracy $0.525$), below the $0.852$ accuracy of always predicting ``no headroom''; with the real-application family held out, recall was $0\%$, and a single feature (\code{window_reuse_cv}, PR-AUC $0.643$) beat the full model. An analyst who needs to know whether a trace has switching headroom has to measure it (P1, P2, P6). Details: Supplement Section~\ref{S-sec:h3_supp}.

\textbf{Moved to the supplement.} Calibrated transition costs, idealized policy-local state, capacity scaling to $50\%$ WSS, trace-only drift metrics, the \code{all21} state-aware details, the corpus-skew split, the step-ablation details, the post-hoc controller rows (with Table~\ref{S-tab:h2}), the window and switch-cost sweeps, and the controller failure modes are in Supplement Section~\ref{S-sec:supp-moved}; the full text of the condensed paragraphs of this version is in Supplement Section~\ref{S-sec:supp-moved-full}.
```

---

## Statistical Analysis of the Controllers (`sec:stats`)

### OLD

```latex
\section{Statistical Analysis}
\label{sec:stats}


\textbf{Cluster-Valid Inference.} Because the 264 \code{(trace, capacity)} pairs come from only \textbf{30 independent workload families}, treating $n=264$ as i.i.d.\ inflates test power. Supplement Table~\ref{S-tab:h2} reports family-level means ($n=30$ per controller), two-sided Wilcoxon signed-rank tests~\cite{wilcoxon} with Holm correction~\cite{holm}, matched-pair rank-biserial correlation $r_b$, and 3{,}000-resample family-cluster bootstrap 95\% CIs (seed $20261201$). The primary multiplicity family is the 17 controllers of the protocol file ($m=17$); the four post-hoc controllers (two bandit, two expert-weighted) are reported in a separate block with a sensitivity correction over all $m=21$. Against the fixed-capacity \code{S3-FIFO} baseline ($0.5166$), all 17 pre-specified controllers have higher mean miss ratios ($+0.0109$ to $+0.0166$ pair mean $\Delta$MR; family-macro $+0.0090$ to $+0.0162$), with no statistically significant difference after family-level Holm correction ($p_{\text{fam,Holm}}=1.000$ for $m=17$ and $m=21$; $r_b \in [+0.10,+0.39]$); all 17 pair-weighted CIs in Supplement Table~\ref{S-tab:h2} include zero, including PH-high (a worse point estimate, but not a statistically reliable difference). Failure to reject the null does not establish equivalence; rather, no evaluated online controller demonstrates a statistically reliable improvement over static \code{S3-FIFO} ($0.5166$) or \code{CAR} ($0.5151$). For the independent-replay oracle gain itself (family-cluster bootstrap, $3{,}000$ resamples, seed $20261201$, 30 families, $W{=}50$k, 1--10\% WSS), the 95\% CI is $[0.00074, 0.00317]$ at $c{=}0$, $[0.00038, 0.00172]$ at $0.10C$, $[0.00006, 0.00029]$ at $0.50C$, and $[0.00000, 0.00009]$ at $C$; these are descriptive independent-replay intervals, not equivalence bounds for tail pairs. Several budget variants behave almost identically, so the 17 configurations amount to 7 effective comparison units; the four post-hoc controllers are also non-significant (Supplement Section~\ref{S-sec:supp-moved-stats}).

\textbf{Power, non-superiority, and equivalence (exploratory check; rule stated before computing).} The negative controller result is an absence of evidence for a gain, not evidence of equivalence. With $n=30$ families and observed family-level dispersion (SD $\approx 0.045$), an 80\%-power two-sided Wilcoxon signed-rank test at $\alpha=0.05$ detects a family-macro miss-ratio shift of about $0.023$, slightly above the $0.02$ materiality margin. We therefore pre-stated a CI-based check against the same margin. Let $\Delta = \text{MR}_{\text{controller}} - \text{MR}_{\text{S3-FIFO}}$, so a negative $\Delta$ means the controller is better. For each controller we compute a 95\% family-cluster percentile-bootstrap CI ($B=10{,}000$; seed $[20261201,k]$ for controller $k$) for two labelled estimands: the \emph{family-macro} mean (each of the 30 families weighted equally) and the \emph{pair-weighted} mean over the 264 pairs (the Supplement Table~\ref{S-tab:h2} estimand). \emph{Non-superiority} holds if the lower bound exceeds $-0.02$. All 17 pre-specified controllers pass on both estimands. With 95\% family-cluster confidence, no pre-specified controller improves on \code{S3-FIFO} by $0.02$ or more; the largest improvement compatible with the data is $0.0027$ (family-macro) or $0.0038$ (pair-weighted), both for \code{CUSUM-high}. The seven post-hoc rows (two bandit, two expert-weighted, three V2 variants) also pass; the largest compatible improvement among them is $0.0068$ (family-macro, \code{LeCaR-EW}). \emph{Equivalence is not shown}: every pre-specified upper bound exceeds $+0.02$ (smallest $0.0269$ family-macro, $0.0347$ pair-weighted), so we cannot exclude controllers being worse than \code{S3-FIFO} by $0.02$ or more. Each one-sided bound is tested at $\alpha=0.025$, which is stricter than a 90\%-CI TOST. On the family-macro estimand, 6 of the 17 pre-specified CIs lie entirely above zero (ADWIN-high/low/med, PH-high/low, Random-high), i.e.\ these controllers are worse than \code{S3-FIFO}; on the pair-weighted estimand none do. This does not contradict the Holm-adjusted $p=1.000$: the Wilcoxon test asks whether family differences are consistently signed and pays a multiplicity penalty over 17 controllers, whereas each bootstrap interval estimates one mean without that penalty, so a small but consistent shift in the family mean can exclude zero while the corrected rank test does not reject. Script: \code{reproduction/pathA_study/tost_controllers.py}.

\textbf{Dependence on the candidate pool.} The sign of the small controller differences depends on the pool (Table~\ref{tab:pools}). In \code{controller6}, which contains \code{MRU} and \code{LFU-A}, every pre-specified controller has a worse point estimate than static \code{S3-FIFO}. In \code{modern6}, whose policies are all cross-checked except \code{CAR}, every point estimate is slightly better (family-macro $\Delta$ from $-0.0042$ to $-0.0011$) and all 17 are equivalent to \code{S3-FIFO} within $\pm0.02$. On the held-out corpus, again with \code{modern6}, the estimates are slightly worse ($+0.0019$ to $+0.0048$). The conclusion that is stable across pools and corpora is the HAP one: no controller improves on static \code{S3-FIFO} by the $0.02$ margin; whether it is slightly better or slightly worse is not.

\begin{table}[t]
\centering
\scriptsize
\setlength{\tabcolsep}{3pt}
\caption{The 17 pre-specified controllers minus static \texttt{S3-FIFO} (miss ratio; negative favours the controller) in both pools: case study family-macro means with 95\% family-cluster CIs ($B=10{,}000$), and the held-out \texttt{modern6} study with trace-cluster CIs. Sources: \texttt{results/reproduced\_statistics/tost\_controllers\_vs\_s3fifo\{,\_modern6\}.csv}, \texttt{results/holdout/hc3\_controllers.csv}.}
\label{tab:pools}
\resizebox{\linewidth}{!}{\input{table_controllers_pools}}
\end{table}
```

### NEW

```latex
\section{Statistical Analysis of the Controllers}
\label{sec:stats}


\textbf{Cluster-valid inference.} The 264 case-study pairs come from only 30 independent workload families, so treating them as i.i.d.\ inflates power. Against static \code{S3-FIFO} ($0.5166$), all 17 pre-specified controllers have higher mean miss ratios ($+0.0109$ to $+0.0166$ pair-weighted; family-macro $+0.0090$ to $+0.0162$), but none differs significantly after family-level Wilcoxon tests~\cite{wilcoxon} with Holm correction~\cite{holm} ($p_{\text{fam,Holm}}=1.000$ for $m=17$ and $m=21$), and all 17 pair-weighted family-cluster CIs include zero. Several budget variants behave almost identically, so the 17 configurations amount to 7 effective comparison units; the four post-hoc controllers are also non-significant (Supplement Section~\ref{S-sec:supp-moved-stats}).

\textbf{Power, non-superiority and equivalence (exploratory; rule stated before computing).} Non-rejection is not equivalence. With $n=30$ families (family-level SD $\approx 0.045$), an 80\%-power Wilcoxon test at $\alpha=0.05$ detects a shift of about $0.023$, slightly above $\delta$. We therefore computed 95\% family-cluster CIs ($B=10{,}000$) of $\Delta = \text{MR}_{\text{controller}} - \text{MR}_{\text{S3-FIFO}}$ for the family-macro and pair-weighted means. All 17 pre-specified controllers are non-superior on both: the largest improvement compatible with the data is $0.0027$ (family-macro) or $0.0038$ (pair-weighted), both for \code{CUSUM-high}. \emph{Equivalence is not shown} in \code{controller6}: every upper bound exceeds $+0.02$ (smallest $0.0269$ family-macro, $0.0347$ pair-weighted). On the family-macro estimand 6 of the 17 CIs lie entirely above zero, i.e.\ those controllers are worse than \code{S3-FIFO}; this is consistent with the Holm-adjusted rank test, which asks a different question and pays a multiplicity penalty. Script: \code{reproduction/pathA_study/tost_controllers.py}.

\textbf{Dependence on the pool.} The sign of the small controller differences depends on the pool (Table~\ref{tab:pools}). In \code{controller6}, which contains \code{MRU} and \code{LFU-A}, every point estimate is worse than \code{S3-FIFO}; in \code{modern6} every point estimate is slightly better (family-macro $\Delta$ from $-0.0042$ to $-0.0011$) and all 17 are equivalent within $\pm0.02$; on the held-out corpus, again with \code{modern6}, they are slightly worse ($+0.0019$ to $+0.0048$). What is stable across pools and corpora is that no controller improves on static \code{S3-FIFO} by $\delta=0.02$; whether it is slightly better or slightly worse is not.

\begin{table}[t]
\centering
\scriptsize
\setlength{\tabcolsep}{3pt}
\caption{The 17 pre-specified controllers minus static \texttt{S3-FIFO} (miss ratio; negative favours the controller) in both pools: case study family-macro means with 95\% family-cluster CIs ($B=10{,}000$), and the held-out \texttt{modern6} study with trace-cluster CIs. Sources: \texttt{results/reproduced\_statistics/tost\_controllers\_vs\_s3fifo\{,\_modern6\}.csv}, \texttt{results/holdout/hc3\_controllers.csv}.}
\label{tab:pools}
\resizebox{\linewidth}{!}{\input{table_controllers_pools}}
\end{table}
```

---

## Applying HAP to Published Policy Claims (`sec:published`)

### OLD

```latex
\section{Applying HAP to Published Adaptive-Policy Claims}
\label{sec:published}


HAP's inference step (P5) is not specific to switching controllers. As a pre-specified secondary analysis (S3 in \code{PREREGISTRATION_HOLDOUT.md}) we applied it to two published adaptive policies on the held-out corpus: LeCaR~\cite{lecar} and CACHEUS~\cite{cacheus}, each compared with ARC and LRU, the baselines those papers report against. To keep implementation choices out of the comparison, every policy here is \code{libCacheSim}'s own implementation~\cite{libcachesim} (commit \code{9fb64ef}), with the matched evaluation span of Section~\ref{sec:validation}. We test only the direction of each published claim (the adaptive policy has a lower miss ratio than the baseline), not its magnitude, and we report a naive pair-level i.i.d.\ interval next to the trace-cluster interval.

All 636 configurations (53 traces $\times$ 3 capacities $\times$ 4 policies, two prefix runs each) completed. Table~\ref{tab:published} gives the differences in miss ratio (adaptive policy minus baseline; negative means the adaptive policy is better).

\begin{table}[t]
\centering
\footnotesize
\caption{HAP P5 applied to published adaptive policies on the held-out corpus (159 pairs, 53 traces; \texttt{libCacheSim} implementations). Means with 95\% naive pair-level and trace-cluster CIs. Source: \texttt{results/holdout/published\_claims.json}.}
\label{tab:published}
\begin{tabular}{@{}lrrrr@{}}
\toprule
Comparison & Mean & Pair CI & Cluster CI & Better/worse \\
\midrule
LeCaR $-$ LRU & $-0.0044$ & $[-0.0071, -0.0023]$ & $[-0.0083, -0.0020]$ & 119/10 \\
CACHEUS $-$ LRU & $-0.0113$ & $[-0.0177, -0.0061]$ & $[-0.0185, -0.0052]$ & 84/68 \\
LeCaR $-$ ARC & $+0.0149$ & $[+0.0113, +0.0187]$ & $[+0.0095, +0.0206]$ & 32/121 \\
CACHEUS $-$ ARC & $+0.0079$ & $[+0.0026, +0.0120]$ & $[+0.0022, +0.0126]$ & 27/122 \\
\bottomrule
\end{tabular}
\end{table}

Both adaptive policies are reliably better than LRU, so that direction holds on this corpus. Against ARC the direction reverses: LeCaR and CACHEUS are reliably worse, on most pairs. For CACHEUS versus LRU the median pair difference is about $0$ ($-0.0001$) and the mean gain comes from a minority of pairs, which is the situation where a pair-level summary is most easily over-read. Here the naive and cluster intervals agree in sign, so P5 changes the width of the intervals but not the conclusions; the largest widening is for LeCaR versus ARC (interval width $0.0074$ to $0.0111$). These results do not refute the original papers, which used their own workloads, cache sizes and implementations; they show that the claims vs.\ ARC do not transfer to this corpus at $1$--$10\%$ WSS with unit-size objects.

\textbf{Modern static-policy claims, with and without object sizes.} In the addendum of Section~\ref{sec:realsystem} we pre-specified the same audit for the headline comparisons of S3-FIFO~\cite{s3fifo} and SIEVE~\cite{sieve}, adding \code{libCacheSim}'s \code{s3fifo}, \code{sieve} and \code{wtinyLFU}~\cite{wtinylfu} on all 159 pairs. We ran it twice: with unit-size objects, as above, and with the object sizes and byte capacities of Section~\ref{sec:bytes}, scoring object and byte miss ratio. A claim counts as supported when the trace-cluster upper bound is below 0 (Table~\ref{tab:published2}). S3-FIFO's advantage over LRU and over W-TinyLFU holds in all three settings. Its advantage over ARC is not shown with unit-size objects but holds with sizes. SIEVE is reliably worse than ARC with unit-size objects ($+0.0145$) and reliably better on object miss ratio with sizes. The verdict on a claim therefore depends on the object-size model as well as on the corpus. SIEVE versus ARC is the one comparison in either audit where the resampling unit decides the verdict. On byte miss ratio the naive pair-level interval $[-0.0186, -0.0011]$ excludes 0, but the trace-cluster interval $[-0.0238, 0.0029]$ does not (stratum clusters: $[-0.0440, 0.0095]$). On object miss ratio the trace-cluster interval excludes 0 but the stratum-cluster interval $[-0.0379, +0.0047]$ does not. This is a borderline claim, and P5's lesson here is modest: state the resampling unit, because for small effects it, and not only the point estimate, determines the conclusion.

\begin{table}[t]
\centering
\scriptsize
\caption{HAP P5 applied to S3-FIFO and SIEVE claims on the held-out corpus (159 pairs, 53 traces; \texttt{libCacheSim}). Mean difference in miss ratio (first policy minus second; negative favours the first) with 95\% trace-cluster CI; $^{\ast}$ marks a supported claim (upper bound $<0$). Sources: \texttt{results/holdout/published\_claims2.json}, \texttt{published\_claims2\_sized.json}.}
\label{tab:published2}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}lccc@{}}
\toprule
Comparison & Unit size & Sized, object MR & Sized, byte MR \\
\midrule
S3-FIFO $-$ LRU & $-0.0219$$^{\ast}$ $[-0.0310, -0.0131]$ & $-0.0226$$^{\ast}$ $[-0.0315, -0.0137]$ & $-0.0199$$^{\ast}$ $[-0.0287, -0.0111]$ \\
S3-FIFO $-$ W-TinyLFU & $-0.0273$$^{\ast}$ $[-0.0408, -0.0154]$ & $-0.0332$$^{\ast}$ $[-0.0439, -0.0233]$ & $-0.0402$$^{\ast}$ $[-0.0563, -0.0259]$ \\
S3-FIFO $-$ ARC & $-0.0027$ $[-0.0069, +0.0014]$ & $-0.0202$$^{\ast}$ $[-0.0288, -0.0127]$ & $-0.0230$$^{\ast}$ $[-0.0332, -0.0137]$ \\
SIEVE $-$ LRU & $-0.0048$ $[-0.0154, +0.0084]$ & $-0.0135$$^{\ast}$ $[-0.0222, -0.0045]$ & $-0.0066$ $[-0.0149, +0.0019]$ \\
SIEVE $-$ ARC & $+0.0145$ $[+0.0066, +0.0266]$ & $-0.0111$$^{\ast}$ $[-0.0222, -0.0010]$ & $-0.0097$ $[-0.0238, +0.0029]$ \\
\bottomrule
\end{tabular}
\end{table}
```

### NEW

```latex
\section{Applying HAP to Published Policy Claims}
\label{sec:published}


HAP's inference step (P5) also applies to static-policy comparisons. As pre-specified secondary analyses we tested the direction (not the magnitude) of published claims on the held-out corpus, using \code{libCacheSim}'s own implementations~\cite{libcachesim} (commit \code{9fb64ef}) with the matched evaluation span, and reporting a naive pair-level interval next to the trace-cluster interval. LeCaR~\cite{lecar} and CACHEUS~\cite{cacheus} are reliably better than LRU but reliably worse than ARC (Supplement Table~\ref{S-tab:published}); here P5 widens the intervals without changing any conclusion. These results do not refute the original papers, which used their own workloads, cache sizes and implementations.

For S3-FIFO~\cite{s3fifo} and SIEVE~\cite{sieve} (with \code{libCacheSim}'s \code{wtinyLFU}~\cite{wtinylfu}) we ran the audit with unit-size objects and with the object sizes of Section~\ref{sec:bytes} (Table~\ref{tab:published2}). S3-FIFO's advantage over LRU and W-TinyLFU holds in all three settings; its advantage over ARC holds only with sizes. SIEVE is reliably worse than ARC with unit sizes ($+0.0145$) and reliably better on object miss ratio with sizes, so the verdict depends on the object-size model as well as on the corpus. SIEVE versus ARC is also the one comparison where the resampling unit decides the verdict: on byte miss ratio the naive pair-level interval $[-0.0186, -0.0011]$ excludes 0 but the trace-cluster interval $[-0.0238, 0.0029]$ does not (stratum clusters: $[-0.0440, 0.0095]$), and on object miss ratio the trace-cluster interval excludes 0 but the stratum-cluster interval $[-0.0379, +0.0047]$ does not. The lesson is modest: state the resampling unit, because for small effects it can determine the conclusion.

\begin{table}[t]
\centering
\scriptsize
\caption{HAP P5 applied to S3-FIFO and SIEVE claims on the held-out corpus (159 pairs, 53 traces; \texttt{libCacheSim}). Mean difference in miss ratio (first policy minus second; negative favours the first) with 95\% trace-cluster CI; $^{\ast}$ marks a supported claim (upper bound $<0$). Sources: \texttt{results/holdout/published\_claims2.json}, \texttt{published\_claims2\_sized.json}.}
\label{tab:published2}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}lccc@{}}
\toprule
Comparison & Unit size & Sized, object MR & Sized, byte MR \\
\midrule
S3-FIFO $-$ LRU & $-0.0219$$^{\ast}$ $[-0.0310, -0.0131]$ & $-0.0226$$^{\ast}$ $[-0.0315, -0.0137]$ & $-0.0199$$^{\ast}$ $[-0.0287, -0.0111]$ \\
S3-FIFO $-$ W-TinyLFU & $-0.0273$$^{\ast}$ $[-0.0408, -0.0154]$ & $-0.0332$$^{\ast}$ $[-0.0439, -0.0233]$ & $-0.0402$$^{\ast}$ $[-0.0563, -0.0259]$ \\
S3-FIFO $-$ ARC & $-0.0027$ $[-0.0069, +0.0014]$ & $-0.0202$$^{\ast}$ $[-0.0288, -0.0127]$ & $-0.0230$$^{\ast}$ $[-0.0332, -0.0137]$ \\
SIEVE $-$ LRU & $-0.0048$ $[-0.0154, +0.0084]$ & $-0.0135$$^{\ast}$ $[-0.0222, -0.0045]$ & $-0.0066$ $[-0.0149, +0.0019]$ \\
SIEVE $-$ ARC & $+0.0145$ $[+0.0066, +0.0266]$ & $-0.0111$$^{\ast}$ $[-0.0222, -0.0010]$ & $-0.0097$ $[-0.0238, +0.0029]$ \\
\bottomrule
\end{tabular}
\end{table}
```

---

## Discussion, Threats to Validity, and Limitations (`sec:discussion`)

### OLD

```latex
\section{Discussion, Threats to Validity, and Limitations}
\label{sec:discussion}


\textbf{What the three validations say together.} The exploratory case study, the planted controls and the held-out confirmation agree on three points. (i)~Independent replay is unreliable in both directions: its schedules lose gain when executed live (live worse than replay on $151/264$, $89/264$ and $100/264$ case-study pairs in \code{all21}, \code{controller6} and \code{modern6}; on $130/159$ held-out pairs; on $124/159$ pairs on Redis and $132/159$ with byte capacities), and it can miss achievable gain entirely (planted v2; the held-out beam beats the replay value). (ii)~Achievable switching gain over the best static policy is small on average ($0.0030$--$0.0033$ across three pools in the case study, $0.0039$ held out, $0.0034$ by byte miss ratio, and negative for live switching on Redis) and concentrated in a few workloads (FIU and \code{matvec} groups in the case study; MSR and Alibaba held out). (iii)~Most of the gap between a single global policy and the replay oracle is per-trace static choice ($69$--$80\%$ in the case study, $57.5\%$ held out; in the held-out \code{controller6} secondary pool the share is $56\%$ but its margin over within-trace switching is not significant), which a per-workload static selector can capture without switching. Sampled shadow ranking misidentifies the best policy in most windows: sampled \code{ContShadow-0.2C} shadow caches pick the true window winner in only $45.1\%$ of $4{,}770$ evaluation windows, and noise-free full-capacity cold shadows in only $52.8\%$ of $4{,}794$ (Supplement Section~\ref{S-sec:failure}), which is why online controllers do not reach even the small achievable gain. The design implication is to spend effort on per-workload static selection and to treat switching as worthwhile only where P6 returns an achievable schedule above the materiality margin.

\textbf{Margin sensitivity.} The margin $\delta=0.02$ was fixed before any held-out, Redis or object-size data were seen, but it is lenient: in the case study it exceeds the gap between the best and second-best static policy on $98.9\%$ of pairs (Supplement Section~\ref{S-sec:supp-drift}), and every average achievable gain we report lies far below it. A decision that passes at $\delta=0.02$ therefore says little by itself, and the upper confidence bounds are the more informative numbers: the held-out achievable gain is at most $0.0074$, live switching on Redis at most $-0.0012$, the P6 byte gain at most $0.0055$, and no held-out controller improves on \code{S3-FIFO} by more than $0.0018$. Table~\ref{tab:margins} repeats every margin-based decision at $\delta=0.01$ and $\delta=0.005$, using confidence bounds already reported (exploratory; \code{results/exploratory_margin_sensitivity.json}). At $\delta=0.01$ every held-out, Redis and byte-capacity decision is unchanged, and all 17 held-out controllers remain equivalent to static \code{S3-FIFO} (largest upper bound $0.0093$). At $\delta=0.005$ three decisions fail: HC2 (upper bound $0.0074$), the P6 byte gain ($0.0055$), and RS4 (same-policy noise reaches the margin on $5.7\%$ of pairs, above the $5\%$ allowance); no held-out controller is then equivalent to \code{S3-FIFO}. In the case-study \code{modern6} pool no controller is non-superior at $\delta=0.005$ (lower bounds $-0.0067$ to $-0.0100$), so controller improvements of that size cannot be excluded there. The held-out non-superiority decisions (smallest lower bound $-0.0018$) hold at all three margins. Readers who regard a $0.005$ miss-ratio change as material should read our ``no material headroom'' conclusions as not established at that margin.

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Margin-based decisions at $\delta=0.02$ (pre-specified), $0.01$ and $0.005$ (exploratory). R: reported in this paper; D: derived by comparing a reported confidence bound with $\delta$ (no new runs). Equivalence requires both bounds within $\pm\delta$. ``At boundary'': the bound equals $-\delta$ at the reported four decimals.}
\label{tab:margins}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.29\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}>{\raggedright\arraybackslash}p{0.08\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.12\textwidth}@{}}
\toprule
Decision & Bound used & $\delta=0.02$ & $\delta=0.01$ & $\delta=0.005$ & Source \\
\midrule
HC2: held-out beam gain, upper CI $<\delta$ & $0.0074$ & met & met & not met & R \\
HC3: held-out non-superiority, 17 controllers & lower $\ge -0.0018$ & 17/17 & 17/17 & 17/17 & D (Table~\ref{tab:pools}) \\
HC3 secondary: held-out equivalence & upper $\le 0.0093$ & 17/17 & 17/17 & 0/17 & D (Table~\ref{tab:pools}) \\
HC5: control pairs reaching $\delta$ & max $0.0008$ & 0/159 & 0/159 & 0/159 & D \\
RS3: Redis live-switch gain, upper CI $<\delta$ & $-0.0012$ & met & met & met & D \\
RS4: same-policy noise $\ge\delta$ on $\le 5\%$ of pairs & max $0.0072$ & 0/159 & 0/159 & $5.7\%$, not met & R ($0.005$), D ($0.01$) \\
BH2 (P6 with fallback): byte gain, upper CI $<\delta$ & $0.0055$ & met & met & not met & R \\
BH2 (raw beam, as registered) & $0.0045$ & met & met & met & D \\
Case study \texttt{controller6}: non-superiority (family-macro) & improvement $\le 0.0027$ & 17/17 & 17/17 & 17/17 & D \\
Case study \texttt{modern6}: non-superiority (family-macro) & lower $-0.0067$ to $-0.0100$ & 17/17 & 16/17, 1 at boundary & 0/17 & D (Table~\ref{tab:pools}) \\
Case study \texttt{modern6}: equivalence (family-macro) & upper $\le 0.0054$ & 17/17 & 16/17, 1 at boundary & 0/17 & D (Table~\ref{tab:pools}) \\
Held-out non-superiority vs.\ \texttt{libCacheSim} \texttt{S3-FIFO} & --- & 17/17 & 17/17 & 17/17 & R (exploratory) \\
Held-out pairs with achievable gain $\ge\delta$ & --- & 9/159 & not computed & not computed & R \\
Case-study H1 groups clearing $\delta$ ($c=C$) & --- & 0/90 & not computed & not computed & R \\
\bottomrule
\end{tabular}
\end{table*}

\textbf{Threats to validity.} Table~\ref{tab:threats} lists each threat, the evidence in this paper that addresses it, and what remains. Further details: the held-out pre-specification commits are archived in Software Heritage as \code{swh:1:rev:625925b358897923402aa4972df08a84fb6fb6d2} (held-out study) and \code{swh:1:rev:d541f672319dd9e733c6a895126f0b8bad24f400} (Redis, object-size and second-claims addendum), and one infrastructure incident (a full temporary partition) and all implementation corrections are logged in \code{results/holdout/DEVIATIONS.md}. In the case study, FIU/PDL traces treat each object as unit-size, \code{LD_PRELOAD} capture omits post-map page faults, and FIU traces have $\ge 31\%$ compulsory first-touch misses. The two bandit and two expert-weighted controllers were added after the first results and are post hoc throughout. The sign of the small controller differences depends on the pool and the corpus (Table~\ref{tab:pools}); only the non-superiority conclusion is stable. The planted controls' \code{all21} rows and v1's best static policies (\code{DIP-set-duel}, \code{LIRS}) are among the policies that fail or lack the third-party check. All HAP components beyond H1--H3 are exploratory (Section~\ref{sec:results}).

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Threats to validity: evidence in this paper and residual risk.}
\label{tab:threats}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.24\textwidth}>{\raggedright\arraybackslash}p{0.38\textwidth}>{\raggedright\arraybackslash}p{0.32\textwidth}@{}}
\toprule
Threat & Evidence in the paper & Residual risk \\
\midrule
Case-study corpus dominated by self-generated kernels (60/88; 2--5 windows each) & Held-out corpus has no kernels; corpus-skew split (kernels attenuate: oracle $0.0002$ vs.\ $0.0020$, beam $0.0015$ vs.\ $0.0072$; Supplement Table~\ref{S-tab:corpus-skew}) & Case-study magnitudes are not representative and support only exploratory claims \\
Held-out corpus not independent of the case study & File-level exclusion; seeded draw from a snapshot listing & Same collection, and partly the same sources, as 18 case-study traces; tests replication within one collection \\
Effect directions known before confirmation & Hypotheses and decision rules pushed publicly before download (Software Heritage) & Replication of observed effects, not new predictions \\
Pre-specification, not pre-registration & Public pushes archived; deviations logged & Git history can be rewritten; addendum analyses not blind to the corpus; case-study hypotheses recorded only locally \\
Protocol assembled after seeing case-study data & Commit dates of every exploratory analysis (Section~\ref{sec:results}); held-out test of the fixed protocol & Thresholds ($\delta$, the $5\%$ noise allowance) were chosen with knowledge of case-study outcomes \\
Lenient margin $\delta=0.02$ & Upper CI bounds reported; Table~\ref{tab:margins} at $0.01$ and $0.005$ & At $\delta=0.005$, HC2, the P6 byte gain and RS4 fail, and case-study \texttt{modern6} non-superiority fails \\
Policy implementation fidelity & \texttt{libCacheSim} matched-span check: 7 policies 18/18, \texttt{S3-FIFO} 13/18 (diagnosed); \texttt{modern5} rerun without \texttt{CAR} & \texttt{CAR} (2/18, \texttt{modern6}) and \texttt{LFU-A} (\texttt{controller6}) disagree, by up to $0.052$ and $0.084$; \texttt{CACHEUS} reproduces \texttt{LRU}; \texttt{all21} has 7 failing and 5 uncheckable policies and stays a sensitivity \\
Lower bound only; one lossy migration & Proposition~\ref{prop:beam}; beam widths 1 and 4 barely differ ($0.0030$ vs.\ $0.0033$) & Ghost-list-preserving migration, wider search or finer switch points may find more; no upper bound is given \\
Controller class & 17 pre-specified and 4 post-hoc epoch-based controllers; shadow ranking picks the window winner in $45.1\%$ / $52.8\%$ of windows & Tuned or continuously adapting controllers not tested; budgets fixed in advance, no train/test tuning \\
Unit-size simulation & Redis~8 (P1--P3); size-aware simulator with 5 policies (P1, P2, P6) & Redis policies are sampled approximations; one laptop-class machine; no end-to-end latency; size fixed at first appearance \\
Statistical dependence and power & Family/trace-cluster bootstrap; Holm; case-study MDE $\approx 0.023$; 53 held-out clusters & Within-source dependence remains; the 9-stratum sensitivity is below P5's 20--30 clusters; P4 components not noise-corrected \\
Planted controls are our own designs & v1 failure reported; v2 PV1 and PV3 met & PV2 not evaluable; detection rests on 18 (A,D) traces; ground truth weaker than the achievable optimum \\
Offline reference & Belady MIN: mean $0.4211$, gap $0.0868$ below the per-pair best static policy ($0.5078$); fewer misses on 235 and ties on 29 of 264 pairs & MIN is not a switching bound; reported as a reference only \\
\bottomrule
\end{tabular}
\end{table*}
```

### NEW

```latex
\section{Discussion, Threats to Validity, and Limitations}
\label{sec:discussion}


\textbf{What the validations say together.} (i)~Independent replay is unreliable in both directions: its schedules lose gain when executed live (live worse than replay on $151/264$, $89/264$ and $100/264$ case-study pairs in \code{all21}, \code{controller6} and \code{modern6}; on $130/159$ held-out pairs; on $124/159$ pairs on Redis and $132/159$ with byte capacities), and it can miss achievable gain entirely (planted v2; the held-out beam beats the replay value). The understatement direction is shown only in simulation. (ii)~Achievable switching gain over the best static policy is small on average ($0.0030$--$0.0033$ across three pools in the case study, $0.0039$ held out, $0.0034$ by byte miss ratio, and negative for live switching on Redis) and concentrated in a few workloads (FIU and \code{matvec} in the case study; MSR and Alibaba held out). (iii)~Most of the gap between a single global policy and the replay oracle is per-trace static choice ($69$--$80\%$ in the case study, $57.5\%$ held out; in the held-out \code{controller6} pool the share is $56\%$ but its margin over within-trace switching is not significant). Sampled shadow ranking misidentifies the best policy in most windows: sampled \code{ContShadow-0.2C} shadow caches pick the true window winner in only $45.1\%$ of $4{,}770$ evaluation windows, and noise-free full-capacity cold shadows in only $52.8\%$ of $4{,}794$ (Supplement Section~\ref{S-sec:failure}), which is why online controllers do not reach even the small achievable gain. The design implication is to spend effort on per-workload static selection and to treat switching as worthwhile only where P6 returns an achievable schedule above the margin.

\textbf{Margin sensitivity.} The margin $\delta=0.02$ was fixed before any held-out, Redis or object-size data were seen, but it is lenient: in the case study it exceeds the gap between the best and second-best static policy on $98.9\%$ of pairs (Supplement Section~\ref{S-sec:supp-drift}), and every average achievable gain we report lies far below it. A decision that passes at $\delta=0.02$ therefore says little by itself, and the upper confidence bounds are the more informative numbers: the held-out achievable gain is at most $0.0074$, live switching on Redis at most $-0.0012$, the P6 byte gain at most $0.0055$, and no held-out controller improves on \code{S3-FIFO} by more than $0.0018$. Table~\ref{tab:margins} repeats every margin-based decision at $\delta=0.01$ and $\delta=0.005$, using confidence bounds already reported (exploratory; \code{results/exploratory_margin_sensitivity.json}). At $\delta=0.01$ every held-out, Redis and byte-capacity decision is unchanged, and all 17 held-out controllers remain equivalent to static \code{S3-FIFO} (largest upper bound $0.0093$). At $\delta=0.005$ three decisions fail: HC2 (upper bound $0.0074$), the P6 byte gain ($0.0055$), and RS4 (same-policy noise reaches the margin on $5.7\%$ of pairs, above the $5\%$ allowance); no held-out controller is then equivalent to \code{S3-FIFO}. In the case-study \code{modern6} pool no controller is non-superior at $\delta=0.005$ (lower bounds $-0.0067$ to $-0.0100$), so controller improvements of that size cannot be excluded there. The held-out non-superiority decisions (smallest lower bound $-0.0018$) hold at all three margins. Readers who regard a $0.005$ miss-ratio change as material should read our ``no material headroom'' conclusions as not established at that margin.

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Margin-based decisions at $\delta=0.02$ (pre-specified), $0.01$ and $0.005$ (exploratory). R: reported in this paper; D: derived by comparing a reported confidence bound with $\delta$ (no new runs). Equivalence requires both bounds within $\pm\delta$. ``At boundary'': the bound equals $-\delta$ at the reported four decimals.}
\label{tab:margins}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.29\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}>{\raggedright\arraybackslash}p{0.08\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.12\textwidth}@{}}
\toprule
Decision & Bound used & $\delta=0.02$ & $\delta=0.01$ & $\delta=0.005$ & Source \\
\midrule
HC2: held-out beam gain, upper CI $<\delta$ & $0.0074$ & met & met & not met & R \\
HC3: held-out non-superiority, 17 controllers & lower $\ge -0.0018$ & 17/17 & 17/17 & 17/17 & D (Table~\ref{tab:pools}) \\
HC3 secondary: held-out equivalence & upper $\le 0.0093$ & 17/17 & 17/17 & 0/17 & D (Table~\ref{tab:pools}) \\
HC5: control pairs reaching $\delta$ & max $0.0008$ & 0/159 & 0/159 & 0/159 & D \\
RS3: Redis live-switch gain, upper CI $<\delta$ & $-0.0012$ & met & met & met & D \\
RS4: same-policy noise $\ge\delta$ on $\le 5\%$ of pairs & max $0.0072$ & 0/159 & 0/159 & $5.7\%$, not met & R ($0.005$), D ($0.01$) \\
BH2 (P6 with fallback): byte gain, upper CI $<\delta$ & $0.0055$ & met & met & not met & R \\
BH2 (raw beam, as registered) & $0.0045$ & met & met & met & D \\
Case study \texttt{controller6}: non-superiority (family-macro) & improvement $\le 0.0027$ & 17/17 & 17/17 & 17/17 & D \\
Case study \texttt{modern6}: non-superiority (family-macro) & lower $-0.0067$ to $-0.0100$ & 17/17 & 16/17, 1 at boundary & 0/17 & D (Table~\ref{tab:pools}) \\
Case study \texttt{modern6}: equivalence (family-macro) & upper $\le 0.0054$ & 17/17 & 16/17, 1 at boundary & 0/17 & D (Table~\ref{tab:pools}) \\
Held-out non-superiority vs.\ \texttt{libCacheSim} \texttt{S3-FIFO} & --- & 17/17 & 17/17 & 17/17 & R (exploratory) \\
Held-out pairs with achievable gain $\ge\delta$ & --- & 9/159 & not computed & not computed & R \\
Case-study H1 groups clearing $\delta$ ($c=C$) & --- & 0/90 & not computed & not computed & R \\
\bottomrule
\end{tabular}
\end{table*}

\textbf{Threats to validity.} Table~\ref{tab:threats} lists each threat, the evidence in this paper that addresses it, and what remains. Further details: the held-out pre-specification commits are archived in Software Heritage as \code{swh:1:rev:625925b358897923402aa4972df08a84fb6fb6d2} (held-out study) and \code{swh:1:rev:d541f672319dd9e733c6a895126f0b8bad24f400} (Redis, object-size and second-claims addendum), and one infrastructure incident (a full temporary partition) and all implementation corrections are logged in \code{results/holdout/DEVIATIONS.md}. In the case study, FIU/PDL traces treat each object as unit-size, \code{LD_PRELOAD} capture omits post-map page faults, and FIU traces have $\ge 31\%$ compulsory first-touch misses. The two bandit and two expert-weighted controllers were added after the first results and are post hoc throughout. The sign of the small controller differences depends on the pool and the corpus (Table~\ref{tab:pools}); only the non-superiority conclusion is stable. The planted controls' \code{all21} rows and v1's best static policies (\code{DIP-set-duel}, \code{LIRS}) are among the policies that fail or lack the third-party check. All HAP components beyond H1--H3 are exploratory (Section~\ref{sec:results}).

\begin{table*}[!htbp]
\centering
\footnotesize
\caption{Threats to validity: evidence in this paper and residual risk.}
\label{tab:threats}
\renewcommand{\arraystretch}{1.12}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.24\textwidth}>{\raggedright\arraybackslash}p{0.38\textwidth}>{\raggedright\arraybackslash}p{0.32\textwidth}@{}}
\toprule
Threat & Evidence in the paper & Residual risk \\
\midrule
Case-study corpus dominated by self-generated kernels (60/88; 2--5 windows each) & Held-out corpus has no kernels; corpus-skew split (kernels attenuate: oracle $0.0002$ vs.\ $0.0020$, beam $0.0015$ vs.\ $0.0072$; Supplement Table~\ref{S-tab:corpus-skew}) & Case-study magnitudes are not representative and support only exploratory claims \\
Held-out corpus not independent of the case study & File-level exclusion; seeded draw from a snapshot listing & Same collection, and partly the same sources, as 18 case-study traces; tests replication within one collection \\
Effect directions known before confirmation & Hypotheses and decision rules pushed publicly before download (Software Heritage) & Replication of observed effects, not new predictions \\
Pre-specification, not pre-registration & Public pushes archived; deviations logged & Git history can be rewritten; addendum analyses not blind to the corpus; case-study hypotheses recorded only locally \\
Protocol assembled after seeing case-study data & Commit dates of every exploratory analysis (Section~\ref{sec:results}); held-out test of the fixed protocol & Thresholds ($\delta$, the $5\%$ noise allowance) were chosen with knowledge of case-study outcomes \\
Lenient margin $\delta=0.02$ & Upper CI bounds reported; Table~\ref{tab:margins} at $0.01$ and $0.005$ & At $\delta=0.005$, HC2, the P6 byte gain and RS4 fail, and case-study \texttt{modern6} non-superiority fails \\
Policy implementation fidelity & \texttt{libCacheSim} matched-span check: 7 policies 18/18, \texttt{S3-FIFO} 13/18 (diagnosed); \texttt{modern5} rerun without \texttt{CAR} & \texttt{CAR} (2/18, \texttt{modern6}) and \texttt{LFU-A} (\texttt{controller6}) disagree, by up to $0.052$ and $0.084$; \texttt{CACHEUS} reproduces \texttt{LRU}; \texttt{all21} has 7 failing and 5 uncheckable policies and stays a sensitivity \\
Lower bound only; one lossy migration & Proposition~\ref{prop:beam}; beam widths 1 and 4 barely differ ($0.0030$ vs.\ $0.0033$) & Ghost-list-preserving migration, wider search or finer switch points may find more; no upper bound is given \\
Controller class & 17 pre-specified and 4 post-hoc epoch-based controllers; shadow ranking picks the window winner in $45.1\%$ / $52.8\%$ of windows & Tuned or continuously adapting controllers not tested; budgets fixed in advance, no train/test tuning \\
Unit-size simulation & Redis~8 (P1--P3); size-aware simulator with 5 policies (P1, P2, P6) & Redis policies are sampled approximations; one laptop-class machine; no end-to-end latency; size fixed at first appearance \\
Statistical dependence and power & Family/trace-cluster bootstrap; Holm; case-study MDE $\approx 0.023$; 53 held-out clusters & Within-source dependence remains; the 9-stratum sensitivity is below P5's 20--30 clusters; P4 components not noise-corrected \\
Planted controls are our own designs & v1 failure reported; v2 PV1 and PV3 met & PV2 not evaluable; detection rests on 18 (A,D) traces; ground truth weaker than the achievable optimum \\
Offline reference & Belady MIN: mean $0.4211$, gap $0.0868$ below the per-pair best static policy ($0.5078$); fewer misses on 235 and ties on 29 of 264 pairs & MIN is not a switching bound; reported as a reference only \\
\bottomrule
\end{tabular}
\end{table*}
```

---

## Reproducibility and Conclusion (`sec:conclusion`)

### OLD

```latex
\section{Reproducibility and Conclusion}
\label{sec:conclusion}


\textbf{Reproducibility and data availability.} All simulator code (\code{src/pathA_sim.cpp}), validation tests (\code{make test}, \code{make verify}, \code{tests/external_validation/}), raw CSVs, reproduced statistics (\code{results/reproduced_statistics/}), supplementary material (\code{supplement/supplement.pdf}), and \code{REPRODUCIBILITY.md} are publicly available at \url{https://github.com/anoneurx/drift-gating-reproducibility}.

\textbf{Conclusion.} Replay-based evaluation of policy switching can mislead in both directions, and HAP is a way to find out which. Its independent-replay oracle (P1) is a model-relative screen, not a ceiling: on 53 held-out production traces, executing the oracle's schedule live was worse than replay on 130 of 159 pairs and worse even than the best static policy, while a state-aware search (P6) found achievable schedules that beat the oracle's own value. Planted controls show the same pattern with known ground truth and show that HAP detects material planted gain and stays silent without phase structure. Across both corpora the achievable switching gain over the best static policy was small ($0.0039$ held out, $0.0031$--$0.0033$ in the case study), concentrated in a few sources such as MSR, and smaller than the gain from choosing the right static policy per trace; no online controller improved on static \code{S3-FIFO} by $0.02$ or more. The practical rule is to screen with P1 and P3, never quote P1 as a gain, confirm with P2 and P6, decompose with P4, and infer at the family level with stated margins (P5). The same pattern held on a real Redis server and with object sizes, and for one borderline published claim the verdict depended on the resampling unit. HAP's achievable gain is a lower bound for one migration mechanism; it does not bound switching headroom from above, and its real-system check covers one cache server.
```

### NEW

```latex
\section{Reproducibility and Conclusion}
\label{sec:conclusion}


\textbf{Reproducibility and data availability.} All simulator code (\code{src/pathA_sim.cpp}), validation tests (\code{make test}, \code{make verify}, \code{tests/external_validation/}), raw CSVs, reproduced statistics (\code{results/reproduced_statistics/}), supplementary material (\code{supplement/supplement.pdf}), and \code{REPRODUCIBILITY.md} are publicly available at \url{https://github.com/anoneurx/drift-gating-reproducibility}.

\textbf{Conclusion.} Replay-based evaluation of policy switching can mislead in both directions, and HAP is a way to find out which. Its independent-replay oracle (P1) is a model-relative screen, not a ceiling: on 53 held-out production traces, executing the oracle's schedule live was worse than replay on 130 of 159 pairs and worse even than the best static policy, while a state-aware search (P6) found achievable schedules that beat the oracle's own value. Planted controls show the same pattern with known ground truth; one of them failed its primary criterion. The achievable switching gain over the best static policy was small ($0.0039$ held out, $0.0031$--$0.0033$ in the case study), concentrated in a few sources such as MSR, and smaller than the gain from choosing the right static policy per trace; no online controller improved on static \code{S3-FIFO} by $0.02$ or more, a lenient margin. The practical rule is to screen with P1 and P3, never quote P1 as a gain, confirm with P2 and P6, decompose with P4, and infer at the family level with stated margins (P5). The overstatement recurred on a real Redis server and with object sizes. HAP's achievable gain is a lower bound for one migration mechanism; it does not bound switching headroom from above, and its real-system check covers one cache server.
```

---

## Dataset and Trace Conversion Methodology (`sec:dataset`)

### OLD

```latex
\section{Dataset and Trace Conversion Methodology}
\label{sec:dataset}


The exploratory case study uses 88 traces from 30 workload families (Table~\ref{tab:sources}). Most are not production traces: 60 ($68.2\%$) are page traces of 15 instrumented program kernels that we wrote and ran ourselves, and they yield only $2$--$5$ windows at $W=50\text{k}$--$100\text{k}$. Because the kernels dominate, the case-study magnitudes are not representative of production workloads, and the kernels attenuate measured headroom (Supplement Table~\ref{S-tab:corpus-skew}); all confirmatory claims rest on the held-out production corpus (Section~\ref{sec:holdout}), which contains no kernel traces. In detail, the four sources are: (i)~10 real-application page traces captured via \code{LD_PRELOAD} (\code{tracer/pc_trace.c} interposing \code{read}/\code{pread}/\code{write}/\code{pwrite}/\code{fread}/\code{fwrite}/\code{mmap} on regular files, mapping 4\,KiB file-page keys; \code{SQLite}, \code{git}, Python ETL; 0.31M--2.29M refs); (ii)~60 instrumented-program page traces across 15 kernels (\code{real_traces.cpp}, logging 4\,KiB virtual addresses, 0.30M refs each, median WSS 3,907); (iii)~12 public FIU block-I/O traces~\cite{fiu,pdl} (0.42M--0.50M refs, median WSS 156,736); and (iv)~6 public PDL storage/cache traces~\cite{pdl,msr,twitter} (1.00M-reference prefixes, median WSS 171,824). Both public sets were obtained from the CMU PDL cacheDatasets collection~\cite{pdl}. The primary evaluation uses $W=50\text{k}$ across $1\%$--$50\%$ WSS, while the window and switch-cost sensitivity analysis (Supplement Section~\ref{S-sec:sensitivity}) evaluates $W \in \{5\text{k}, 10\text{k}, 25\text{k}, 50\text{k}, 100\text{k}\}$.

\begin{table}[t]
\centering
\footnotesize
\caption{Exploratory case-study corpus (88 traces, 30 families; 60 traces are self-generated kernel traces)}
\label{tab:sources}
\resizebox{\columnwidth}{!}{\input{table_sources}}
\end{table}

\textbf{Trace conversion \& comparability.} All sources are normalized to dense \code{uint32_t} IDs in first-touch order. For \code{fiu_public} and \code{pdl_public} (\code{oracleGeneral} 24-byte \code{<IQIq} records), each record emits one reference to \code{ids[oid]}, discarding request size (\code{_sz}) and read/write flags; \code{fiu_*_test} retains global train/test IDs (\code{max_id > wss}). Two structural limitations are audited directly: (1)~instrumented kernels comprise $68.2\%$ of traces and yield only $2$--$5$ windows at $W=50\text{k}$--$100\text{k}$; and (2)~FIU traces exhibit $\ge 31\%$ compulsory first-touch misses. Section~\ref{sec:results} therefore reports trace-weighted, 30-family macro-averaged, and 4-source equal-weighted aggregates.
```

### NEW

```latex
(section removed)
```
