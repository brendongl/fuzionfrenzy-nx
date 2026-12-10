#include "game/prompts.h"

#include <algorithm>
#include <cstring>
#include <iterator>
#include <string>

#include "app/app.h"
#include "core/log.h"
#include "game/sideways.h"
#include "gpu/texture.h"
#include "kernel/kernel.h"
#include "kernel/read_patch.h"
#include "prompts_data.h"

namespace game {

namespace {

constexpr const char* kOtherPictures[] = {"de", "es", "fr", "it"};

bool English() {
    std::string code = app::Get().language;
    if (code.empty() || code == "auto") code = app::SystemLanguage();
    return std::none_of(std::begin(kOtherPictures), std::end(kOtherPictures), [&](const char* other) { return code == other; });
}

constexpr size_t kMoves = std::size(kLayout);

const LayoutMove* Table(uint32_t variant) { return variant ? kLayoutSideways[variant - 1] : kLayout; }

bool InMemory(const LayoutMove* table, bool now) {
    return std::all_of(table, table + kMoves, [&](const LayoutMove& move) {
        return std::memcmp(kernel::g_base + move.address, now ? move.now : move.was, sizeof(move.now)) == 0;
    });
}

bool Known() {
    return InMemory(kLayout, false) || InMemory(kLayout, true) || InMemory(kLayoutSideways[0], true) || InMemory(kLayoutSideways[1], true);
}

}  // namespace

void InstallPrompts() {
    kernel::SetReadPatches(kPrompts, std::size(kPrompts));
    gpu::SetTextureSwap(SwapPrompt, SwapsPrompt);
}

void SetLayout(uint32_t variant) {
    if (!English()) return;
    if (!Known()) {
        LOGW("prompts: the controller screen layout is not the expected one, left as it is");
        return;
    }
    const LayoutMove* table = Table(variant);
    for (size_t i = 0; i < kMoves; i++) std::memcpy(kernel::g_base + table[i].address, table[i].now, sizeof(table[i].now));
}

void MoveLayout() { SetLayout(gpu::TextureVariant()); }

}  // namespace game
