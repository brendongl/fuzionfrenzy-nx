#include "kernel/disc.h"

#include <algorithm>
#include <cctype>
#include <cstring>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <unistd.h>
#endif

namespace kernel {

namespace {

constexpr uint32_t kSector = 2048;
// the game partition: at the start of an xiso, past the video partition of a whole original Xbox disc dump
constexpr uint64_t kPartitions[] = {0, 0x18300000};
// volume descriptor, sector 32 of the partition: magic, root table sector and size, FILETIME, magic again at +0x7EC
constexpr uint32_t kVolume = 32 * kSector;
constexpr char kMagic[] = "MICROSOFT*XBOX*MEDIA";
constexpr size_t kMagicSize = sizeof(kMagic) - 1;
// A folder is a table of entries in a binary tree: +0 left and +2 right entry (in 4-byte units, 0 for none),
// +4 sector, +8 size, +0xC attributes (0x10 folder), +0xD name length, +0xE name. A table of 0xFF is empty.
constexpr uint32_t kEntryHead = 0xE;
constexpr uint8_t kFolder = 0x10;
constexpr uint32_t kMaxTable = 16 << 20;

std::unique_ptr<Disc> g_mounted;

// CCI (Team Resurgent / Cerbios compressed image): header magic "CCIM", header size 32, 2048-byte blocks, version 1,
// index alignment 2 (positions in 4-byte units)
constexpr uint32_t kCciHeader = 32;

// an LZ4 block (the format of lz4's LZ4_decompress_safe): the bytes written, -1 when the block is bad or too long
int Lz4Decode(const uint8_t* src, size_t n, uint8_t* dst, size_t cap) {
    const uint8_t *ip = src, *end = src + n;
    uint8_t* op = dst;
    while (ip < end) {
        unsigned token = *ip++;
        size_t lit = token >> 4;
        if (lit == 15) {
            unsigned b;
            do {
                if (ip >= end) return -1;
                b = *ip++;
                lit += b;
            } while (b == 255);
        }
        if (size_t(end - ip) < lit || cap - size_t(op - dst) < lit) return -1;
        std::memcpy(op, ip, lit);
        op += lit;
        ip += lit;
        if (ip >= end) break;  // the last sequence has literals only
        if (end - ip < 2) return -1;
        size_t off = size_t(ip[0]) | (size_t(ip[1]) << 8);
        ip += 2;
        if (off == 0 || off > size_t(op - dst)) return -1;
        size_t match = token & 15;
        if (match == 15) {
            unsigned b;
            do {
                if (ip >= end) return -1;
                b = *ip++;
                match += b;
            } while (b == 255);
        }
        match += 4;
        if (cap - size_t(op - dst) < match) return -1;
        const uint8_t* from = op - off;
        for (size_t i = 0; i < match; i++) op[i] = from[i];  // may overlap: byte by byte
        op += match;
    }
    return int(op - dst);
}

bool EndsWith(const std::string& s, std::string_view tail) {
    return s.size() >= tail.size() && std::equal(tail.rbegin(), tail.rend(), s.rbegin(), [](char a, char b) {
               return std::tolower(uint8_t(a)) == std::tolower(uint8_t(b));
           });
}

intptr_t OpenRead(const std::filesystem::path& path) {
#ifdef _WIN32
    return intptr_t(CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, FILE_FLAG_OVERLAPPED,
                                nullptr));
#else
    return open(path.c_str(), O_RDONLY | O_CLOEXEC);  // review note: not inherited across Relaunch's execv
#endif
}

void CloseFile(intptr_t file) {
    if (file == -1) return;
#ifdef _WIN32
    CloseHandle(HANDLE(file));
#else
    close(int(file));
#endif
}

bool SameName(std::string_view a, std::string_view b) {
    return a.size() == b.size() && std::equal(a.begin(), a.end(), b.begin(), [](char x, char y) {
               return std::toupper(uint8_t(x)) == std::toupper(uint8_t(y));
           });
}

std::string Upper(std::string s) {
    for (char& c : s) c = char(std::toupper(uint8_t(c)));
    return s;
}

}  // namespace

Disc::~Disc() {
    for (const Part& p : parts_)
        if (p.file != file_) CloseFile(p.file);
    CloseFile(file_);
}

uint32_t Disc::ReadAt(uint64_t at, void* out, uint32_t len) const {
    return parts_.empty() ? ReadFile(file_, at, out, len) : ReadCci(at, out, len);
}

