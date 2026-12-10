#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <thread>

#include "game/players.h"
#include "kernel/kernel.h"
#include "kernel/memory.h"

namespace {

constexpr uint32_t kPads = 0x002B9810, kPadSize = 0x8C;
constexpr uint32_t kScreen = 0x00300000, kMenu = 0x00300100;

void Screen(uint32_t mode, uint32_t cursor, uint32_t second_pad, uint32_t shown) {
    kernel::W32(kScreen + 0x08, shown);
    kernel::W32(kScreen + 0x14, kMenu);
    kernel::W32(kScreen + 0x54, mode);
    kernel::W32(kScreen + 0x6C, 0);
    kernel::W32(kScreen + 0x74, 1);
    kernel::W32(kMenu + 0x0C, cursor);
    kernel::W32(kPads, 1);
    kernel::W32(kPads + kPadSize, second_pad);
}

bool Press(std::chrono::milliseconds held) {
    game::NoteConfirm(0, false);
    game::NoteConfirm(0, true);
    std::this_thread::sleep_for(held);
    return game::WantsSecondPlayer(kScreen);
}

void Rest() { std::this_thread::sleep_for(game::kQuiet + std::chrono::milliseconds(50)); }

}  // namespace

int main() {
    if (!mem::Init() || !mem::Commit(0x002B9000, 0x1000) || !mem::Commit(kScreen, 0x1000)) return 1;
    kernel::g_base = mem::Base();
    constexpr std::chrono::milliseconds kNow{0};
    Screen(0, 1, 0, 1);
    if (!Press(kNow)) return 2;
    if (game::WantsSecondPlayer(kScreen)) return 3;
    if (Press(kNow)) return 4;
    Rest();
    if (Press(game::kFresh + std::chrono::milliseconds(50))) return 5;
    Screen(0, 0, 0, 1);
    if (Press(kNow)) return 6;
    Screen(0, 1, 7, 1);
    if (Press(kNow)) return 7;
    Screen(0, 1, 0, 0);
    if (Press(kNow)) return 8;
    Screen(1, 0, 0, 1);
    if (!Press(kNow)) return 9;
    Rest();
    game::NoteConfirm(0, false);
    game::NoteConfirm(1, false);
    game::NoteConfirm(1, true);
    if (!game::WantsSecondPlayer(kScreen)) return 22;
    Rest();
    if (game::ShownPlayers(1) != 2 || game::ShownPlayers(3) != 3) return 10;
    Screen(0, 1, 0, 1);
    game::NoteConfirm(0, false);
    game::NoteConfirm(0, true);
    game::OnPlayersScreen(kScreen);
    if (game::ShownPlayers(1) != 1) return 11;
    game::LeavePlayersScreen();
    if (game::ShownPlayers(1) != 2) return 12;
    Rest();
    if (game::SkipReconnectPrompt(0)) return 13;
    if (!game::SkipReconnectPrompt(1) || game::PlayingAlone() != true) return 14;
    setenv("PLAYERS", "2", 1);
    if (!game::SkipReconnectPrompt(1) || game::PlayingAlone() != true) return 15;
    Rest();
    if (!game::SkipReconnectPrompt(1) || game::PlayingAlone()) return 16;
    unsetenv("PLAYERS");
    Screen(0, 0, 0, 1);
    Rest();
    if (!game::SkipReconnectPrompt(1) || !game::PlayingAlone()) return 17;
    game::OnPlayersScreen(kScreen);
    if (game::PlayingAlone()) return 18;
    Rest();
    setenv("PLAYERS_SCREEN_MS", "1200", 1);
    if (!game::SkipReconnectPrompt(1) || !game::PlayingAlone()) return 19;
    const auto again = std::chrono::steady_clock::now();
    if (!game::SkipReconnectPrompt(1) || !game::PlayingAlone()) return 20;
    if (std::chrono::steady_clock::now() - again > std::chrono::milliseconds(500)) return 21;
    unsetenv("PLAYERS_SCREEN_MS");
    std::puts("ok");
    return 0;
}
