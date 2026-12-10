#include <cstdio>
#include <cstring>
#include <vector>

#include "gpu/texture.h"

namespace {

constexpr uint32_t kSide = 4, kTexels = kSide * kSide;
constexpr uint8_t kOurs = 7, kOther = 9;
constexpr uint8_t kSwapped = 0x42;

bool Swap(const gpu::TextureDesc& d, const uint8_t* guest, std::vector<uint8_t>& bgra) {
    if (gpu::TextureVariant() != 1 || guest[0] != kOurs) return false;
    bgra.assign(size_t(d.width) * d.height * 4, kSwapped);
    return true;
}

std::vector<uint8_t> Decode(uint8_t index) {
    gpu::TextureDesc d;
    d.format = 0x0B;
    d.width = d.height = kSide;
    std::vector<uint8_t> guest(kTexels, index);
    uint32_t palette[256];
    for (uint32_t i = 0; i < 256; i++) palette[i] = 0xFF000000u | i;
    std::vector<uint8_t> out;
    uint32_t pitch = 0;
    gpu::DecodeLevel(d, 0, 0, guest.data(), palette, out, pitch);
    if (pitch != kSide * 4 || out.size() != kTexels * 4) out.clear();
    return out;
}

bool OnlyOurs(const gpu::TextureDesc& d) { return d.width == kSide; }

bool Keys() {
    gpu::TextureDesc ours, other;
    ours.width = ours.height = kSide;
    other.width = other.height = 2 * kSide;
    gpu::SetTextureVariant(0);
    const uint64_t letters = gpu::TextureVariantKey(ours);
    gpu::SetTextureVariant(1);
    return gpu::TextureVariantKey(other) == 0 && gpu::TextureVariantKey(ours) != letters;
}

bool Swapped(const std::vector<uint8_t>& out) { return out == std::vector<uint8_t>(kTexels * 4, kSwapped); }

bool FromPalette(const std::vector<uint8_t>& out, uint8_t index) {
    return out.size() == kTexels * 4 && out[0] == index && out[3] == 0xFF;
}

}  // namespace

int main() {
    if (!FromPalette(Decode(kOurs), kOurs)) return 1;
    gpu::SetTextureSwap(Swap, OnlyOurs);
    gpu::SetTextureVariant(0);
    if (!FromPalette(Decode(kOurs), kOurs)) return 2;
    gpu::SetTextureVariant(1);
    if (gpu::TextureVariant() != 1) return 3;
    if (!Swapped(Decode(kOurs))) return 4;
    if (!FromPalette(Decode(kOther), kOther)) return 5;
    if (!Keys()) return 6;
    std::puts("ok");
    return 0;
}
