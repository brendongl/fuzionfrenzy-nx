#include <cstdio>
#include <sys/wait.h>
#include <unistd.h>

#include "kernel/memory.h"

static bool ReadFaults(uint32_t va) {
    pid_t child = fork();
    if (!child) _exit(mem::Base()[va] & 1);
    int status = 0;
    waitpid(child, &status, 0);
    return WIFSIGNALED(status);
}

int main() {
    if (!mem::Init()) return 1;
    const uint32_t first = 0x00400000, second = first + mem::kPage;
    if (!mem::Commit(first, mem::kPage) || !mem::Commit(second, mem::kPage)) return 2;
    mem::Base()[first] = 0x5A;
    mem::Base()[second] = 0xA5;
    mem::Decommit(first, mem::kPage);
    if (mem::Base()[second] != 0xA5) return 3;
    if (!mem::Commit(first, mem::kPage) || mem::Base()[first] != 0) return 4;
    const uint32_t block = 0x00500000, host = uint32_t(getpagesize());
    if (!mem::Commit(block, mem::kPage)) return 5;
    mem::Base()[block + mem::kPage] = 0x77;
    mem::Decommit(block, mem::kPage);
    if (!ReadFaults(block) || !ReadFaults(block + host - 1)) return 6;
    if (!mem::Commit(block + mem::kPage, mem::kPage) || mem::Base()[block + mem::kPage] != 0) return 7;
    std::puts("ok");
    return 0;
}
