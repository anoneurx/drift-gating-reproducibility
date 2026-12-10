import argparse
import re
import subprocess
import sys

REFS = {
 "merlin": r"L. Li, J. Guo, Y. Fan, J. Wu, Z. Wang, J. Zhang, Y. Tamir, X. Wang, Y. Luo, and D. Zhou, ``Merlin: An efficient adaptive cache eviction algorithm via fine-grained characterization,'' in \emph{Proc. 20th USENIX Symp. Oper. Syst. Design Implement. (OSDI)}, 2026, pp. 2223--2239.",
 "scion": r"Q. Wang, ``SCION: Size-aware policy orchestration for nonstationary object caches,'' arXiv:2605.01055, 2026.",
 "wakman": r"S. K. Morisetty, V. Lokegaonkar, S. M. Varghese, and W. Harris, ``WAKMan: Workload aware KVCache manager,'' arXiv:2610.36355, 2026.",
 "beyondstatic": r"Y. Zhang, I. McDougall, J. Li, S. Wadle, V. Singh, and K. Sankaralingam, ``Beyond static policies: Exploring dynamic policy selection for single-thread performance optimization,'' arXiv:2605.05471, 2026.",
 "moereplay": r"Y. Zhang, ``Reproducible evaluation of MoE expert caching: Replay semantics, workload contamination, and operating regimes,'' arXiv:2608.07911, 2026.",
 "arc": r"N. Megiddo and D. S. Modha, ``ARC: A self-tuning, low overhead replacement cache,'' in \emph{Proc. 2nd USENIX Conf. File Storage Technol. (FAST)}, 2003, pp. 115--130.",
 "car": r"S. Bansal and D. S. Modha, ``CAR: Clock with adaptive replacement,'' in \emph{Proc. 3rd USENIX Conf. File Storage Technol. (FAST)}, 2004, pp. 187--200.",
 "lirs": r"S. Jiang and X. Zhang, ``LIRS: An efficient low inter-reference recency set replacement policy to improve buffer cache performance,'' in \emph{Proc. ACM SIGMETRICS}, 2002, pp. 31--42.",
 "twoq": r"T. Johnson and D. Shasha, ``2Q: A low overhead high performance buffer management replacement algorithm,'' in \emph{Proc. 20th Int. Conf. Very Large Data Bases (VLDB)}, 1994, pp. 439--450.",
 "s3fifo": r"J. Yang, Y. Zhang, Z. Qiu, Y. Yue, and K. V. Rashmi, ``FIFO queues are all you need for cache eviction,'' in \emph{Proc. 29th ACM Symp. Oper. Syst. Princ. (SOSP)}, 2023, pp. 130--149.",
 "gama": r"J. Gama, I. \v{Z}liobait\.{e}, A. Bifet, M. Pechenizkiy, and A. Bouchachia, ``A survey on concept drift adaptation,'' \emph{ACM Comput. Surv.}, vol. 46, no. 4, Art. no. 44, 2014.",
 "adwin": r"A. Bifet and R. Gavald\`{a}, ``Learning from time-changing data with adaptive windowing,'' in \emph{Proc. SIAM Int. Conf. Data Mining (SDM)}, 2007, pp. 443--448.",
 "seq": r"G. Glass and P. Cao, ``Adaptive page replacement based on memory reference behavior,'' in \emph{Proc. ACM SIGMETRICS}, 1997, pp. 115--126.",
 "eelru": r"Y. Smaragdakis, S. Kaplan, and P. Wilson, ``EELRU: Simple and effective adaptive page replacement,'' in \emph{Proc. ACM SIGMETRICS}, 1999, pp. 122--133.",
 "acme02": r"I. Ari, A. Amer, R. Gramacy, E. L. Miller, S. A. Brandt, and D. D. E. Long, ``ACME: Adaptive caching using multiple experts,'' in \emph{Proc. Workshop Distrib. Data Struct. (WDAS)}, 2002.",
 "lecar": r"G. Vietri \emph{et al.}, ``Driving cache replacement with ML-based LeCaR,'' in \emph{Proc. 10th USENIX Workshop Hot Topics Storage File Syst. (HotStorage)}, 2018.",
 "cacheus": r"L. V. Rodriguez \emph{et al.}, ``Learning cache replacement with CACHEUS,'' in \emph{Proc. 19th USENIX Conf. File Storage Technol. (FAST)}, 2021, pp. 341--354.",
 "mini": r"C. Waldspurger, T. Saemundsson, I. Ahmad, and N. Park, ``Cache modeling and optimization using miniature simulations,'' in \emph{Proc. USENIX Annu. Tech. Conf. (ATC)}, 2017, pp. 487--498.",
 "shards": r"C. A. Waldspurger, N. Park, A. Garthwaite, and I. Ahmad, ``Efficient MRC construction with SHARDS,'' in \emph{Proc. 13th USENIX Conf. File Storage Technol. (FAST)}, 2015, pp. 95--110.",
 "l3cache": r"W. Zhou, Z. Niu, Y. Xiong, J. Fang, and Q. Wang, ``3L-Cache: Low overhead and precise learning-based eviction policy for caches,'' in \emph{Proc. 23rd USENIX Conf. File Storage Technol. (FAST)}, 2025, pp. 237--254.",
 "lpr": r"H. Kim, ``Learning-based page replacement scheme for efficient I/O processing,'' \emph{Sci. Rep.}, vol. 15, 2025, doi: 10.1038/s41598-025-88736-4.",
 "eaclock": r"G. Yuan, X. Li, S. Wu, Y. Zhu, D. Yang, C. Yao, X. Tang, and G. Chen, ``EACLOCK: An efficient and adaptive page replacement algorithm to understand your workload,'' \emph{IEEE Trans. Knowl. Data Eng.}, vol. 38, no. 11, pp. 7387--7401, Nov. 2026, doi: 10.1109/TKDE.2026.3724159. [Online]. Available: \url{https://doi.org/10.1109/TKDE.2026.3724159}.",
 "clock2q": r"Y. Zhai \emph{et al.}, ``Clock2Q+: A simple and efficient replacement algorithm for metadata cache in VMware vSAN,'' \emph{Proc. VLDB Endow.}, vol. 19, no. 12, pp. 3874--3887, 2026, doi: 10.14778/3827998.3828002.",
 "s4fifo": r"H. Xia, W. Nixon, B. D. Marthen, P. Bhandari, and J. Yang, ``Learning-augmented heuristics: Simple yet smart, robust and interpretable cache eviction,'' in \emph{Proc. 20th USENIX Symp. Oper. Syst. Design Implement. (OSDI)}, 2026, pp. 2241--2259.",
 "lrb": r"Z. Song, D. S. Berger, K. Li, and W. Lloyd, ``Learning relaxed Belady for content distribution network caching,'' in \emph{Proc. 17th USENIX Symp. Networked Syst. Design Implement. (NSDI)}, 2020, pp. 529--544.",
 "hawkeye": r"A. Jain and C. Lin, ``Back to the future: Leveraging Belady's algorithm for improved cache replacement,'' in \emph{Proc. 43rd Int. Symp. Comput. Archit. (ISCA)}, 2016, pp. 78--89.",
 "twitter": r"J. Yang, Y. Yue, and K. V. Rashmi, ``A large scale analysis of hundreds of in-memory cache clusters at Twitter,'' in \emph{Proc. 14th USENIX Symp. Oper. Syst. Design Implement. (OSDI)}, 2020, pp. 191--208.",
 "hedge": r"Y. Freund and R. E. Schapire, ``A decision-theoretic generalization of on-line learning and an application to boosting,'' \emph{J. Comput. Syst. Sci.}, vol. 55, no. 1, pp. 119--139, 1997.",
 "fiu": r"R. Koller and R. Rangaswami, ``I/O deduplication: Utilizing content similarity to improve I/O performance,'' \emph{ACM Trans. Storage}, vol. 6, no. 3, Art. no. 13, 2010.",
 "msched": r"W. Shen, Y. Chen, R. Chen, and H. Chen, ``Towards fully-fledged GPU multitasking via proactive memory scheduling,'' arXiv:2512.24637, 2025.",
 "gpuext": r"Y. Zheng \emph{et al.}, ``gpu\_ext: Extensible OS policies for GPUs via eBPF,'' arXiv:2512.12615, 2025.",
 "page": r"E. S. Page, ``Continuous inspection schemes,'' \emph{Biometrika}, vol. 41, no. 1--2, pp. 100--115, 1954.",
 "msr": r"D. Narayanan, A. Donnelly, and A. Rowstron, ``Write off-loading: Practical power management for enterprise storage,'' \emph{ACM Trans. Storage}, vol. 4, no. 3, Art. no. 10, 2008.",
 "belady": r"L. A. Belady, ``A study of replacement algorithms for a virtual-storage computer,'' \emph{IBM Syst. J.}, vol. 5, no. 2, pp. 78--101, 1966.",
 "mts": r"A. Borodin, N. Linial, and M. E. Saks, ``An optimal on-line algorithm for metrical task system,'' \emph{J. ACM}, vol. 39, no. 4, pp. 745--763, 1992.",
"chledowski": r"J. Ch{\l}\k{e}dowski, A. Polak, B. Szabucki, and K. \.{Z}o{\l}na, ``Robust learning-augmented caching: An experimental study,'' in \emph{Proc. 38th Int. Conf. Mach. Learn. (ICML)}, 2021, pp. 1920--1930.",
 "lykouris": r"T. Lykouris and S. Vassilvitskii, ``Competitive caching with machine learned advice,'' \emph{J. ACM}, vol. 68, no. 4, Art. no. 24, 2021, doi: 10.1145/3447579.",
 "rohatgi": r"D. Rohatgi, ``Near-optimal bounds for online caching with machine learned advice,'' in \emph{Proc. ACM-SIAM Symp. Discrete Algorithms (SODA)}, 2020, pp. 1834--1845.",
 "wei": r"A. Wei, ``Better and simpler learning-augmented online caching,'' in \emph{Proc. APPROX/RANDOM}, 2020, pp. 60:1--60:17.",
 "blumburch": r"A. Blum and C. Burch, ``On-line learning and the metrical task system problem,'' \emph{Mach. Learn.}, vol. 39, no. 1, pp. 35--58, 2000.",
 "herbsterwarmuth": r"M. Herbster and M. K. Warmuth, ``Tracking the best expert,'' \emph{Mach. Learn.}, vol. 32, no. 2, pp. 151--178, 1998, doi: 10.1023/A:1007424614876.",
 "wilcoxon": r"F. Wilcoxon, ``Individual comparisons by ranking methods,'' \emph{Biometrics Bull.}, vol. 1, no. 6, pp. 80--83, 1945.",
 "holm": r"S. Holm, ``A simple sequentially rejective multiple test procedure,'' \emph{Scand. J. Stat.}, vol. 6, no. 2, pp. 65--70, 1979.",
 "clockpro": r"S. Jiang, F. Chen, and X. Zhang, ``CLOCK-Pro: An effective improvement of the CLOCK replacement,'' in \emph{Proc. USENIX Annu. Tech. Conf. (ATC)}, 2005, pp. 323--336.",
 "dip": r"M. K. Qureshi, A. Jaleel, Y. N. Patt, S. C. Steely Jr., and J. Emer, ``Adaptive insertion policies for high performance caching,'' in \emph{Proc. 34th Int. Symp. Comput. Archit. (ISCA)}, 2007, pp. 381--391, doi: 10.1145/1250662.1250709.",
 "mglru": r"Linux Kernel Organization, ``Multi-gen LRU,'' Linux kernel documentation, 2026. [Online]. Available: \url{https://docs.kernel.org/mm/multigen_lru.html}",
 "libcachesim": r"J. Yang \emph{et al.}, ``libCacheSim: a high-performance library for building cache simulators,'' software, commit 9fb64ef (Dec.~2, 2026), Apache-2.0. [Online]. Available: \url{https://github.com/1a1a11a/libCacheSim}.",
 "pdl": r"CMU Parallel Data Laboratory, ``Cache eviction tactics: cacheDatasets trace collection,'' accessed Nov. 24, 2026. [Online]. Available: \url{https://pdl.cmu.edu/CacheEviction/index.shtml}.",
 # Added in this revision; verified against the publisher and conference records.
 "sieve": r"Y. Zhang, J. Yang, Y. Yue, Y. Vigfusson, and K. V. Rashmi, ``SIEVE is simpler than LRU: An efficient turn-key eviction algorithm for web caches,'' in \emph{Proc. 21st USENIX Symp. Networked Syst. Design Implement. (NSDI)}, 2024, pp. 1229--1246.",
 "georges07": r"A. Georges, D. Buytaert, and L. Eeckhout, ``Statistically rigorous Java performance evaluation,'' in \emph{Proc. 22nd ACM SIGPLAN Conf. Object-Oriented Programming, Systems, Languages, and Applications (OOPSLA)}, 2007, pp. 57--76, doi: 10.1145/1297027.1297033.",
 "kalibera13": r"T. Kalibera and R. Jones, ``Rigorous benchmarking in reasonable time,'' in \emph{Proc. 2013 Int. Symp. Memory Management (ISMM)}, 2013, pp. 63--74.",
 "hoefler15": r"T. Hoefler and R. Belli, ``Scientific benchmarking of parallel computing systems: Twelve ways to tell the masses when reporting performance results,'' in \emph{Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)}, 2015, Art. no. 73.",
 "wtinylfu": r"G. Einziger, R. Friedman, and B. Manes, ``TinyLFU: A highly efficient cache admission policy,'' \emph{ACM Trans. Storage}, vol. 13, no. 4, pp. 1--31, 2017, doi: 10.1145/3149371.",
 "lhd": r"N. Beckmann, H. Chen, and A. Cidon, ``LHD: Improving cache hit rate by maximizing hit density,'' in \emph{Proc. 15th USENIX Symp. Networked Syst. Design Implement. (NSDI)}, 2018, pp. 389--403.",
}

