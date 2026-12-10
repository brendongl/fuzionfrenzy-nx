#include <cstdio>
#include <cstring>
#include <vector>

#include "kernel/read_patch.h"

namespace {

constexpr uint32_t kPage = 0x1000;
const uint8_t kOriginal[4] = {1, 2, 3, 4};
const uint8_t kOurs[4] = {9, 8, 7, 6};
const uint8_t kOther[4] = {5, 5, 5, 5};

uint32_t Fnv(const uint8_t* bytes, size_t size) {
    uint32_t hash = 2166136261u;
    for (size_t i = 0; i < size; i++) hash = (hash ^ bytes[i]) * 16777619u;
    return hash;
}

std::vector<uint8_t> Read(const char* path, uint64_t pos, uint32_t length, uint64_t at, const uint8_t* content) {
    std::vector<uint8_t> buffer(length, 0xEE);
    std::memcpy(buffer.data() + (at - pos), content, 4);
    kernel::ApplyReadPatches(path, pos, length, [&](uint32_t i) { return buffer.data() + i; });
    return buffer;
}

bool Holds(const std::vector<uint8_t>& buffer, size_t at, const uint8_t* bytes) {
    return !std::memcmp(buffer.data() + at, bytes, 4) && buffer[at - 1] == 0xEE && buffer[at + 4] == 0xEE;
}

bool PagesArePatched() {
    std::vector<uint8_t> first(kPage, 0xEE), second(kPage, 0xEE);
    std::memcpy(first.data() + kPage - 2, kOriginal, 2);
    std::memcpy(second.data(), kOriginal + 2, 2);
    kernel::ApplyReadPatches("D:\\TMNTE.DAT", 0x5000 - (kPage - 2), 2 * kPage,
                             [&](uint32_t i) { return (i < kPage ? first.data() : second.data()) + i % kPage; });
    return !std::memcmp(first.data() + kPage - 2, kOurs, 2) && !std::memcmp(second.data(), kOurs + 2, 2) &&
           first[kPage - 3] == 0xEE && second[2] == 0xEE;
}

bool PartialReadChanges() {
    std::vector<uint8_t> buffer(0x200, 0xEE);
    kernel::ApplyReadPatches("D:\\TMNTE.DAT", 0x5002, 0x200, [&](uint32_t i) { return buffer.data() + i; });
    return buffer != std::vector<uint8_t>(0x200, 0xEE);
}

}  // namespace

int main() {
    const kernel::ReadPatch patch = {"TMNTE.DAT", 0x5000, 4, Fnv(kOriginal, 4), kOurs};
    kernel::SetReadPatches(&patch, 1);
    if (!Holds(Read("D:\\TMNTE.DAT", 0x4F80, 0x200, 0x5000, kOriginal), 0x80, kOurs)) return 1;
    if (!PagesArePatched()) return 2;
    if (PartialReadChanges()) return 3;
    if (!Holds(Read("D:\\TMNTE.DAT", 0x4F80, 0x200, 0x5000, kOther), 0x80, kOther)) return 4;
    if (!Holds(Read("D:\\TMNTF.DAT", 0x4F80, 0x200, 0x5000, kOriginal), 0x80, kOriginal)) return 5;
    if (!Holds(Read("\\Device\\CdRom0\\tmnte.dat", 0x4F80, 0x200, 0x5000, kOriginal), 0x80, kOurs)) return 6;
    std::puts("ok");
    return 0;
}
