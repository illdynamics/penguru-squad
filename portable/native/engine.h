#pragma once
#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
#define PG_EXPORT __declspec(dllexport)
#else
#define PG_EXPORT __attribute__((visibility("default")))
#endif
typedef void (*pg_progress)(const char *bytes, int length, void *context);
PG_EXPORT int pg_stream(const char *path, const char *prompt, int chatml, char *out, int capacity,
                        pg_progress progress, void *context);
PG_EXPORT void pg_cancel(void);
PG_EXPORT int pg_generate(const char *path, const char *prompt, int chatml, char *out, int capacity);
#ifdef __cplusplus
}
#endif
