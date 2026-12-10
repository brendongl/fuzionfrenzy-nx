#include "game/players.h"

#include <algorithm>
#include <atomic>
#include <chrono>

#include "app/app.h"
#include "kernel/kernel.h"

namespace game {

namespace {

constexpr uint32_t kPads = 0x002B9810, kPadSize = 0x8C, kPorts = 4;
constexpr uint32_t kShown = 0x08, kMenu = 0x14, kMode = 0x54, kClosing = 0x6C, kReady = 0x74, kCursor = 0x0C;

using Clock = std::chrono::steady_clock;

constexpr int kPadPorts = 4;

std::atomic<int64_t> g_pressed{0};
std::atomic<bool> g_down[kPadPorts] = {};
Clock::time_point g_quiet_until{};
bool g_honest = false;
Clock::time_point g_rejoined_until{};
Clock::time_point g_last_drop{};
bool g_alone = false;

int64_t Ticks(Clock::time_point at) { return at.time_since_epoch().count(); }

uint32_t Connected() {
    uint32_t count = 0;
    for (uint32_t port = 0; port < kPorts; port++) count += kernel::R32(kPads + port * kPadSize) != 0;
    return count;
}

bool Active(uint32_t screen) {
    return !kernel::R32(screen + kClosing) && kernel::R32(screen + kShown) && kernel::R32(screen + kReady);
}

bool FreshPress(Clock::time_point now) {
    const int64_t pressed = g_pressed.exchange(0);
    return pressed && now - Clock::time_point(Clock::duration(pressed)) <= kFresh;
}

}  // namespace

void NoteConfirm(int port, bool down) {
    const bool was = g_down[port].exchange(down);
    if (down && !was) g_pressed = Ticks(Clock::now());
}

bool WantsSecondPlayer(uint32_t screen) {
    const Clock::time_point now = Clock::now();
    if (!Active(screen) || !FreshPress(now) || now < g_quiet_until || Connected() >= 2) return false;
    if (kernel::R32(kernel::R32(screen + kMenu) + kCursor) != (kernel::R32(screen + kMode) ? 0u : 1u)) return false;
    g_quiet_until = now + kQuiet;
    return true;
}

void OnPlayersScreen(uint32_t screen) {
    if (Active(screen)) g_alone = false;
    if (WantsSecondPlayer(screen)) g_honest = app::RequestPlayers(2) < 2;
}

void LeavePlayersScreen() { g_honest = false; }

uint32_t ShownPlayers(uint32_t connected) { return g_honest ? connected : std::max(connected, 2u); }

bool SkipReconnectPrompt(uint32_t player) {
    if (!player) return false;
    const Clock::time_point now = Clock::now();
    if (now - g_last_drop > kDropGap) g_alone = false;
    g_last_drop = now;
    if (g_alone || now < g_rejoined_until) return true;
    g_alone = app::RequestPlayers(1) <= int(player);
    g_last_drop = Clock::now();
    if (!g_alone) g_rejoined_until = g_last_drop + kQuiet;
    return true;
}

bool PlayingAlone() { return g_alone; }

}  // namespace game
