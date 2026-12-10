#pragma once

#include <cstddef>
#include <cstdint>
#include <functional>
#include <string>

namespace kernel {

struct ReadPatch {
    const char* file;
    uint64_t offset;
    uint32_t size;
    uint32_t original_fnv;
    const uint8_t* bytes;
};

void SetReadPatches(const ReadPatch* patches, size_t count);
void ApplyReadPatches(const std::string& path, uint64_t pos, uint32_t length,
                      const std::function<uint8_t*(uint32_t)>& at);

}  // namespace kernel
