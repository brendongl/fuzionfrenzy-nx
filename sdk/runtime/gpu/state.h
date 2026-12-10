#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <vector>

// Everything the title handed to the XDK Direct3D API, as the API defines it. The renderer translates
// this to D3D12; nothing here models the console's GPU.
namespace gpu {

// D3DRS indices as XDK 5849 numbers them, taken from its own tables. They are the host's numbering for every build:
// g_state and the renderer use them whatever the title links, and xdk/d3d8.cpp maps a build that numbers its
// D3D_RenderState otherwise (sdk/xdk/<build>/layout.toml, read by xdk/layout.h) to them where it reads or writes it.
enum : uint32_t {
    kRsDeferredFirst = 92,
    kRsFogEnable = 92,
    kRsFogTableMode = 93,
    kRsFogStart = 94,
    kRsFogEnd = 95,
    kRsFogDensity = 96,
    kRsRangeFogEnable = 97,
    kRsWrap0 = 98,
    kRsWrap1 = 99,
    kRsWrap2 = 100,
    kRsWrap3 = 101,
    kRsLighting = 102,
    kRsSpecularEnable = 103,
    kRsLocalViewer = 104,
    kRsColorVertex = 105,
    kRsBackSpecularMaterialSource = 106,
    kRsBackDiffuseMaterialSource = 107,
    kRsBackAmbientMaterialSource = 108,
    kRsBackEmissiveMaterialSource = 109,
    kRsSpecularMaterialSource = 110,
    kRsDiffuseMaterialSource = 111,
    kRsAmbientMaterialSource = 112,
    kRsEmissiveMaterialSource = 113,
    kRsBackAmbient = 114,
    kRsAmbient = 115,
    kRsPointSize = 116,
    kRsPointSizeMin = 117,
    kRsPointSpriteEnable = 118,
    kRsPointScaleEnable = 119,
    kRsPointScaleA = 120,
    kRsPointScaleB = 121,
    kRsPointScaleC = 122,
    kRsPointSizeMax = 123,
    kRsPatchEdgeStyle = 124,
    kRsPatchSegments = 125,
    kRsSwapFilter = 126,
    kRsPresentationInterval = 127,
    kRsComplexFirst = 136,  // 128 to 135 are unused
    kRsPsTextureModes = 136,
    kRsVertexBlend = 137,
    kRsFogColor = 138,
    kRsFillMode = 139,
    kRsBackFillMode = 140,
    kRsTwoSidedLighting = 141,
    kRsNormalizeNormals = 142,
    kRsZEnable = 143,
    kRsStencilEnable = 144,
    kRsStencilFail = 145,
    kRsFrontFace = 146,
    kRsCullMode = 147,
    kRsTextureFactor = 148,
    kRsZBias = 149,
    kRsLogicOp = 150,
    kRsEdgeAntiAlias = 151,
    kRsMultiSampleAntiAlias = 152,
    kRsMultiSampleMask = 153,
    kRsMultiSampleMode = 154,
    kRsMultiSampleRenderTargetMode = 155,
    kRsShadowFunc = 156,
    kRsLineWidth = 157,
    kRsSampleAlpha = 158,
    kRsDxt1NoiseEnable = 159,
    kRsYuvEnable = 160,
    kRsOcclusionCullEnable = 161,
    kRsStencilCullEnable = 162,
    kRsRopZCmpAlwaysRead = 163,
    kRsRopZRead = 164,
    kRsDoNotCullUncompressed = 165,
    kRsMax = 166,
};

// Every render state above by name but the bounds, X(name) for each kRs<name>: tables over all of them are made from it
#define GPU_RENDER_STATES(X)                                                                                           \
    X(FogEnable) X(FogTableMode) X(FogStart) X(FogEnd) X(FogDensity) X(RangeFogEnable) X(Wrap0) X(Wrap1) X(Wrap2)      \
    X(Wrap3) X(Lighting) X(SpecularEnable) X(LocalViewer) X(ColorVertex) X(BackSpecularMaterialSource)                 \
    X(BackDiffuseMaterialSource) X(BackAmbientMaterialSource) X(BackEmissiveMaterialSource) X(SpecularMaterialSource)  \
    X(DiffuseMaterialSource) X(AmbientMaterialSource) X(EmissiveMaterialSource) X(BackAmbient) X(Ambient) X(PointSize) \
    X(PointSizeMin) X(PointSpriteEnable) X(PointScaleEnable) X(PointScaleA) X(PointScaleB) X(PointScaleC)              \
    X(PointSizeMax) X(PatchEdgeStyle) X(PatchSegments) X(SwapFilter) X(PresentationInterval) X(PsTextureModes)         \
    X(VertexBlend) X(FogColor) X(FillMode) X(BackFillMode) X(TwoSidedLighting) X(NormalizeNormals) X(ZEnable)          \
    X(StencilEnable) X(StencilFail) X(FrontFace) X(CullMode) X(TextureFactor) X(ZBias) X(LogicOp) X(EdgeAntiAlias)     \
    X(MultiSampleAntiAlias) X(MultiSampleMask) X(MultiSampleMode) X(MultiSampleRenderTargetMode) X(ShadowFunc)         \
    X(LineWidth) X(SampleAlpha) X(Dxt1NoiseEnable) X(YuvEnable) X(OcclusionCullEnable) X(StencilCullEnable)            \
    X(RopZCmpAlwaysRead) X(RopZRead) X(DoNotCullUncompressed)

// Simple render states reach the API as (method, value) pairs; the method is the key the XDK's own
// D3DSIMPLERENDERSTATEENCODE table assigns to each state.
enum : uint32_t {
    kMAlphaTestEnable = 0x300,
    kMBlendEnable = 0x304,
    kMDitherEnable = 0x310,
    kMAlphaFunc = 0x33C,
    kMAlphaRef = 0x340,
    kMSrcBlend = 0x344,
    kMDestBlend = 0x348,
    kMBlendColor = 0x34C,
    kMBlendOp = 0x350,
    kMZFunc = 0x354,
    kMColorWriteEnable = 0x358,
    kMZWriteEnable = 0x35C,
    kMStencilWriteMask = 0x360,
    kMStencilFunc = 0x364,
    kMStencilRef = 0x368,
    kMStencilMask = 0x36C,
    kMStencilZFail = 0x374,
    kMStencilPass = 0x378,
    kMShadeMode = 0x37C,
    kMSolidOffsetEnable = 0x338,
    kMSlopeScale = 0x384,
    kMDepthOffset = 0x388,
    kMPsAlphaInputs = 0x260,     // 8
    kMPsFinalAbcd = 0x288,
    kMPsFinalEfgh = 0x28C,
    kMPsConstant0 = 0xA60,       // 8
    kMPsConstant1 = 0xA80,       // 8
    kMPsAlphaOutputs = 0xAA0,    // 8
    kMPsRgbInputs = 0xAC0,       // 8
    kMPsCompareMode = 0x17F8,
    kMPsFinalConstant0 = 0x1E20,
    kMPsFinalConstant1 = 0x1E24,
    kMPsRgbOutputs = 0x1E40,     // 8
    kMPsCombinerCount = 0x1E60,
    kMPsDotMapping = 0x1E74,
    kMPsInputTexture = 0x1E78,
    kMDepthClipControl = 0x1D78,
    // visibility tests, sent as raw commands rather than render states
    kMClearReport = 0x17C8,
    kMCountEnable = 0x17CC,
    kMGetReport = 0x17D0,
};

// texture stage state types as XDK 5849 numbers them, the host's for every build as the D3DRS indices above are; those
// below kTssDeferredMax are deferred, the library applies them at the next draw
enum : uint32_t {
    kTssAddressU = 0, kTssAddressV, kTssAddressW, kTssMagFilter, kTssMinFilter, kTssMipFilter, kTssMipLodBias,
    kTssMaxMipLevel, kTssMaxAnisotropy, kTssColorKeyOp, kTssColorSign, kTssAlphaKill, kTssColorOp, kTssColorArg0,
    kTssColorArg1, kTssColorArg2, kTssAlphaOp, kTssAlphaArg0, kTssAlphaArg1, kTssAlphaArg2, kTssResultArg,
    kTssTextureTransformFlags, kTssBumpEnvMat00, kTssBumpEnvMat01, kTssBumpEnvMat11, kTssBumpEnvMat10,
    kTssBumpEnvLScale, kTssBumpEnvLOffset, kTssTexCoordIndex, kTssBorderColor, kTssColorKeyColor, kTssCount = 32,
    kTssDeferredMax = kTssBumpEnvMat00
};

// every texture stage state type above by name, X(name) for each kTss<name> but kTssCount and kTssDeferredMax
#define GPU_TEXTURE_STAGE_STATES(X)                                                                                    \
    X(AddressU) X(AddressV) X(AddressW) X(MagFilter) X(MinFilter) X(MipFilter) X(MipLodBias) X(MaxMipLevel)            \
    X(MaxAnisotropy) X(ColorKeyOp) X(ColorSign) X(AlphaKill) X(ColorOp) X(ColorArg0) X(ColorArg1) X(ColorArg2)         \
    X(AlphaOp) X(AlphaArg0) X(AlphaArg1) X(AlphaArg2) X(ResultArg) X(TextureTransformFlags) X(BumpEnvMat00)            \
    X(BumpEnvMat01) X(BumpEnvMat11) X(BumpEnvMat10) X(BumpEnvLScale) X(BumpEnvLOffset) X(TexCoordIndex) X(BorderColor) \
    X(ColorKeyColor)

struct VertexShader {
    uint32_t handle = 0;       // guest handle, record address | 1
    std::vector<uint32_t> decl;
    std::vector<uint32_t> program;  // 4 dwords per instruction
    uint32_t program_type = 0;      // 0x2078 vertex, 0x7378 state, 0x7778 read/write
    uint64_t hash = 0;
    // stream layout parsed from the declaration: register -> stream, offset, type
    struct Input {
        int stream = -1;
        uint32_t offset = 0;
        uint32_t type = 0;  // D3DVSDT
    };
    std::array<Input, 16> inputs{};
    std::array<uint32_t, 16> stream_stride{};  // bytes consumed per stream by the declaration
    std::vector<std::pair<uint32_t, std::array<float, 4>>> constants;  // D3DVSD_CONST tokens
};

struct PixelShader {
    uint32_t handle = 0;
    uint32_t def[0xF0 / 4] = {};  // D3DPIXELSHADERDEF
};

struct Viewport {
    uint32_t x = 0, y = 0, w = 640, h = 480;
    float min_z = 0, max_z = 1;
};

struct Surface {
    uint32_t header = 0;  // guest D3DSurface
    uint32_t data = 0, format = 0, size = 0;
};

struct State {
    std::array<uint32_t, 0x800> simple{};  // simple render states indexed by method / 4
    std::array<uint32_t, kRsMax> rs{};     // deferred and complex render states by D3DRS
    std::array<std::array<uint32_t, kTssCount>, 4> tss{};
    std::array<uint32_t, 4> textures{};    // guest D3DBaseTexture pointers
    std::array<uint32_t, 4> palettes{};    // guest D3DPalette pointers, the colours of the stage's P8 texture
    struct Stream {
        uint32_t vb = 0;  // guest D3DVertexBuffer
        uint32_t stride = 0;
    };
    std::array<Stream, 16> streams{};
    uint32_t index_buffer = 0, index_data = 0, base_vertex = 0;
    uint32_t vs_handle = 0;  // programmable when bit 0 set, otherwise an FVF
    std::shared_ptr<VertexShader> vs;
    std::shared_ptr<PixelShader> ps;
    std::array<std::array<float, 4>, 192> vsc{};  // hardware order: D3D register + 96
    std::array<std::array<float, 4>, 16> psc{};
    Viewport viewport;
    Surface rt, zs;
    uint32_t scissor_count = 0;
    std::array<uint32_t, 4 * 8> scissors{};
    // fixed function
    std::array<std::array<float, 16>, 512> transforms{};  // by D3DTRANSFORMSTATETYPE
    std::array<float, 17> material{};
    std::array<std::array<uint32_t, 26>, 8> lights{};  // D3DLIGHT8
    uint32_t light_enable = 0;                         // bit per light
    float ss_offset_x = 0, ss_offset_y = 0;
    float zscale = 16777215.0f;  // depth buffer units per 1.0
    // The device's SuperSampleScale: render target pixels per pixel of the title's frame. A supersampling multisample
    // type (D3DMULTISAMPLE_*_SUPERSAMPLE_*) renders the back buffer this many times larger and filters it down at present,
    // so a vertex program's screen space positions are in those pixels while the title's surfaces, viewport, scissors
    // and rects stay in the frame's. 1 for any other render target or multisample type.
    float super_x = 1, super_y = 1;
};

// STREET: the 64 byte blocks of State written since the render thread last sent them. With g_track_state on, the
// render thread compares only those instead of ~13 KB on every draw; every write to g_state goes through
// TouchState (d3d8.cpp, texture.cpp). Its own copies (textures, palettes, streams, targets) are compared apart.
inline bool g_track_state = false;
constexpr size_t kStateBlocks = (sizeof(State) + 63) / 64;
inline uint64_t g_state_dirty[(kStateBlocks + 63) / 64];
inline void TouchState(const State& s, const void* field, size_t n) {
    size_t at = size_t(static_cast<const uint8_t*>(field) - reinterpret_cast<const uint8_t*>(&s));
    if (!n || at + n > sizeof(State)) return;
    for (size_t b = at / 64, last = (at + n - 1) / 64; b <= last; b++) g_state_dirty[b >> 6] |= 1ull << (b & 63);
}
inline void TouchAllState() {
    for (uint64_t& w : g_state_dirty) w = ~0ull;
}
inline bool StateDirty(size_t at, size_t n) {
    for (size_t b = at / 64, last = (at + n - 1) / 64; b <= last; b++)
        if ((g_state_dirty[b >> 6] >> (b & 63)) & 1) return true;
    return false;
}
inline void CleanState() {
    for (uint64_t& w : g_state_dirty) w = 0;
}
inline void TouchSimple(const State& s, uint32_t index) { TouchState(s, &s.simple[index & 0x7FF], 4); }
inline void TouchVsc(const State& s, uint32_t reg, uint32_t n = 1) {
    if (reg < 192) TouchState(s, &s.vsc[reg], 16 * std::min<size_t>(n, 192 - reg));
}

}  // namespace gpu
