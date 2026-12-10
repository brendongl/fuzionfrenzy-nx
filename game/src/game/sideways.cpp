#include "game/sideways.h"

#include <algorithm>
#include <cstring>
#include <iterator>
#include <mutex>

#include "core/log.h"
#include "game/players.h"
#include "game/prompts.h"
#include "sideways_data.h"

namespace game {

namespace {

constexpr uint32_t kP8 = 0x0B;
constexpr const char* kGrips[] = {"letters", "left", "right"};
constexpr int kStickDpad = 16000;
constexpr uint16_t kUp = 1, kDown = 2, kLeft = 4, kRight = 8;

bool OurSize(uint32_t width, uint32_t height) {
    return std::any_of(std::begin(kSideways), std::end(kSideways),
                       [&](const SidewaysPicture& picture) { return picture.width == width && picture.height == height; });
}

void StickToDpad(input::Pad& pad) {
    if (pad.ly > kStickDpad) pad.buttons |= kUp;
    if (pad.ly < -kStickDpad) pad.buttons |= kDown;
    if (pad.lx < -kStickDpad) pad.buttons |= kLeft;
    if (pad.lx > kStickDpad) pad.buttons |= kRight;
}

}  // namespace

uint32_t HistogramKey(const uint8_t* indices, size_t count) {
    uint32_t counts[256] = {};
    for (size_t i = 0; i < count; i++) counts[indices[i]]++;
    uint32_t hash = 2166136261u;
    for (uint32_t value : counts)
        for (int shift = 0; shift < 32; shift += 8) hash = (hash ^ ((value >> shift) & 0xFF)) * 16777619u;
    return hash;
}

const SidewaysPicture* FindPicture(const SidewaysPicture* table, size_t count, uint32_t width, uint32_t height, uint32_t key,
                                   uint32_t variant) {
    for (size_t i = 0; i < count; i++)
        if (table[i].width == width && table[i].height == height && table[i].key == key && (table[i].sides & variant))
            return &table[i];
    return nullptr;
}

bool SwapsPrompt(const gpu::TextureDesc& d) { return d.format == kP8 && OurSize(d.width, d.height); }

bool SwapPrompt(const gpu::TextureDesc& d, const uint8_t* guest, std::vector<uint8_t>& bgra) {
    const uint32_t variant = gpu::TextureVariant();
    if (!variant || !SwapsPrompt(d)) return false;
    const uint32_t key = HistogramKey(guest, size_t(d.width) * d.height);
    const SidewaysPicture* picture = FindPicture(kSideways, std::size(kSideways), d.width, d.height, key, variant);
    if (!picture) {
        LOG_FIRSTR(32, "sideways: texture %ux%u format %02X key %08X is not ours", d.width, d.height, d.format, key);
        return false;
    }
    bgra.resize(size_t(d.width) * d.height * 4);
    uint8_t* out = bgra.data();
    for (uint32_t at = 0; at < picture->run_bytes; at += 2)
        for (uint8_t left = picture->runs[at]; left; left--, out += 4) std::memcpy(out, &picture->palette[picture->runs[at + 1]], 4);
    return true;
}

void OnPad(int port, input::Pad& pad) {
    static std::mutex lock;
    static uint8_t grip = 0;
    static int steady = 0;
    if (pad.sideways) StickToDpad(pad);
    if (!pad.connected) return;
    NoteConfirm(port, pad.analog[0] != 0);
    if (port != 0) return;
    std::lock_guard guard(lock);
    if (pad.sideways != grip) {
        grip = pad.sideways;
        steady = 0;
    }
    if (++steady < kSteadyPolls || gpu::TextureVariant() == grip) return;
    gpu::SetTextureVariant(grip);
    SetLayout(grip);
    LOGR("sideways: prompts for %s", kGrips[grip]);
}

}  // namespace game
