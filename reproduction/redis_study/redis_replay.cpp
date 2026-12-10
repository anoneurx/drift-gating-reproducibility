// Replay a dense-ID uint32 trace against a real redis-server over a unix socket.
//
// Each request is one `SET <key> x NX GET` (non-integer value: redis shares small-integer value objects
// only under non-LRU/LFU policies, which would give allkeys-random ~1/3 more keys per byte): a nil reply means the key was absent (miss, and it is
// inserted); a bulk reply means a hit (the key is touched, like GET). Because the command stream does
// not depend on replies, it can be pipelined without changing semantics: redis executes pipelined
// commands one at a time and runs eviction before each.
//
// The schedule gives one maxmemory-policy per evaluation window; a `CONFIG SET maxmemory-policy` is
// sent at each window boundary where the policy changes (and once before warm-up). A DBSIZE is sent
// at every window end to record the resident key count.
//
// Pacing: commands go out in batches of --batch; each batch waits for its replies and then sleeps
// until batch_index * batch / rate seconds after the start, so wall-clock time per request is fixed
// (redis LRU clock and LFU decay are wall-clock based).
//
// Output CSV: window,policy,misses,requests,dbsize,elapsed_s
#include <arpa/inet.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

using namespace std;
using clk = chrono::steady_clock;

static int fd = -1;
static string rbuf;
static size_t rpos = 0;

static void die(const string& m) { fprintf(stderr, "redis_replay: %s\n", m.c_str()); exit(2); }

static void send_all(const string& s) {
    size_t off = 0;
    while (off < s.size()) {
        ssize_t n = ::send(fd, s.data() + off, s.size() - off, 0);
        if (n <= 0) die("send failed");
        off += (size_t)n;
    }
}

static void fill() {
    if (rpos > (1 << 20)) { rbuf.erase(0, rpos); rpos = 0; }
    char tmp[1 << 16];
    ssize_t n = ::recv(fd, tmp, sizeof tmp, 0);
    if (n <= 0) die("recv failed (server gone?)");
    rbuf.append(tmp, (size_t)n);
}

static string line() {  // returns one CRLF-terminated line without CRLF
    for (;;) {
        size_t e = rbuf.find("\r\n", rpos);
        if (e != string::npos) { string l = rbuf.substr(rpos, e - rpos); rpos = e + 2; return l; }
        fill();
    }
}

// Reply kinds: 0 = SET NX GET (returns 1 for miss), 1 = simple OK, 2 = integer
static long long reply(int kind) {
    string l = line();
    if (l.empty()) die("empty reply");
    if (l[0] == '-') die("server error: " + l);
    if (kind == 0) {
        if (l[0] != '$') die("unexpected reply to SET: " + l);
        long long len = atoll(l.c_str() + 1);
        if (len < 0) return 1;  // nil: key was absent -> miss
        while (rbuf.size() - rpos < (size_t)len + 2) fill();
        rpos += (size_t)len + 2;
        return 0;
    }
    if (kind == 1) { if (l[0] != '+') die("expected +OK: " + l); return 0; }
    if (l[0] != ':') die("expected integer: " + l);
    return atoll(l.c_str() + 1);
}

static string cmd(const vector<string>& a) {
    string s = "*" + to_string(a.size()) + "\r\n";
    for (auto& x : a) s += "$" + to_string(x.size()) + "\r\n" + x + "\r\n";
    return s;
}

