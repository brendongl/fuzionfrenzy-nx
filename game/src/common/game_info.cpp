#include "app/app.h"
#include "game/prompts.h"
#include "game/sideways.h"

const app::GameInfo app::kGame = {
    .title = L"Teenage Mutant Ninja Turtles",
    .short_title = L"TMNT",
    .name = L"TMNT",
    .log = "tmnt",
    .settings = "settings.toml",
    .splash = L"splash",
    .missing = L"Put the game files in game/assets: default.xbe with its folders beside it.",
    .images = {{"default.xbe", "tmnt"}},
    .options = {},
    .load = nullptr,
    .save = nullptr,
    .init = game::InstallPrompts,
    .loaded = game::MoveLayout,
    .window = nullptr,
    .message = nullptr,
    .ui = nullptr,
    .pad = game::OnPad,
    .rumble = nullptr,
};
