#pragma once
// Xbox DVD file system images (.iso): a whole disc dump, its game partition behind the video one, or the game
// partition alone (xiso). Read only. fuzionfrenzy-nx: also a CCI compressed image (.cci, or split .1.cci/.2.cci).
#include <cstdint>
#include <filesystem>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

namespace kernel {

class Disc {
public:
    struct Entry {
        std::string name;
        uint64_t offset = 0;  // bytes into the image file; a folder's is its entry table
        uint32_t size = 0;
        bool dir = false;
        std::vector<Entry> children;  // folders, sorted by name
    };
    Disc() = default;
    Disc(const Disc&) = delete;
    Disc& operator=(const Disc&) = delete;
    ~Disc();
    // false with the reason when the file is no Xbox disc image
    bool Open(const std::filesystem::path& path, std::string& error);
    // from the root, any case, ".." steps up; null when missing
    const Entry* Find(const std::vector<std::string>& parts) const;
    const Entry* Find(std::string_view path) const;  // backslash separated
    // at a position in the file, from any thread; the count read, short at the file's end
    uint32_t Read(const Entry& file, uint64_t pos, void* out, uint32_t len) const;
    bool Load(std::string_view path, std::vector<uint8_t>& out) const;
    uint64_t Time() const { return time_; }  // the volume's FILETIME, the only time the disc keeps
    const std::filesystem::path& Path() const { return path_; }
    uint64_t Size() const { return size_; }  // the image's bytes; a compressed image's once unpacked
    bool Compressed() const { return !parts_.empty(); }

private:
    // a part of a CCI image: its file, its first sector and its sectors' index (position >> 2, top bit compressed;
    // one more entry than sectors, the last the end)
    struct Part {
        intptr_t file = -1;
        uint64_t first = 0;
        std::vector<uint32_t> index;
    };
    uint32_t ReadAt(uint64_t at, void* out, uint32_t len) const;
    uint32_t ReadFile(intptr_t file, uint64_t at, void* out, uint32_t len) const;
    uint32_t ReadCci(uint64_t at, void* out, uint32_t len) const;
    bool ReadSector(uint64_t sector, uint8_t* out) const;
    bool OpenCci(std::string& error);
    std::vector<Part> parts_;
    uint64_t size_ = 0;
    bool ReadDir(Entry& dir, int depth);

    intptr_t file_ = -1;  // HANDLE or fd
    std::filesystem::path path_;
    uint64_t base_ = 0;  // the game partition
    uint64_t time_ = 0;
    Entry root_;
};

// D: from a disc image instead of a folder, set before Boot
void MountDisc(std::unique_ptr<Disc> disc);
const Disc* MountedDisc();

}  // namespace kernel
