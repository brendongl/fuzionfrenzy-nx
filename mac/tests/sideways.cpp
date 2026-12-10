#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <vector>

#include "core/input.h"
#include "game/prompts.h"
#include "game/sideways.h"
#include "gpu/texture.h"
#include "kernel/kernel.h"
#include "kernel/memory.h"
#include "prompts_data.h"

namespace {

input::Pad Pad(bool connected, uint8_t sideways) {
    input::Pad pad;
    pad.connected = connected;
    pad.sideways = sideways;
    return pad;
}

void Poll(int port, input::Pad pad, int times) {
    for (int i = 0; i < times; i++) game::OnPad(port, pad);
}

bool Grip() {
    gpu::SetTextureVariant(0);
    Poll(0, Pad(true, 1), game::kSteadyPolls - 1);
    if (gpu::TextureVariant() != 0) return false;
    Poll(0, Pad(true, 1), 1);
    if (gpu::TextureVariant() != 1) return false;
    Poll(0, Pad(false, 0), 5);
    Poll(0, Pad(true, 0), 5);
    Poll(0, Pad(true, 1), 1);
    if (gpu::TextureVariant() != 1) return false;
    Poll(0, Pad(true, 2), game::kSteadyPolls);
    if (gpu::TextureVariant() != 2) return false;
    Poll(1, Pad(true, 1), 2 * game::kSteadyPolls);
    if (gpu::TextureVariant() != 2) return false;
    Poll(0, Pad(true, 0), game::kSteadyPolls);
    return gpu::TextureVariant() == 0;
}

bool Dpad() {
    input::Pad side = Pad(true, 1), pair = Pad(true, 0);
    side.lx = -30000;
    side.ly = 30000;
    pair.lx = -30000;
    game::OnPad(1, side);
    game::OnPad(1, pair);
    return side.buttons == (1 | 4) && pair.buttons == 0;
}

bool Pictures() {
    const uint8_t texture[16] = {0, 1, 1, 2, 0, 1, 1, 2, 0, 1, 1, 2, 0, 1, 1, 2};
    const uint32_t key = game::HistogramKey(texture, sizeof texture);
    if (key != 0x418610CDu) return false;
    const uint8_t runs[2] = {16, 0};
    const uint32_t palette[1] = {0xFF102030u};
    const game::SidewaysPicture table[] = {{4, 4, key, 1, runs, 2, palette}, {4, 4, key, 2, runs, 2, palette}};
    if (game::FindPicture(table, 2, 4, 4, key, 1) != &table[0]) return false;
    if (game::FindPicture(table, 2, 4, 4, key, 2) != &table[1]) return false;
    if (game::FindPicture(table, 2, 4, 4, key ^ 1, 1) || game::FindPicture(table, 2, 8, 4, key, 1)) return false;
    return !game::FindPicture(table, 2, 4, 4, key, 0);
}

bool Swap() {
    gpu::TextureDesc d;
    d.format = 0x0B;
    d.width = d.height = 4;
    std::vector<uint8_t> bgra, other(16, 3);
    gpu::SetTextureVariant(1);
    return !game::SwapPrompt(d, other.data(), bgra) && bgra.empty();
}

std::vector<uint8_t> File(const char* path) {
    std::ifstream in(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

bool Holds(const game::LayoutMove* table, bool now) {
    for (size_t i = 0; i < std::size(game::kLayout); i++)
        if (std::memcmp(kernel::g_base + table[i].address, now ? table[i].now : table[i].was, sizeof(table[i].now))) return false;
    return true;
}

bool Layout() {
    if (!mem::Init() || !mem::Commit(0x00202000, 0x1000)) return false;
    kernel::g_base = mem::Base();
    for (const game::LayoutMove& move : game::kLayout) std::memcpy(kernel::g_base + move.address, move.was, sizeof(move.was));
    game::SetLayout(1);
    if (!Holds(game::kLayoutSideways[0], true)) return false;
    game::SetLayout(2);
    if (!Holds(game::kLayoutSideways[1], true)) return false;
    game::SetLayout(0);
    if (!Holds(game::kLayout, true)) return false;
    kernel::W32(game::kLayout[0].address, 12345);
    game::SetLayout(1);
    return kernel::R32(game::kLayout[0].address) == 12345 && kernel::R32(game::kLayout[1].address) == uint32_t(game::kLayout[1].now[0]);
}

}  // namespace

bool RealPicture(const char* letters_path, const char* expected_path) {
    const std::vector<uint8_t> letters = File(letters_path), expected = File(expected_path);
    gpu::TextureDesc d;
    d.format = 0x0B;
    d.width = d.height = 16;
    std::vector<uint8_t> bgra;
    gpu::SetTextureVariant(1);
    return letters.size() == 256 && game::SwapPrompt(d, letters.data(), bgra) && bgra == expected;
}

int main(int argc, char** argv) {
    if (argc == 3) {
        if (!RealPicture(argv[1], argv[2])) return 6;
        std::puts("ok");
        return 0;
    }
    if (!Layout()) return 4;
    if (!Grip()) return 1;
    if (!Dpad()) return 5;
    if (!Pictures()) return 2;
    if (!Swap()) return 3;
    std::puts("ok");
    return 0;
}
