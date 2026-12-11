// The Switch host: the applet's loop, the settings and folders under sdmc:/switch/tmnt, the screen size; the game is
// described by app::kGame (game/src/common/game_info.cpp). BLACK-NX-PORT's switch/main.cpp with MVP's settings
// (xbox_720p) and title mode check.
#include <switch.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <exception>
#include <ctime>
#include <fstream>
#include <mutex>
#include <sstream>
#include <string>
#include <system_error>
#include <thread>

#include <imgui.h>
#include <toml++/toml.hpp>

#include "app/app.h"
#include "build_info.h"
#include "build_stamp.h"
#include "core/input.h"
#include "core/log.h"
#include "gpu/backend.h"
#include "kernel/waitmon.h"
#include "host.h"
#include "image_symbols.h"
#include "kernel/kernel.h"
#include "menu.h"

// Shadow-nx: guest loads acquire and stores release when on (x86_ops.h, XBE_TSO); live, also from the port menu
bool x86_g_tso = false;

// libnx's argv (runtime/argv.c), not in its headers
extern "C" {
extern int __system_argc;
extern char** __system_argv;
}

namespace {

constexpr const char* kDir = "sdmc:/switch/fuzionfrenzy";

std::atomic<uint32_t> g_surface_epoch{0};
AppletOperationMode g_op_mode = AppletOperationMode_Handheld;  // the console's real mode
std::atomic<bool> g_docked{false};  // the mode the output follows: the real one, or ReverseNX-RT's when picked
bool g_saltynx = true;              // the saltynx setting

app::Mode ScreenMode() {
    return g_docked ? app::Mode{1920, 1080} : app::Mode{1280, 720};
}

}  // namespace

namespace input {
void ShowControllers(int min_players);  // input.cpp
int ConnectedPads();                    // input.cpp
}

namespace host {

void* Window() { return nwindowGetDefault(); }
bool Foreground() { return true; }
uint32_t SurfaceEpoch() { return g_surface_epoch; }

void WindowPixels(int& w, int& h) {
    app::Mode m = ScreenMode();
    w = int(m.width);
    h = int(m.height);
}

}  // namespace host

namespace {
// buttons_by_letter in the settings file: true (default) maps the face buttons by their letter, false by position
bool g_buttons_by_name = true;
// renderer in the settings file: "deko3d" (the console's own API, the default) or "vulkan" (NVK)
std::string g_renderer = "deko3d";
// deko3d_cached_upload: the upload ring CPU cached and cleaned before each submit, instead of uncached
bool g_dk_cached_upload = true;
// texture_check_frames: a texture nobody locked is hashed whole once in this many frames, sampled in the others
uint32_t g_texture_check_frames = 8;
// profile: the sampling profiler (profiler.cpp) writes logs/prof.bin
bool g_profile = false;
// core_layout: the title thread alone on core 0, the render thread on core 1, the rest on 2 (cores.cpp)
bool g_core_layout = false;
bool g_guest_one_core = true;  // Shadow-nx: guest threads on one core (cores.cpp), as on the Xbox; the game needs it
bool g_guest_one_core_next = true;  // what the menu set, saved, in force from the next start
// frame_pacing: "vsync" (default) lets the screen pace the game when vsync is on and the cap is the refresh rate;
// "timer" also sleeps the title thread to its own 60 Hz grid, as before
std::string g_frame_pacing = "vsync";
// smaa: deko3d's anti-aliasing pass over each frame (off by default: about 4.7 ms of GPU at 960x720)
bool g_smaa = false;
}  // namespace

namespace host {
bool ButtonsByName() { return g_buttons_by_name; }
void SetButtonsByName(bool on) { g_buttons_by_name = on; }  // the port menu
void SetSmaa(bool on) { g_smaa = on; }                      // the port menu
bool UseDeko3d() { return g_renderer == "deko3d"; }
bool DekoCachedUpload() { return g_dk_cached_upload; }
uint32_t TextureCheckFrames() { return g_texture_check_frames; }
bool Smaa() { return g_smaa; }
bool CoreLayout() { return g_core_layout; }
bool GuestOneCore() { return g_guest_one_core; }
void SetGuestOneCore(bool on) { g_guest_one_core_next = on; }
bool GuestOneCoreNext() { return g_guest_one_core_next; }
}  // namespace host

