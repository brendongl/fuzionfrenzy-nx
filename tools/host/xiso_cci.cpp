// xiso_cci <image.iso> <out.cci>: an Xbox disc image (xiso, or a whole dump: its game partition is taken) as a CCI
// compressed image ("CCIM": Team Resurgent / Cerbios, also read by Repackinator and XGDTool). Each 2048-byte sector is
// stored raw or as one LZ4 block, with an index of their positions, so any sector can be read alone. Past 0xFF000000
// bytes the output is split into <name>.1.cci, <name>.2.cci, ... as the other tools do (FAT32's 4 GB limit).
//
// Layout of one part: a 32-byte header (magic "CCIM", u32 header size 32, u64 uncompressed size, u64 index offset,
// u32 block size 2048, u8 version 1, u8 index alignment 2, u16 0), the sectors, then (sectors + 1) u32 index entries:
// position >> 2, top bit set when the sector is compressed; the last entry is the end. A compressed sector is one byte
// giving the padding length, the LZ4 block, then that many padding bytes up to a multiple of 4.
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <thread>
#include <vector>

#include "lz4hc.h"

namespace {

constexpr uint32_t kSector = 2048;
constexpr uint64_t kSplit = 0xFF000000ull;
constexpr uint64_t kPartitions[] = {0, 0x18300000};
constexpr char kMagic[] = "MICROSOFT*XBOX*MEDIA";
constexpr uint32_t kBatch = 4096;  // sectors compressed at once, across threads

struct Packed {
    std::vector<uint8_t> bytes;  // what goes in the file for this sector
    bool compressed = false;
};

void Put32(std::vector<uint8_t>& v, size_t at, uint32_t x) { std::memcpy(&v[at], &x, 4); }
void Put64(std::vector<uint8_t>& v, size_t at, uint64_t x) { std::memcpy(&v[at], &x, 8); }

Packed Pack(const uint8_t* sector) {
    Packed p;
    char out[LZ4_COMPRESSBOUND(kSector)];
    int n = LZ4_compress_HC(reinterpret_cast<const char*>(sector), out, int(kSector), int(sizeof(out)), 9);
    if (n > 0 && uint32_t(n) < kSector - 8) {
        uint32_t used = uint32_t(n) + 1, pad = (4 - used % 4) % 4;
        p.bytes.resize(used + pad);
        p.bytes[0] = uint8_t(pad);
        std::memcpy(&p.bytes[1], out, size_t(n));
        p.compressed = true;
    } else {
        p.bytes.assign(sector, sector + kSector);
    }
    return p;
}

class Writer {
public:
    explicit Writer(std::filesystem::path out) : out_(std::move(out)) {}

    bool Add(const Packed& p) {
        if (!file_.is_open() && !Start()) return false;
        if (pos_ > kSplit) {
            if (!Finish()) return false;
            split_ = true;
            if (!Start()) return false;
        }
        index_.push_back(uint32_t(pos_ >> 2) | (p.compressed ? 0x80000000u : 0));
        file_.write(reinterpret_cast<const char*>(p.bytes.data()), std::streamsize(p.bytes.size()));
        pos_ += p.bytes.size();
        return bool(file_);
    }

    bool Finish() {
        if (!file_.is_open()) return true;
        uint64_t index_at = pos_;
        index_.push_back(uint32_t(pos_ >> 2));
        file_.write(reinterpret_cast<const char*>(index_.data()), std::streamsize(index_.size() * 4));
        std::vector<uint8_t> h(32);
        std::memcpy(&h[0], "CCIM", 4);
        Put32(h, 4, 32);
        Put64(h, 8, uint64_t(index_.size() - 1) * kSector);
        Put64(h, 16, index_at);
        Put32(h, 24, kSector);
        h[28] = 1;
        h[29] = 2;
        file_.seekp(0);
        file_.write(reinterpret_cast<const char*>(h.data()), 32);
        file_.close();
        bool ok = !file_.fail();
        parts_.push_back(current_);
        index_.clear();
        return ok;
    }

