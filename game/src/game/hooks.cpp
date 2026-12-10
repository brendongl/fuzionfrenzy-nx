#include <mutex>

#include "core/log.h"
#include "game/players.h"
#include "xdk/hle.h"
#include "xdk/layout.h"

using namespace kernel;

namespace xapi {
std::mutex& PortsLock();
}

X86_EXTERN_FUNC(__imp__sub_001CDB6D);
X86_FUNC(sub_001CDB6D) {
    const uint32_t record = R32(ctx.esp + 4);
    std::lock_guard<std::mutex> lock(xapi::PortsLock());
    __imp__sub_001CDB6D(ctx, base);
    W32(record + XDK_XPP_Changed, ctx.eax);
    W32(record + XDK_XPP_Previous, 0);
    ctx.eax = 0;
}

X86_EXTERN_FUNC(__imp__sub_00024460);
X86_FUNC(sub_00024460) {
    static constexpr const char* kModes[] = {"start check", "in game", "menu save", "menu load"};
    LOGR("save: %s", kModes[ctx.eax & 3]);
    __imp__sub_00024460(ctx, base);
}

X86_EXTERN_FUNC(__imp__sub_000DF890);
X86_FUNC(sub_000DF890) {
    game::OnPlayersScreen(R32(ctx.esp + 4));
    __imp__sub_000DF890(ctx, base);
    game::LeavePlayersScreen();
}

X86_EXTERN_FUNC(__imp__sub_000DFCE0);
X86_FUNC(sub_000DFCE0) {
    __imp__sub_000DFCE0(ctx, base);
    ctx.eax = game::ShownPlayers(ctx.eax);
}

X86_EXTERN_FUNC(__imp__sub_00037FF0);
X86_FUNC(sub_00037FF0) {
    constexpr uint32_t kFlags = 0xB4, kAutoSave = 1;
    const uint32_t options = R32(ctx.esp + 4);
    __imp__sub_00037FF0(ctx, base);
    W32(options + kFlags, R32(options + kFlags) | kAutoSave);
}

X86_EXTERN_FUNC(__imp__sub_0003B290);
X86_FUNC(sub_0003B290) {
    if (!game::SkipReconnectPrompt(R32(ctx.esp + 4))) return __imp__sub_0003B290(ctx, base);
    ctx.esp += 4;
}
