#pragma once

#include <chrono>
#include <cstdint>

namespace game {

inline constexpr std::chrono::milliseconds kFresh{150};
inline constexpr std::chrono::milliseconds kQuiet{1500};
inline constexpr std::chrono::milliseconds kDropGap{1000};

void NoteConfirm(int port, bool down);
bool WantsSecondPlayer(uint32_t screen);
void OnPlayersScreen(uint32_t screen);
void LeavePlayersScreen();
uint32_t ShownPlayers(uint32_t connected);
bool SkipReconnectPrompt(uint32_t player);
bool PlayingAlone();

}  // namespace game