    // a single part keeps the plain name; split parts are <name>.1.cci, <name>.2.cci, ...
    bool Rename() {
        if (!split_ && parts_.size() == 1) return true;
        std::error_code ec;
        for (size_t i = 0; i < parts_.size(); i++) {
            std::filesystem::path to = out_;
            to.replace_extension(std::to_string(i + 1) + ".cci");
            std::filesystem::rename(parts_[i], to, ec);
            if (ec) return false;
            std::printf("part %zu: %s\n", i + 1, to.string().c_str());
        }
        return true;
    }

private:
    bool Start() {
        current_ = out_;
        current_ += ".part" + std::to_string(parts_.size() + 1);
        file_.open(current_, std::ios::binary | std::ios::trunc);
        if (!file_) return false;
        std::vector<uint8_t> blank(32);
        file_.write(reinterpret_cast<const char*>(blank.data()), 32);
        pos_ = 32;
        return bool(file_);
    }

    std::filesystem::path out_, current_;
    std::vector<std::filesystem::path> parts_;
    std::ofstream file_;
    std::vector<uint32_t> index_;
    uint64_t pos_ = 0;
    bool split_ = false;
};

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::fprintf(stderr, "usage: xiso_cci <image.iso> <out.cci>\n");
        return 2;
    }
    std::ifstream in(argv[1], std::ios::binary);
    if (!in) {
        std::fprintf(stderr, "cannot open %s\n", argv[1]);
        return 1;
    }
    in.seekg(0, std::ios::end);
    const uint64_t size = uint64_t(in.tellg());
    uint64_t base = UINT64_MAX;
    for (uint64_t b : kPartitions) {
        char m[20] = {};
        in.seekg(std::streamoff(b + 32 * kSector));
        if (in.read(m, 20) && std::memcmp(m, kMagic, 20) == 0) {
            base = b;
            break;
        }
        in.clear();
    }
    if (base == UINT64_MAX) {
        std::fprintf(stderr, "%s is not an Xbox disc image\n", argv[1]);
        return 1;
    }
    const uint64_t sectors = (size - base + kSector - 1) / kSector;
    std::filesystem::path out = argv[2];
    Writer w(out);
    std::vector<uint8_t> buf(size_t(kBatch) * kSector);
    std::vector<Packed> packed(kBatch);
    const unsigned threads = std::max(1u, std::thread::hardware_concurrency());
    uint64_t done = 0, stored = 0, last_pct = 101;
    in.clear();
    in.seekg(std::streamoff(base));
    while (done < sectors) {
        const uint32_t n = uint32_t(std::min<uint64_t>(kBatch, sectors - done));
        std::fill(buf.begin(), buf.begin() + size_t(n) * kSector, 0);
        in.read(reinterpret_cast<char*>(buf.data()), std::streamsize(size_t(n) * kSector));
        in.clear();  // a last short sector reads short; the rest of it stays zero
        std::atomic<uint32_t> next{0};
        std::vector<std::thread> pool;
        for (unsigned t = 0; t < threads; t++)
            pool.emplace_back([&] {
                for (uint32_t i; (i = next++) < n;) packed[i] = Pack(&buf[size_t(i) * kSector]);
            });
        for (auto& t : pool) t.join();
        for (uint32_t i = 0; i < n; i++) {
            if (!w.Add(packed[i])) {
                std::fprintf(stderr, "cannot write %s\n", out.string().c_str());
                return 1;
            }
            stored += packed[i].bytes.size();
        }
        done += n;
        uint64_t pct = done * 100 / sectors;
        if (pct != last_pct) {
            std::printf("progress %llu%%\n", (unsigned long long)pct);
            std::fflush(stdout);
            last_pct = pct;
        }
    }
    if (!w.Finish() || !w.Rename()) {
        std::fprintf(stderr, "cannot finish %s\n", out.string().c_str());
        return 1;
    }
    std::error_code ec;
    std::filesystem::path single = out;
    single += ".part1";
    if (std::filesystem::exists(single, ec)) std::filesystem::rename(single, out, ec);
    std::printf("done: %llu sectors, %llu bytes in, %llu bytes stored\n", (unsigned long long)sectors,
                (unsigned long long)(size - base), (unsigned long long)stored);
    return ec ? 1 : 0;
}
