#pragma once
#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
#define PG_EXPORT __declspec(dllexport)
#else
#define PG_EXPORT __attribute__((visibility("default")))
#endif
PG_EXPORT void pg_cancel(void);
PG_EXPORT int pg_generate(const char *path, const char *prompt, int chatml, char *out, int capacity);
#ifdef __cplusplus
}
#endif