namespace app {

namespace {

std::filesystem::path File() { return ExeDir() / kGame.settings; }

toml::table Table() {
    const Settings& s = Get();
    // display_mode, width and height mean nothing on the Switch: the screen's size is the output
    toml::table t{{"render_percent", int64_t(s.render_percent)},
                  {"fps_cap", int64_t(s.fps_cap)},
                  {"vsync", s.vsync},
                  {"xbox_720p", s.xbox_720p},
                  {"language", s.language},
                  {"anisotropic_filtering", int64_t(s.aniso)},
                  {"buttons_by_letter", g_buttons_by_name},
                  {"renderer", g_renderer},
                  {"smaa", g_smaa},
                  {"frame_pacing", g_frame_pacing},
                  {"deko3d_cached_upload", g_dk_cached_upload},
                  {"texture_check_frames", int64_t(g_texture_check_frames)},
                  {"state_tracking", gpu::g_track_state},
                  {"render_spin_us", int64_t(gpu::g_render_spin_us.load())},
                  {"draw_copy", gpu::g_draw_copy.load()},
                  {"ff_batch", gpu::g_ff_batch},
                  {"saltynx", g_saltynx},
                  {"profile", g_profile},
                  {"wait_monitor", kernel::waitmon::g_on},
                  {"trace_threads", kernel::g_trace},
                  {"self_test", kernel::g_self_test},
                  {"screenshot_button", gpu::g_screenshot_button},
                  {"x86_memory_order", x86_g_tso},
                  {"core_layout", g_core_layout},
                  {"guest_one_core", g_guest_one_core_next},
                  {"reuse_constants", gpu::g_reuse_constants.load()},
                  {"cpu_mhz", int64_t(host::ClockWanted("cpu"))},
                  {"gpu_mhz", int64_t(host::ClockWanted("gpu"))},
                  {"mem_mhz", int64_t(host::ClockWanted("mem"))}};
    for (const Option& o : kGame.options) {
        if (o.flag) t.insert(o.key, *o.flag);
        else t.insert(o.key, int64_t(*o.value));
    }
    if (kGame.save) kGame.save(&t);
    return t;
}

}  // namespace

// the Switch starts at the console's own pace: 30 frames a second, vsync on, the frame at the screen's height
Settings DefaultSettings() {
    Settings s;
    s.render_percent = 100;
    s.fps_cap = 60;
    s.vsync = true;
    s.xbox_720p = false;  // stock 480 Xbox until 720p is tried on this title
    s.aniso = 2;  // the ground and walls seen at an angle stay sharp further away; almost free on the GPU
    // the vertices read by the render thread from the title's memory, not copied as each draw is made: 2.1 ms a frame
    // less of the title thread on stage 4's jet side (console test 19, looked right)
    // sheroes-nx: copied after all. Sonic Heroes' particles (RenderWare's PTank: quad lists from one shared dynamic
    // vertex buffer, 0x2C5796) are overwritten before the render thread draws them, and read later they were
    // garbage: the sea spray drawn as lines across the screen (Switch, 2026-11-13; the draw census found NaN and
    // 1e38 positions in those draws only, and the PC, which copies, never showed it). The title thread has room
    // for the copy: under 1 ms a frame in the stage
    gpu::g_draw_copy = true;
    gpu::g_track_state = true;  // the render thread compares only the render states and constants written
    gpu::g_reuse_constants = true;  // a draw with the previous draw's constants reuses their upload
    kernel::waitmon::g_on = false;  // Shadow-nx: switch-test4's wait monitor, off in 0.5.0 (setting wait_monitor)
    return s;
}

Settings& Get() {
    static Settings s = DefaultSettings();
    return s;
}

void Load() {
    Settings& s = Get();
    host::SetPerformanceClocks(true);  // fuzionfrenzy-nx: the default; settings.toml's cpu/gpu/mem_mhz = 0 turn it off
    toml::table t;
    try {
        t = toml::parse_file(File().string());
    } catch (...) {
        return;
    }
    s.render_percent = t["render_percent"].value_or(s.render_percent);
    s.fps_cap = t["fps_cap"].value_or(s.fps_cap);
    s.vsync = t["vsync"].value_or(s.vsync);
    s.xbox_720p = t["xbox_720p"].value_or(s.xbox_720p);
    s.language = t["language"].value_or(s.language);
    s.aniso = t["anisotropic_filtering"].value_or(s.aniso);
    g_buttons_by_name = t["buttons_by_letter"].value_or(g_buttons_by_name);
    g_renderer = t["renderer"].value_or(g_renderer);
    if (g_renderer != "vulkan") g_renderer = "deko3d";
    g_dk_cached_upload = t["deko3d_cached_upload"].value_or(g_dk_cached_upload);
    g_smaa = t["smaa"].value_or(g_smaa);
    g_frame_pacing = t["frame_pacing"].value_or(g_frame_pacing);
    if (g_frame_pacing != "timer") g_frame_pacing = "vsync";
    gpu::g_track_state = t["state_tracking"].value_or(gpu::g_track_state);
    g_texture_check_frames = std::clamp<uint32_t>(t["texture_check_frames"].value_or(g_texture_check_frames), 1, 60);
    gpu::g_render_spin_us = std::min<uint32_t>(t["render_spin_us"].value_or(gpu::g_render_spin_us.load()), 2000);
    gpu::g_draw_copy = t["draw_copy"].value_or(gpu::g_draw_copy.load());
    gpu::g_ff_batch = t["ff_batch"].value_or(gpu::g_ff_batch);
    g_saltynx = t["saltynx"].value_or(g_saltynx);
    g_profile = t["profile"].value_or(g_profile);
    kernel::waitmon::g_on = t["wait_monitor"].value_or(kernel::waitmon::g_on);
    kernel::g_trace = t["trace_threads"].value_or(kernel::g_trace);
    kernel::g_self_test = t["self_test"].value_or(kernel::g_self_test);
    gpu::g_screenshot_button = t["screenshot_button"].value_or(gpu::g_screenshot_button);
    x86_g_tso = t["x86_memory_order"].value_or(x86_g_tso);
    g_core_layout = t["core_layout"].value_or(g_core_layout);
    g_guest_one_core = g_guest_one_core_next = t["guest_one_core"].value_or(g_guest_one_core);
    gpu::g_reuse_constants = t["reuse_constants"].value_or(gpu::g_reuse_constants.load());
    for (const char* c : {"cpu", "gpu", "mem"})
        host::SetClockWanted(c, t[std::string(c) + "_mhz"].value_or(host::ClockWanted(c)));
    for (const Option& o : kGame.options) {
        if (o.flag) *o.flag = t[o.key].value_or(*o.flag);
        else *o.value = t[o.key].value_or(*o.value);
    }
    if (kGame.load) kGame.load(&t);
}

void Save() {
    std::ofstream f(File());
    f << Table() << "\n";
}

void LogSettings() {
    std::ostringstream text;
    text << Table();
    std::istringstream lines(text.str());
    LOGR("Settings:");
    for (std::string line; std::getline(lines, line);)
        if (!line.empty()) LOGR("  %s", line.c_str());
}

void LogSystem() {
    std::time_t now = std::time(nullptr);
    char date[32] = {};
    std::strftime(date, sizeof(date), "%Y-%m-%d %H:%M:%S", std::localtime(&now));
    LOGR("%ls (%s), %s, build %s (%s), Switch", kGame.title, IMAGE_XBE, date, SHADOW_NX_BUILD, SHADOW_NX_STAMP);
    LOGR("Path: %s", ExeDir().c_str());
    u64 total = 0, used = 0;
    svcGetInfo(&total, InfoType_TotalMemorySize, CUR_PROCESS_HANDLE, 0);
    svcGetInfo(&used, InfoType_UsedMemorySize, CUR_PROCESS_HANDLE, 0);
    LOGR("Applet: %s, memory %llu MB (%llu MB used)",
         appletGetAppletType() == AppletType_Application ? "application (full memory)" : "applet",
         (unsigned long long)(total >> 20), (unsigned long long)(used >> 20));
    Mode desk = Desktop();
    LOGR("Display: %ux%u (%s)", desk.width, desk.height, g_docked ? "docked" : "handheld");
    LogSettings();
}

void ApplyDisplay() {}

Mode Desktop() { return ScreenMode(); }

Mode Output() { return Desktop(); }

int RequestPlayers(int count) {
    input::ShowControllers(count);
    return input::ConnectedPads();
}

std::string SystemLanguage() {
    u64 code = 0;
    if (R_FAILED(setInitialize())) return {};
    Result rc = setGetSystemLanguage(&code);
    setExit();
    if (R_FAILED(rc)) return {};
    char text[9] = {};
    std::memcpy(text, &code, 8);  // "es", "es-419", "en-US"...
    return std::string(text, 2);
}

bool Widescreen() {
    Mode m = Output();
    return m.width * 2 >= m.height * 3;  // 3:2 or wider
}

float RenderScale(uint32_t guest_height) {
    float h = Output().height * (Get().render_percent / 100.0f);
    return guest_height ? std::max(h / guest_height, 0.1f) : 1.0f;
}

// fuzionfrenzy-nx: the folder the NRO was started from (argv[0], from the homebrew loader or a forwarder), so the NRO
// and its game folder can live anywhere on the card; sdmc:/switch/fuzionfrenzy when the loader gave no path
std::filesystem::path ExeDir() {
    static const std::filesystem::path dir = [] {
        if (__system_argc > 0 && __system_argv && __system_argv[0]) {
            std::string a = __system_argv[0];
            size_t slash = a.rfind('/');
            if (a.rfind("sdmc:/", 0) == 0 && slash != std::string::npos && slash > 5) return std::filesystem::path(a.substr(0, slash));
        }
        return std::filesystem::path(kDir);
    }();
    return dir;
}

int Instance() { return 0; }

void* Window() { return nwindowGetDefault(); }

// no splash and no relaunch into another executable on the Switch
bool OpenSplash() { return false; }
void SplashFirstFrame() {}
void CloseSplash() {}
void OpenGameWindow(bool) {}
bool StartHandover() { return false; }
bool HandingOver() { return false; }
void FinishHandover() {}

std::recursive_mutex& UiLock() {
    static std::recursive_mutex m;
    return m;
}

void Pace() {
    using clock = std::chrono::steady_clock;
    static clock::time_point next = clock::now();
    uint32_t cap = Get().fps_cap;
    // with vsync the screen already paces the game: the render thread waits for the screen's image and the title
    // thread for the frame before. A second clock beside it drifts against the refresh, and its 1 ms sleeps overshoot
    // under load: frames missed the refresh now and then, with no frame queued to hide it
    if (g_frame_pacing == "vsync" && Get().vsync && cap >= 60) cap = 0;
    auto now = clock::now();
    if (!cap) {
        next = now;
        return;
    }
    auto period = std::chrono::nanoseconds(1000000000ull / cap);
    next += period;
    if (next < now - period) next = now;
    while (clock::now() + std::chrono::milliseconds(2) < next) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    while (clock::now() < next) std::this_thread::yield();
    gpu::g_perf_idle_ns += uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(clock::now() - now).count());
}

}  // namespace app

