#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <thread>
#include <vector>

#include "audio/audio.h"

namespace audio {

namespace {

constexpr uint32_t kChunk = kRate / 100;
constexpr uint16_t kChannels = 2;
constexpr uint16_t kSampleBytes = 2;
constexpr float kFullScale = 32767.0f;

#pragma pack(push, 1)
struct WavHeader {
    char riff[4] = {'R', 'I', 'F', 'F'};
    uint32_t riff_size = 0;
    char wave[4] = {'W', 'A', 'V', 'E'};
    char fmt[4] = {'f', 'm', 't', ' '};
    uint32_t fmt_size = 16;
    uint16_t format = 1;
    uint16_t channels = kChannels;
    uint32_t rate = kRate;
    uint32_t byte_rate = kRate * kChannels * kSampleBytes;
    uint16_t block = kChannels * kSampleBytes;
    uint16_t bits = kSampleBytes * 8;
    char data[4] = {'d', 'a', 't', 'a'};
    uint32_t data_size = 0;
};
#pragma pack(pop)

void WriteHeader(FILE* file, uint32_t data_size) {
    WavHeader header;
    header.data_size = data_size;
    header.riff_size = data_size + sizeof header - 8;
    std::fseek(file, 0, SEEK_SET);
    std::fwrite(&header, sizeof header, 1, file);
    std::fseek(file, 0, SEEK_END);
}

void Append(FILE* file, const std::vector<float>& mixed, uint32_t& data_size) {
    std::vector<int16_t> samples(mixed.size());
    std::transform(mixed.begin(), mixed.end(), samples.begin(),
                   [](float value) { return int16_t(std::clamp(value, -1.0f, 1.0f) * kFullScale); });
    std::fwrite(samples.data(), kSampleBytes, samples.size(), file);
    data_size += uint32_t(samples.size() * kSampleBytes);
    WriteHeader(file, data_size);
    std::fflush(file);
}

FILE* OpenCapture() {
    const char* path = std::getenv("AUDIO");
    FILE* file = path ? std::fopen(path, "wb") : nullptr;
    if (file) WriteHeader(file, 0);
    return file;
}

}  // namespace

void StartOutput(std::function<void(float*, uint32_t)> render) {
    std::thread([render] {
        FILE* file = OpenCapture();
        uint32_t data_size = 0;
        std::vector<float> mixed(kChunk * kChannels);
        auto next = std::chrono::steady_clock::now();
        for (;;) {
            render(mixed.data(), kChunk);
            if (file) Append(file, mixed, data_size);
            next += std::chrono::milliseconds(10);
            std::this_thread::sleep_until(next);
        }
    }).detach();
}

}  // namespace audio
