#include <cstdio>

#include "cpu/x86_ops.h"
#include "kernel/kernel.h"
#include "kernel/memory.h"

X86_EXTERN_FUNC(sub_00037FF0);

namespace {

constexpr uint32_t kArena = 0x00400000, kOptions = kArena, kStack = kArena + 0x1000;
constexpr uint32_t kFlags = 0xB4, kDifficulty = 0xB0, kAutoSave = 1, kHitEffect = 2;

}  // namespace

int main() {
    if (!mem::Init() || !mem::Commit(kArena, 0x2000)) return 1;
    kernel::g_base = mem::Base();
    kernel::W32(kOptions + kFlags, 0);
    kernel::W32(kOptions + kDifficulty, 7);
    X86Context ctx{};
    ctx.esp = kStack;
    kernel::W32(kStack + 4, kOptions);
    sub_00037FF0(ctx, kernel::g_base);
    if (kernel::R32(kOptions + kFlags) != (kAutoSave | kHitEffect)) return 2;
    if (kernel::R32(kOptions + kDifficulty) != 0) return 3;
    std::puts("ok");
    return 0;
}