namespace {

void InitUi() {
    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.IniFilename = nullptr;
    io.ConfigFlags |= ImGuiConfigFlags_NavEnableGamepad;
    io.BackendPlatformName = "switch_libnx";
}

}  // namespace

// libnx calls this for any CPU exception: the report goes to the log, then the process ends, so the log's last lines
// say where. pc - main + main's ELF address (aarch64-none-elf-nm shadow.elf) is the ELF address.
int main(int, char**);

extern "C" {
alignas(16) u8 __nx_exception_stack[0x4000];
u64 __nx_exception_stack_size = sizeof(__nx_exception_stack);

void __libnx_exception_handler(ThreadExceptionDump* ctx) {
    uintptr_t base = reinterpret_cast<uintptr_t>(kernel::g_base);
    uint64_t far = ctx->far.x;
    LOGE("crash: exception %u at pc %016llX lr %016llX sp %016llX, address %016llX", ctx->error_desc,
         (unsigned long long)ctx->pc.x, (unsigned long long)ctx->lr.x, (unsigned long long)ctx->sp.x,
         (unsigned long long)far);
    LOGE("crash: main at %p; guest base %p%s", reinterpret_cast<void*>(&main), kernel::g_base,
         base && far >= base && far < base + (1ull << 32) ? "" : " (address outside guest memory)");
    if (base && far >= base && far < base + (1ull << 32)) LOGE("crash: guest address %08X", uint32_t(far - base));
    for (int i = 0; i < 29; i += 4)
        LOGE("crash: x%-2d %016llX %016llX %016llX %016llX", i, (unsigned long long)ctx->cpu_gprs[i].x,
             (unsigned long long)ctx->cpu_gprs[i + 1].x, (unsigned long long)ctx->cpu_gprs[i + 2].x,
             (unsigned long long)ctx->cpu_gprs[i + 3].x);
    // on a guest thread: its registers and the return addresses on its stack place the guest code
    if (kernel::Thread* t = kernel::Current(); t && t->ctx) {
        LOGE("crash: on guest thread %X", t->id);
        kernel::LogGuestStack(*t->ctx, 256);
    }
    logx::Flush();
    svcExitProcess();
}
}

