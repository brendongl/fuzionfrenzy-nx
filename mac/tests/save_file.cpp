#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <initializer_list>
#include <iterator>
#include <string>
#include <vector>

#include "cpu/x86_ops.h"
#include "kernel/kernel.h"
#include "kernel/memory.h"

namespace {

constexpr uint32_t kArena = 0x00400000;
constexpr uint32_t kArenaSize = 0x20000;
constexpr uint32_t kHandle = kArena, kStatus = kArena + 0x10, kAttributes = kArena + 0x20, kName = kArena + 0x40;
constexpr uint32_t kOffset = kArena + 0x60, kPath = kArena + 0x100;
constexpr uint32_t kOut = kArena + 0x1000, kIn = kArena + 0x3000, kStackTop = kArena + kArenaSize - 0x10;
constexpr uint32_t kSize = 4552, kHeader = 24;
constexpr uint32_t kNtCreateFile = 190, kNtReadFile = 219, kNtWriteFile = 236, kNtClose = 187;
constexpr uint32_t kOpen = 1, kOpenIf = 3, kOverwriteIf = 5, kDirectory = 0x21, kFile = 0x60;
const char* const kFolder = "\\Device\\Harddisk0\\Partition1\\UDATA\\4b4e001b\\80482ECC5634";

uint32_t Call(uint32_t ordinal, std::initializer_list<uint32_t> args) {
    X86Context ctx{};
    ctx.esp = kStackTop - 4 * uint32_t(args.size() + 1);
    uint32_t at = ctx.esp;
    for (uint32_t value : args) kernel::W32(at += 4, value);
    x86_kernel(ctx, kernel::g_base, ordinal);
    return ctx.eax;
}

uint32_t Open(const std::string& path, uint32_t disposition, uint32_t options) {
    std::memcpy(kernel::HostPtr(kPath), path.c_str(), path.size() + 1);
    kernel::W16(kName, uint16_t(path.size()));
    kernel::W16(kName + 2, uint16_t(path.size() + 1));
    kernel::W32(kName + 4, kPath);
    kernel::W32(kAttributes, 0);
    kernel::W32(kAttributes + 4, kName);
    kernel::W32(kAttributes + 8, 0x40);
    if (Call(kNtCreateFile, {kHandle, 0xC0100000, kAttributes, kStatus, 0, 0x80, 0, disposition, options})) return 0;
    return kernel::R32(kHandle);
}

bool Transfer(uint32_t ordinal, uint32_t handle, uint32_t buffer, uint32_t length, uint64_t offset) {
    kernel::W64(kOffset, offset);
    return Call(ordinal, {handle, 0, 0, 0, kStatus, buffer, length, kOffset}) == 0 && kernel::R32(kStatus + 4) == length;
}

std::vector<uint8_t> HostFile(const std::filesystem::path& path) {
    std::ifstream in(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

}  // namespace

int main() {
    if (!mem::Init()) return 1;
    kernel::g_base = mem::Base();
    if (!mem::Commit(kArena, kArenaSize)) return 2;
    kernel::MountDefaults("game", "hdd");
    if (!Open(kFolder, kOpenIf, kDirectory)) return 3;
    const std::string file = std::string(kFolder) + "\\tmnt.xsv";
    uint32_t handle = Open(file, kOverwriteIf, kFile);
    if (!handle) return 4;
    auto* written = static_cast<uint8_t*>(kernel::HostPtr(kOut));
    for (uint32_t i = 0; i < kSize; i++) written[i] = uint8_t(i * 7 + 3);
    if (!Transfer(kNtWriteFile, handle, kOut + kHeader, kSize - kHeader, kHeader)) return 5;
    if (!Transfer(kNtWriteFile, handle, kOut, kHeader, 0)) return 6;
    if (Call(kNtClose, {handle})) return 7;
    const std::vector<uint8_t> host = HostFile("hdd/E/UDATA/4b4e001b/80482ECC5634/tmnt.xsv");
    if (host != std::vector<uint8_t>(written, written + kSize)) return 8;
    handle = Open(file, kOpen, kFile);
    if (!handle) return 9;
    if (!Transfer(kNtReadFile, handle, kIn, kSize, 0)) return 10;
    if (Call(kNtClose, {handle})) return 11;
    if (std::memcmp(kernel::HostPtr(kIn), written, kSize)) return 12;
    std::puts("ok");
    return 0;
}
