#!/usr/bin/env bash
set -euo pipefail
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
java -m jdk.compiler/com.sun.tools.javac.Main -d "$out" android/penguru-squad/src/org/nuxel/penguru/{VoiceCommandRouter,VoiceActivityDetector}.java tests/{SystemClock,RouterTest}.java
java -ea -cp "$out" RouterTest