// the driver (Mesa) ends the process with abort() or a failed assert, not a CPU exception: say where first
extern "C" [[noreturn]] void abort() {
    LOGE("crash: abort() called from %p (main at %p)", __builtin_return_address(0), reinterpret_cast<void*>(&main));
    logx::Flush();
    std::fflush(stderr);
    svcExitProcess();
    __builtin_unreachable();
}

extern "C" [[noreturn]] void __assert_func(const char* file, int line, const char* func, const char* expr) {
    LOGE("crash: assert %s failed in %s, %s:%d", expr, func ? func : "?", file, line);
    abort();
}

namespace {

// opened from the album (applet mode) the title gets a fraction of the memory: hbmenu must run over a game
bool TitleMode() {
    AppletType t = appletGetAppletType();
    return t == AppletType_Application || t == AppletType_SystemApplication;
}

// a message to the player before the game runs: the console's error applet, then the title ends
void Fatal(const char* text) {
    LOGE("%s", text);
    logx::Flush();
    ErrorApplicationConfig c;
    errorApplicationCreate(&c, text, nullptr);
    errorApplicationShow(&c);
}

}  // namespace

int main(int, char**) {
    // an uncaught C++ exception or std::abort ends the process without a CPU exception: say so in the log first
    std::set_terminate([] {
        try {
            if (auto e = std::current_exception()) std::rethrow_exception(e);
            LOGE("crash: std::terminate (abort, no exception)");
        } catch (const std::system_error& e) {
            LOGE("crash: uncaught std::system_error %d: %s", e.code().value(), e.what());
        } catch (const std::exception& e) {
            LOGE("crash: uncaught exception: %s", e.what());
        } catch (...) {
            LOGE("crash: uncaught exception of an unknown type");
        }
        logx::Flush();
        svcExitProcess();
    });
    appletLockExit();
    g_op_mode = appletGetOperationMode();
    g_docked = g_op_mode == AppletOperationMode_Console;
    std::filesystem::create_directories(app::ExeDir() / "logs");
    // Shadow-nx: the last runs' logs kept (shadow.1.log the run before, up to shadow.5.log; prof.bin likewise), so a
    // test of several runs in one sitting loses none. The card's FAT renames nothing onto an existing file.
    for (const char* stem : {"fuzion", "prof"}) {
        const char* ext = std::strcmp(stem, "prof") ? ".log" : ".bin";
        auto name = [&](int k) {
            return app::ExeDir().string() + "/logs/" + stem + (k ? "." + std::to_string(k) : std::string()) + ext;
        };
        std::remove(name(5).c_str());
        for (int k = 4; k >= 0; k--) std::rename(name(k).c_str(), name(k + 1).c_str());
    }
    // what the driver prints goes to stderr: a file beside the logs, written as it comes
    std::freopen((app::ExeDir().string() + "/logs/stderr.log").c_str(), "w", stderr);
    std::setvbuf(stderr, nullptr, _IONBF, 0);
    logx::Init((app::ExeDir() / "logs").string(), app::kGame.log);
    app::Load();
    menu::Init();
    if (app::kGame.init) app::kGame.init();
    host::OverlaysEnable(g_saltynx);
    host::OverlaysInit();  // before the game: its sm session can be lent for a moment if the process has no other
    g_docked = host::OverlaysDocked(g_op_mode == AppletOperationMode_Console);
    app::LogSystem();
    host::ApplyClocks();
    if (g_profile) host::StartProfiler();
    kernel::waitmon::Start();  // Shadow-nx: wait_monitor
    host::PgoStart();

    if (!TitleMode()) {
        Fatal("Fuzion Frenzy needs title mode. Hold R while starting any installed game to open the homebrew menu, "
              "then start Fuzion Frenzy from there (not from the album).");
        appletUnlockExit();
        return 1;
    }
    // BREXTREME: video recording (holding Capture). In title mode the game this runs over may allow it, and the
    // system then asks the title for its recording memory: without appletInitializeGamePlayRecording the console's
    // fatal module itself went down (Atmosphere report for program 0100000000000034). 96 MB of the heap go to it.
    if (appletGetAppletType() == AppletType_Application) {
        Result rc = appletInitializeGamePlayRecording();
        LOGR("app: video recording %s (0x%X)", R_SUCCEEDED(rc) ? "ready" : "not available", unsigned(rc));
    }

    app::GameFiles game;
    if (!app::FindGame(game)) {
        static char message[512];
        std::snprintf(message, sizeof(message),
                      "Fuzion Frenzy: the game was not found (title ID 4D530002). Put your disc image (.cci or .iso), or "
                      "default.xbe with its folders, in %s/game.", app::ExeDir().c_str());
        Fatal(message);
        appletUnlockExit();
        return 1;
    }

    LOGI("app: ImGui");
    InitUi();
    LOGI("app: controllers");
    input::Init();
    LOGI("app: game window hook");
    if (app::kGame.window) app::kGame.window(nwindowGetDefault());
    LOGI("app: booting the image");
    if (!kernel::Boot(std::move(game.xbe), IMAGE_XBE, game.dir.string(), (app::ExeDir() / "hdd").string())) {
        static char message[300];
        std::snprintf(message, sizeof(message), "Fuzion Frenzy could not start. See the log in %s/logs.", app::ExeDir().c_str());
        Fatal(message);
        appletUnlockExit();
        return 1;
    }

    // the applet's messages (HOME, docking, exit) on this thread; the game runs on its own
    auto alive = std::chrono::steady_clock::now();
    while (appletMainLoop()) {
        // a line every 5 seconds: a log that stops with these still coming is a hang, not an exit
        if (std::chrono::steady_clock::now() - alive > std::chrono::seconds(5)) {
            alive = std::chrono::steady_clock::now();
            LOGI("app: alive");
        }
        AppletOperationMode m = appletGetOperationMode();
        if (m != g_op_mode) {
            g_op_mode = m;
            LOGR("app: console %s", m == AppletOperationMode_Console ? "docked" : "handheld");
            host::ApplyClocks();  // the system set its own for the new mode
        }
        host::WatchClocks();
        host::PgoDump(false);
        // the output follows ReverseNX-RT's pick when there is one (no event for it: asked every 100 ms)
        bool docked = host::OverlaysDocked(m == AppletOperationMode_Console);
        if (docked != g_docked) {
            g_docked = docked;
            g_surface_epoch++;
            LOGR("app: output %s%s", docked ? "docked" : "handheld",
                 docked != (m == AppletOperationMode_Console) ? " (ReverseNX-RT)" : "");
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
    host::PgoDump(true);
    host::RestoreClocks();
    logx::Flush();
    kernel::Shutdown(0);
    appletUnlockExit();
    return 0;
}
