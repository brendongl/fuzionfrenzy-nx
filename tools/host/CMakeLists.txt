cmake_minimum_required(VERSION 3.25)
project(tmnt_tools LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

get_filename_component(ROOT ${CMAKE_CURRENT_SOURCE_DIR}/../.. ABSOLUTE)
set(THIRD_PARTY ${ROOT}/third_party CACHE PATH "vendored libraries")
set(SDK ${ROOT}/sdk)

set(ZYDIS_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(ZYDIS_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
add_subdirectory(${THIRD_PARTY}/zydis ${CMAKE_CURRENT_BINARY_DIR}/zydis EXCLUDE_FROM_ALL)
add_subdirectory(${THIRD_PARTY}/tomlplusplus ${CMAKE_CURRENT_BINARY_DIR}/tomlplusplus EXCLUDE_FROM_ALL)

file(GLOB RECOMP_SOURCES CONFIGURE_DEPENDS ${SDK}/tools/recomp/*.cpp)
add_executable(xbe_recomp ${RECOMP_SOURCES})
target_include_directories(xbe_recomp PRIVATE ${SDK}/runtime ${SDK}/tools/recomp)
target_link_libraries(xbe_recomp PRIVATE Zydis tomlplusplus::tomlplusplus)

add_executable(xbe_symbols ${SDK}/tools/symbols/main.cpp)
target_include_directories(xbe_symbols PRIVATE ${SDK}/runtime)
target_link_libraries(xbe_symbols PRIVATE Zydis tomlplusplus::tomlplusplus)

# xiso_cci: a disc image as a CCI compressed image (LZ4 1.10.0, BSD-2-Clause, in lz4/)
add_executable(xiso_cci xiso_cci.cpp lz4/lz4.c lz4/lz4hc.c)
target_include_directories(xiso_cci PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/lz4)
find_package(Threads REQUIRED)
target_link_libraries(xiso_cci PRIVATE Threads::Threads)
