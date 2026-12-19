# GPU renderer catalog: provenance and usage

Updated: 2026-12-19

## What the fields mean

The collection in `gpu.json` lists known GPU models. These are **not interchangeable with native OpenGL ES renderer strings**.

- `renderer` is a *documented renderer reference or candidate* intended for the device-spoofing picker. The *status* and *source* below are important: not every populated renderer was directly captured by an OpenGL ES API.
- `renderer_status = observed_gl_renderer`: actual OpenGL ES GL_RENDERER string from a graphics/application log, a browser issue, or another documented device. It can still differ with the installed driver.
- `renderer_status = khronos_reference` or `khronos_family_reference`: conformant OpenGL ES renderer **at the GPU family level**. This cannot establish the exact MC/MP core-count variant.
- `renderer_status = cross_referenced_gpu_name`: The Forge Android GPU inventory name also appears in real-device benchmark records. **Not necessarily a direct GL_RENDERER capture**.
- `renderer_status = vulkan_device_name_reference`: GPU name from the Android Vulkan device list; **not validated** as the GLES GL_RENDERER value.
- `renderer_status = normalized_benchmark_reference`: string reconstructed from a normalized GFXBench device GPU name; the original EGL spelling might differ.
- `renderer_status = driver_specific_angle_renderer`: ANGLE wraps Xclipse names in driver-dependent strings. We store `renderer_examples`, not a static renderer, because a Vulkan version-specific example is unsafe as a universal spoof profile.
- `renderer=null`: no adequate renderer evidence yet. The record stays metadata-only.

Do not automatically apply every populated string as a verified spoof profile. The app should show/retain `renderer_status`, and only use a renderer when the selected device's driver and OpenGL context are compatible. Setting GL_RENDERER does *not* emulate a GPU's actual capabilities, extensions, instruction set, or Vulkan features.

## Sources and limitations

1. Khronos OpenGL ES conformant products: https://www.khronos.org/conformance/adopters/conformant-products/opengles — vendor-tested **family strings**, not necessarily a specific commercial phone GPU.
2. The Forge Android GPU list: https://github.com/ConfettiFX/The-Forge/blob/master/Common_3/OS/Android/android_gpu.data — mainly GPU device names; matching GLES strings must be verified.
3. pmndrs/detect-gpu device benchmark data: https://github.com/pmndrs/detect-gpu/tree/master/benchmarks — derived from graphics benchmark reports. The project normalizes/lowercases renderer names, so the text **cannot prove the original GL_RENDERER punctuation**.
4. Chromium GPU driver workarounds: https://chromium.googlesource.com/chromium/src/+/refs/heads/main/gpu/config/software_rendering_list.json — examples of renderer strings in browser driver rules.
5. Individual evidence (graphics test reports, Google Issue Tracker, Skia source, Khronos, Mozilla and community device logs) is attached per record as `renderer_sources`.

## Current coverage

- 166 catalog GPUs.
- 137 records with renderer reference/candidate strings (previously 3).
- 29 records without any renderer. These include Xclipse GPUs whose GL_RENDERER uses ANGLE/Vulkan runtime versions and GPU models with no reliable measured output.
- ARM entries frequently reuse an officially observed **family renderer** across MP/MC variants. This is not proof of that precise GPU configuration.
- No fabricated GL version, GPU extension list, clock speed, or vendor serial is included.

## Collection procedure for missing records

On Android, query an active OpenGL ES context with `glGetString(GL_RENDERER)`, `glGetString(GL_VENDOR)`, and `glGetString(GL_VERSION)`; record Android version and driver type (native EGL vs ANGLE vs Mesa). Keep GPU brand/model identification separate from the actual GL_RENDERER. Submit a new profile with traceable source, but remove device identifiers and user data before publishing.