// one sector of a CCI image: stored as it is, or one byte of padding length, an LZ4 block, the padding
bool Disc::ReadSector(uint64_t sector, uint8_t* out) const {
    for (const Part& p : parts_) {
        uint64_t count = p.index.size() - 1;
        if (sector < p.first || sector >= p.first + count) continue;
        size_t i = size_t(sector - p.first);
        uint64_t at = uint64_t(p.index[i] & 0x7FFFFFFFu) << 2, end = uint64_t(p.index[i + 1] & 0x7FFFFFFFu) << 2;
        if (end <= at || end - at > kSector) return false;
        uint32_t stored = uint32_t(end - at);
        if (!(p.index[i] & 0x80000000u) && stored == kSector) return ReadFile(p.file, at, out, kSector) == kSector;
        uint8_t packed[kSector];
        if (ReadFile(p.file, at, packed, stored) != stored || 1u + packed[0] > stored) return false;
        return Lz4Decode(packed + 1, stored - 1 - packed[0], out, kSector) == int(kSector);
    }
    return false;
}

// reads span sectors; the last one read by each thread is kept, for the small reads the game makes one after another
uint32_t Disc::ReadCci(uint64_t at, void* out, uint32_t len) const {
    thread_local const Disc* cached_disc = nullptr;
    thread_local uint64_t cached_sector = UINT64_MAX;
    thread_local uint8_t cached[kSector];
    if (at >= size_) return 0;
    len = uint32_t(std::min<uint64_t>(len, size_ - at));
    uint8_t* dst = static_cast<uint8_t*>(out);
    uint32_t done = 0;
    while (done < len) {
        uint64_t pos = at + done, sector = pos / kSector;
        uint32_t in = uint32_t(pos % kSector), n = std::min<uint32_t>(kSector - in, len - done);
        if (in == 0 && n == kSector) {  // a whole sector: straight into the caller's memory
            if (!ReadSector(sector, dst + done)) return done;
        } else {
            if (cached_disc != this || cached_sector != sector) {
                cached_disc = nullptr;
                if (!ReadSector(sector, cached)) return done;
                cached_disc = this;
                cached_sector = sector;
            }
            std::memcpy(dst + done, cached + in, n);
        }
        done += n;
    }
    return done;
}

bool Disc::OpenCci(std::string& error) {
    // <name>.1.cci is followed by <name>.2.cci, ... (split at 4 GB for FAT32 cards)
    std::vector<std::filesystem::path> paths{path_};
    std::string name = path_.string();
    if (EndsWith(name, ".1.cci")) {
        std::string stem = name.substr(0, name.size() - 6);
        for (int i = 2; i < 100; i++) {
            std::filesystem::path next = stem + "." + std::to_string(i) + ".cci";
            std::error_code ec;
            if (!std::filesystem::is_regular_file(next, ec)) break;
            paths.push_back(next);
        }
    }
    uint64_t first = 0;
    for (size_t k = 0; k < paths.size(); k++) {
        Part p;
        p.file = k == 0 ? file_ : OpenRead(paths[k]);
        if (p.file == -1) {
            error = "cannot open " + paths[k].filename().string();
            return false;
        }
        uint8_t h[kCciHeader];
        uint32_t header_size, block;
        uint64_t raw_size, index_at;
        bool ok = ReadFile(p.file, 0, h, kCciHeader) == kCciHeader && std::memcmp(h, "CCIM", 4) == 0;
        if (ok) {
            std::memcpy(&header_size, h + 4, 4);
            std::memcpy(&raw_size, h + 8, 8);
            std::memcpy(&index_at, h + 16, 8);
            std::memcpy(&block, h + 24, 4);
            ok = header_size == kCciHeader && block == kSector && h[28] == 1 && h[29] == 2 && raw_size % kSector == 0 &&
                 raw_size / kSector < (1u << 30);
        }
        if (!ok) {
            if (k) CloseFile(p.file);
            error = "not a CCI image this port reads";
            return false;
        }
        size_t count = size_t(raw_size / kSector) + 1;
        p.index.resize(count);
        uint64_t bytes = uint64_t(count) * 4, got = 0;
        while (got < bytes) {
            uint32_t chunk = uint32_t(std::min<uint64_t>(bytes - got, 1u << 20));
            if (ReadFile(p.file, index_at + got, reinterpret_cast<uint8_t*>(p.index.data()) + got, chunk) != chunk) break;
            got += chunk;
        }
        if (got != bytes) {
            if (k) CloseFile(p.file);
            error = "its index cannot be read";
            return false;
        }
        p.first = first;
        first += count - 1;
        parts_.push_back(std::move(p));
    }
    size_ = first * kSector;
    return true;
}

// each read carries its own position, so threads reading at once do not queue on one handle
uint32_t Disc::ReadFile(intptr_t file, uint64_t at, void* out, uint32_t len) const {
#ifdef _WIN32
    thread_local HANDLE event = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    OVERLAPPED o{};
    o.Offset = DWORD(at);
    o.OffsetHigh = DWORD(at >> 32);
    o.hEvent = event;
    DWORD got = 0;
    if (!::ReadFile(HANDLE(file), out, len, nullptr, &o) && GetLastError() != ERROR_IO_PENDING) return 0;
    if (!GetOverlappedResult(HANDLE(file), &o, &got, TRUE)) return 0;
    return got;
#else
    ssize_t got = pread(int(file), out, len, off_t(at));
    return got > 0 ? uint32_t(got) : 0;
#endif
}