int main(int argc, char** argv) {
    string trace, sock, sched, out;
    size_t window = 50000, batch = 1000;
    long long warmArg = -1;
    double rate = 100000;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto nx = [&]() { if (i + 1 >= argc) die("missing value for " + a); return string(argv[++i]); };
        if (a == "--trace") trace = nx();
        else if (a == "--sock") sock = nx();
        else if (a == "--schedule") sched = nx();
        else if (a == "--out") out = nx();
        else if (a == "--window") window = stoul(nx());
        else if (a == "--batch") batch = stoul(nx());
        else if (a == "--rate") rate = stod(nx());
        else if (a == "--warm") warmArg = stoll(nx());
        else die("unknown arg " + a);
    }
    if (trace.empty() || sock.empty() || sched.empty() || out.empty()) die("need --trace --sock --schedule --out");

    vector<uint32_t> refs;
    {
        ifstream f(trace, ios::binary);
        if (!f) die("cannot open trace");
        f.seekg(0, ios::end);
        size_t n = (size_t)f.tellg() / 4;
        f.seekg(0);
        refs.resize(n);
        f.read((char*)refs.data(), (streamsize)(n * 4));
    }
    // Same warm-up/window convention as src/pathA_sim.cpp
    size_t warm = warmArg >= 0 ? (size_t)warmArg : min<size_t>(100000, refs.size() / 10);
    size_t nWin = (refs.size() - warm) / window;
    vector<string> pol;
    {
        stringstream ss(sched);
        string t;
        while (getline(ss, t, ',')) pol.push_back(t);
    }
    if (pol.size() == 1) pol.assign(nWin, pol[0]);
    if (pol.size() != nWin) die("schedule has " + to_string(pol.size()) + " entries, need " + to_string(nWin));

    fd = socket(AF_UNIX, SOCK_STREAM, 0);
    sockaddr_un addr{};
    addr.sun_family = AF_UNIX;
    strncpy(addr.sun_path, sock.c_str(), sizeof addr.sun_path - 1);
    if (connect(fd, (sockaddr*)&addr, sizeof addr) != 0) die("connect failed: " + sock);

    send_all(cmd({"CONFIG", "SET", "maxmemory-policy", pol[0]}));
    reply(1);

    const size_t end = warm + nWin * window;
    vector<long long> wmiss(nWin, 0), wdb(nWin, 0);
    vector<double> wtime(nWin, 0);
    auto t0 = clk::now();
    size_t i = 0, nb = 0;
    string buf;
    vector<int> kinds;
    vector<long long> kindWin;  // window index for DBSIZE replies, -1 otherwise
    char key[16];
    while (i < end) {
        buf.clear();
        kinds.clear();
        kindWin.clear();
        size_t stop = min(end, i + batch);
        for (; i < stop; i++) {
            if (i >= warm && (i - warm) % window == 0) {
                size_t w = (i - warm) / window;
                if (w > 0 && pol[w] != pol[w - 1]) {
                    buf += cmd({"CONFIG", "SET", "maxmemory-policy", pol[w]});
                    kinds.push_back(1); kindWin.push_back(-1);
                }
            }
            snprintf(key, sizeof key, "%08x", refs[i]);
            buf += "*5\r\n$3\r\nSET\r\n$8\r\n";
            buf.append(key, 8);
            buf += "\r\n$1\r\nx\r\n$2\r\nNX\r\n$3\r\nGET\r\n";
            kinds.push_back(0);
            kindWin.push_back(i >= warm ? (long long)((i - warm) / window) : -2);
            if (i + 1 > warm && (i + 1 - warm) % window == 0) {
                buf += cmd({"DBSIZE"});
                kinds.push_back(2);
                kindWin.push_back((long long)((i + 1 - warm) / window) - 1);
            }
        }
        send_all(buf);
        for (size_t k = 0; k < kinds.size(); k++) {
            long long r = reply(kinds[k]);
            if (kinds[k] == 0 && kindWin[k] >= 0) wmiss[kindWin[k]] += r;
            if (kinds[k] == 2) {
                wdb[kindWin[k]] = r;
                wtime[kindWin[k]] = chrono::duration<double>(clk::now() - t0).count();
            }
        }
        nb++;
        auto due = t0 + chrono::duration_cast<clk::duration>(chrono::duration<double>(nb * (double)batch / rate));
        this_thread::sleep_until(due);
    }
    FILE* fo = fopen(out.c_str(), "w");
    if (!fo) die("cannot write out");
    fprintf(fo, "window,policy,misses,requests,dbsize,elapsed_s\n");
    for (size_t w = 0; w < nWin; w++)
        fprintf(fo, "%zu,%s,%lld,%zu,%lld,%.3f\n", w, pol[w].c_str(), wmiss[w], window, wdb[w], wtime[w]);
    fclose(fo);
    return 0;
}