def main():
    parser = argparse.ArgumentParser(description="Inject the shared bibliography and compile the manuscript.")
    parser.add_argument(
        "--acmart",
        action="store_true",
        help="build the ACM TOS/acmart version (main_acmart_template.tex -> main_acmart.tex)",
    )
    parser.add_argument("--source", help="template to read (default: main_template.tex, or main_acmart_template.tex with --acmart)")
    parser.add_argument("--output", help="generated .tex (default: main.tex, or main_acmart.tex with --acmart)")
    parser.add_argument("--skip-supplement", action="store_true", help="do not rebuild supplement.aux first")
    args = parser.parse_args()

    source = args.source or ("main_acmart_template.tex" if args.acmart else "main_template.tex")
    output = args.output or ("main_acmart.tex" if args.acmart else "main.tex")

    if args.acmart:
        # Fail early with an actionable message if acmart.cls is missing or is a
        # stray placeholder (e.g. a failed download saved as "404: Not Found").
        try:
            cls = subprocess.run(
                ["kpsewhich", "acmart.cls"], capture_output=True, text=True
            )
            cls_path = cls.stdout.strip()
        except FileNotFoundError:
            cls_path = ""
        valid = False
        if cls_path:
            try:
                with open(cls_path, encoding="utf8", errors="replace") as fh:
                    valid = "\\ProvidesClass" in fh.read()
            except OSError:
                valid = False
        if not valid:
            sys.exit(
                "error: acmart.cls not found (or invalid).\n"
                "Install the ACM class (Debian/Ubuntu: texlive-publishers) or\n"
                "place acmart.cls in ~/texmf/tex/latex/acmart/."
            )
        print("acmart.cls:", cls_path)

    src = open(source, encoding="utf8").read()
    body = src.split("%%BIBLIOGRAPHY%%")[0]
    order = []
    for m in re.finditer(r"\\cite\{([^}]*)\}", body):
        for k in m.group(1).split(","):
            k = k.strip()
            if k not in order:
                order.append(k)
    missing = [k for k in order if k not in REFS]
    unused = [k for k in REFS if k not in order]
    assert not missing, missing
    print("source:", source, "output:", output)
    print("cited:", len(order), "unused:", unused)

    if not args.skip_supplement:
        for _ in range(2):
            r = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "supplement.tex"],
                cwd="../supplement",
                capture_output=True,
            )
            if r.returncode != 0:
                print(r.stdout[-3000:].decode("utf8", "replace"))
                sys.exit(1)

    bib = "\\begin{thebibliography}{%d}\n\\footnotesize\n\\setlength{\\itemsep}{0pt}\n" % len(order)
    for k in order:
        bib += "\\bibitem{%s} %s\n" % (k, REFS[k])
    bib += "\\end{thebibliography}\n"
    out = src.replace("%%BIBLIOGRAPHY%%", bib)
    open(output, "w", encoding="utf8").write(out)
    for _ in range(2):
        r = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", output],
            capture_output=True,
        )
        if r.returncode != 0:
            print(r.stdout[-3000:].decode("utf8", "replace"))
            sys.exit(1)
    print("compiled", output.replace(".tex", ".pdf"))


if __name__ == "__main__":
    main()
