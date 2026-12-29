#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
ndk=${ANDROID_NDK_HOME:?Set ANDROID_NDK_HOME to NDK r27c}
source_dir=${1:?Supply the llama.cpp checkout directory}
revision=de32b268c4ad55d45f3b7b16c029f4e077f4ba74
if [[ ! -e "$source_dir" ]]; then
  git init "$source_dir"
  git -C "$source_dir" fetch --depth 1 https://github.com/ggml-org/llama.cpp.git "$revision"
  git -C "$source_dir" checkout --detach FETCH_HEAD
fi
test "$(git -C "$source_dir" rev-parse HEAD)" = "$revision"
test -z "$(git -C "$source_dir" status --porcelain)"
out=dist/arm64-worker
cmake -S android/local -B "$out" -DLLAMA_SOURCE="$(realpath "$source_dir")" \
  -DCMAKE_TOOLCHAIN_FILE="$ndk/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_static \
  -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build "$out" --target penguru-local -j "${NUXEL_BUILD_JOBS:-4}"
mkdir -p dist/android
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip" -o dist/android/libpenguru-local.so "$out/penguru-local"
readelf -h dist/android/libpenguru-local.so | grep 'Machine:.*AArch64'
readelf -d dist/android/libpenguru-local.so > "$out/dependencies"
if grep -E 'NEEDED.*(llama|ggml|libc\+\+_shared)' "$out/dependencies"; then exit 1; fi
cp "$source_dir/LICENSE" dist/android/llama-LICENSE
