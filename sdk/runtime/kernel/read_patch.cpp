#include "kernel/read_patch.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <string_view>
#include <vector>

#include "core/log.h"

namespace kernel {

namespace {

const ReadPatch* g_patches = nullptr;
size_t g_count = 0;
std::vector<std::atomic<bool>> g_refused;

bool SameFile(std::string_view path, std::string_view file) {
    const std::string_view name = path.substr(path.find_last_of("\\/") + 1);
    return std::equal(name.begin(), name.end(), file.begin(), file.end(),
                      [](unsigned char a, unsigned char b) { return std::tolower(a) == std::tolower(b); });
}

bool Covers(const ReadPatch& patch, uint64_t pos, uint32_t length) {
    return pos <= patch.offset && patch.offset + patch.size <= pos + length;
}

uint32_t Fnv(const ReadPatch& patch, uint32_t start, const std::function<uint8_t*(uint32_t)>& at) {
    uint32_t hash = 2166136261u;
    for (uint32_t i = 0; i < patch.size; i++) hash = (hash ^ *at(start + i)) * 16777619u;
    return hash;
}

void Refuse(size_t index) {
    if (g_refused[index].exchange(true)) return;
    LOGW("read patch %zu: %s at %llX holds other bytes, left as read", index, g_patches[index].file,
         (unsigned long long)g_patches[index].offset);
}

}  // namespace

void SetReadPatches(const ReadPatch* patches, size_t count) {
    g_patches = patches;
    g_count = count;
    g_refused = std::vector<std::atomic<bool>>(count);
}

void ApplyReadPatches(const std::string& path, uint64_t pos, uint32_t length,
                      const std::function<uint8_t*(uint32_t)>& at) {
    for (size_t index = 0; index < g_count; index++) {
        const ReadPatch& patch = g_patches[index];
        if (!SameFile(path, patch.file) || !Covers(patch, pos, length)) continue;
        const uint32_t start = uint32_t(patch.offset - pos);
        if (Fnv(patch, start, at) != patch.original_fnv) {
            Refuse(index);
            continue;
        }
        for (uint32_t i = 0; i < patch.size; i++) *at(start + i) = patch.bytes[i];
    }
}

}  // namespace kernel