bool Disc::Open(const std::filesystem::path& path, std::string& error) {
    path_ = path;
    file_ = OpenRead(path);
    if (file_ == -1) {
        error = "cannot open the file";
        return false;
    }
    char magic[4] = {};
    if (ReadFile(file_, 0, magic, 4) == 4 && std::memcmp(magic, "CCIM", 4) == 0) {
        if (!OpenCci(error)) return false;
    } else {
#ifdef _WIN32
        LARGE_INTEGER n{};
        size_ = GetFileSizeEx(HANDLE(file_), &n) ? uint64_t(n.QuadPart) : 0;
#else
        off_t n = lseek(int(file_), 0, SEEK_END);
        size_ = n > 0 ? uint64_t(n) : 0;
#endif
    }
    for (uint64_t base : kPartitions) {
        uint8_t volume[kSector];
        if (ReadAt(base + kVolume, volume, kSector) != kSector || std::memcmp(volume, kMagic, kMagicSize) != 0 ||
            std::memcmp(volume + 0x7EC, kMagic, kMagicSize) != 0)
            continue;
        base_ = base;
        uint32_t sector, size;
        std::memcpy(&sector, volume + 0x14, 4);
        std::memcpy(&size, volume + 0x18, 4);
        std::memcpy(&time_, volume + 0x1C, 8);
        root_ = {{}, base + uint64_t(sector) * kSector, size, true, {}};
        if (!ReadDir(root_, 0)) {
            error = "its folders cannot be read";
            return false;
        }
        return true;
    }
    error = "no Xbox disc image";
    return false;
}

bool Disc::ReadDir(Entry& dir, int depth) {
    if (!dir.size) return true;
    if (depth > 32 || dir.size > kMaxTable) return false;
    std::vector<uint8_t> table(dir.size);
    if (ReadAt(dir.offset, table.data(), dir.size) != dir.size) return false;
    std::vector<bool> seen(dir.size / 4 + 1);
    std::vector<uint32_t> todo{0};
    while (!todo.empty()) {
        uint32_t at = todo.back();
        todo.pop_back();
        if (at + kEntryHead > dir.size || seen[at / 4]) continue;
        seen[at / 4] = true;
        uint16_t left, right;
        uint32_t sector, size;
        std::memcpy(&left, &table[at], 2);
        std::memcpy(&right, &table[at + 2], 2);
        if (left == 0xFFFF) continue;
        std::memcpy(&sector, &table[at + 4], 4);
        std::memcpy(&size, &table[at + 8], 4);
        uint8_t attributes = table[at + 0xC], length = table[at + 0xD];
        if (at + kEntryHead + length > dir.size) continue;
        if (left) todo.push_back(uint32_t(left) * 4);
        if (right) todo.push_back(uint32_t(right) * 4);
        dir.children.push_back({std::string(reinterpret_cast<const char*>(&table[at + kEntryHead]), length),
                                base_ + uint64_t(sector) * kSector, size, (attributes & kFolder) != 0, {}});
    }
    std::sort(dir.children.begin(), dir.children.end(),
              [](const Entry& a, const Entry& b) { return Upper(a.name) < Upper(b.name); });
    for (Entry& child : dir.children)
        if (child.dir && !ReadDir(child, depth + 1)) return false;
    return true;
}

const Disc::Entry* Disc::Find(const std::vector<std::string>& parts) const {
    std::vector<const Entry*> path{&root_};
    for (const std::string& part : parts) {
        if (part.empty() || part == ".") continue;
        if (part == "..") {
            if (path.size() > 1) path.pop_back();
            continue;
        }
        const Entry* dir = path.back();
        auto it = std::find_if(dir->children.begin(), dir->children.end(), [&](const Entry& e) { return SameName(e.name, part); });
        if (it == dir->children.end()) return nullptr;
        path.push_back(&*it);
    }
    return path.back();
}

const Disc::Entry* Disc::Find(std::string_view path) const {
    std::vector<std::string> parts;
    size_t s = 0;
    while (s <= path.size()) {
        size_t e = std::min(path.find('\\', s), path.size());
        parts.emplace_back(path.substr(s, e - s));
        s = e + 1;
    }
    return Find(parts);
}

uint32_t Disc::Read(const Entry& file, uint64_t pos, void* out, uint32_t len) const {
    if (file.dir || pos >= file.size) return 0;
    return ReadAt(file.offset + pos, out, uint32_t(std::min<uint64_t>(len, file.size - pos)));
}

bool Disc::Load(std::string_view path, std::vector<uint8_t>& out) const {
    const Entry* e = Find(path);
    if (!e || e->dir) return false;
    out.resize(e->size);
    return Read(*e, 0, out.data(), e->size) == e->size;
}

void MountDisc(std::unique_ptr<Disc> disc) { g_mounted = std::move(disc); }

const Disc* MountedDisc() { return g_mounted.get(); }

}  // namespace kernel
