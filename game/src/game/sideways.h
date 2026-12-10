#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

#include "core/input.h"
#include "gpu/texture.h"

namespace game {

struct SidewaysPicture {
    uint32_t width, height, key;
    uint8_t sides;
    const uint8_t* runs;
    uint32_t run_bytes;
    const uint32_t* palette;
};

constexpr int kSteadyPolls = 20;

uint32_t HistogramKey(const uint8_t* indices, size_t count);
const SidewaysPicture* FindPicture(const SidewaysPicture* table, size_t count, uint32_t width, uint32_t height, uint32_t key,
                                   uint32_t variant);
bool SwapsPrompt(const gpu::TextureDesc& d);
bool SwapPrompt(const gpu::TextureDesc& d, const uint8_t* guest, std::vector<uint8_t>& bgra);
void OnPad(int port, input::Pad& pad);

}  // namespace game
