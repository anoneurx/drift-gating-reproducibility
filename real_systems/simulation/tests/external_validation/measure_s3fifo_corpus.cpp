// tests/external_validation/measure_s3fifo_corpus.cpp
// Deterministic corpus runner: measures static S3-FIFO eval miss ratio for every
// row/capacity in results/raw/manifest.csv using the *actual* S3FIFO in
// src/pathA_sim.cpp. Used to quantify the ghost-hit over-eviction fix.
//
// Usage: measure_s3fifo_corpus <repo-root> [manifest.csv]
// Output: CSV on stdout: trace,cap_frac,C,refs,warm,total_miss,eval_miss,eval_miss_ratio
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#define main pathA_sim_main
#include "../../src/pathA_sim.cpp"
#undef main

struct Row {
    std::string trace, path;
    int np;
    std::vector<std::pair<double, int>> caps;  // (cap_frac, C)
};

static std::vector<std::string> split(const std::string& s, char d) {
    std::vector<std::string> out;
    std::string cur;
    std::stringstream ss(s);
    while (std::getline(ss, cur, d)) out.push_back(cur);
    return out;
}

int main(int argc, char** argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s <repo-root> [manifest.csv]\n", argv[0]);
        return 1;
    }
    std::string root = argv[1];
    std::string manifest = argc >= 3 ? argv[2] : root + "/results/raw/manifest.csv";
    std::ifstream in(manifest);
    if (!in) { fprintf(stderr, "cannot open manifest %s\n", manifest.c_str()); return 1; }

    std::string line;
    std::getline(in, line);  // header
    std::vector<Row> rows;
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        auto f = split(line, ',');
        if (f.size() < 9) continue;
        Row r;
        r.trace = f[0];
        r.path = f[3];
        r.np = std::stoi(f[7]);
        for (auto& tok : split(f[8], ';')) {
            auto kv = split(tok, ':');
            if (kv.size() == 2) r.caps.push_back({std::stod(kv[0]), std::stoi(kv[1])});
        }
        rows.push_back(r);
    }

    printf("trace,cap_frac,C,refs,warm,total_miss,eval_miss,eval_miss_ratio\n");
    for (auto& r : rows) {
        std::ifstream tin(root + "/" + r.path, std::ios::binary);
        if (!tin) { fprintf(stderr, "cannot open trace %s\n", r.path.c_str()); return 1; }
        tin.seekg(0, std::ios::end);
        size_t bytes = (size_t)tin.tellg();
        tin.seekg(0, std::ios::beg);
        std::vector<u32> refs(bytes / sizeof(u32));
        tin.read((char*)refs.data(), (std::streamsize)(refs.size() * sizeof(u32)));
        if (refs.empty()) { fprintf(stderr, "empty trace %s\n", r.path.c_str()); return 1; }

        NP = r.np;
        u32 maxPage = *std::max_element(refs.begin(), refs.end());
        if ((u64)maxPage + 1 > (u64)NP) NP = (int)std::min<u64>((u64)maxPage + 1, 1ULL << 28);
        size_t warm = std::min<size_t>(100000, refs.size() / 10);
        // Match src/pathA_sim.cpp oracle mode: evaluation is truncated to whole
        // W=50,000 windows, so evalEnd = warm + floor((refs-warm)/W)*W.
        size_t window = 50000;
        size_t nEval = refs.size() - warm;
        size_t nWin = nEval / window;
        if (nWin == 0) { fprintf(stderr, "trace too short for window %s\n", r.trace.c_str()); return 1; }
        size_t evalRefs = nWin * window;
        size_t evalEnd = warm + evalRefs;

        for (auto& cp : r.caps) {
            auto pol = mkPolicy("S3-FIFO", cp.second);
            size_t totalMiss = 0, evalMiss = 0;
            for (size_t i = 0; i < evalEnd; i++) {
                if (!pol->access(refs[i])) {
                    totalMiss++;
                    if (i >= warm) evalMiss++;
                }
            }
            printf("%s,%.2f,%d,%zu,%zu,%zu,%zu,%.9f\n", r.trace.c_str(), cp.first,
                   cp.second, refs.size(), warm, totalMiss, evalMiss,
                   (double)evalMiss / (double)evalRefs);
        }
    }
    return 0;
}
