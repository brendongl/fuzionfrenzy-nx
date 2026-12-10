#include <chrono>
#include <cstdlib>
#include <string>
#include <thread>

#include "app/app.h"
#include "audio/audio.h"
#include "core/log.h"

namespace app {

std::string SystemLanguage() { return "en"; }

int RequestPlayers(int count) {
    LOGR("players: the game asks for %d", count);
    if (const char* wait = std::getenv("PLAYERS_SCREEN_MS")) std::this_thread::sleep_for(std::chrono::milliseconds(std::atoi(wait)));
    return std::getenv("PLAYERS") ? std::atoi(std::getenv("PLAYERS")) : 1;
}

}  // namespace app

namespace audio {

void StopOutput() {}

}  // namespace audio
