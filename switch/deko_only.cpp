#include <cstdint>
#include <memory>

#include "core/log.h"
#include "gpu/backend.h"

namespace gpu {

std::unique_ptr<Backend> CreateDekoBackend();

std::unique_ptr<Backend> CreateBackend() {
    LOGR("renderer: deko3d");
    return CreateDekoBackend();
}

void WaitGpuFrame(uint64_t) {}

}  // namespace gpu
