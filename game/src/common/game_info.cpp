#include "app/app.h"

const app::GameInfo app::kGame = {
    .title = L"Fuzion Frenzy",
    .short_title = L"Fuzion Frenzy",
    .name = L"FuzionFrenzy",
    .log = "fuzion",
    .settings = "settings.toml",
    .splash = L"splash",
    .missing = L"Put the game files in game/assets: default.xbe with its folders beside it.",
    .images = {{"default.xbe", "fuzionfrenzy"}},
    .options = {},
    .load = nullptr,
    .save = nullptr,
    .init = nullptr,
    .loaded = nullptr,
    .window = nullptr,
    .message = nullptr,
    .ui = nullptr,
    .pad = nullptr,
    .rumble = nullptr,
};
