#include "engine.h"
#include "llama.h"
#include <atomic>
#include <cstring>
#include <memory>
#include <mutex>
#include <vector>

static std::atomic<bool> cancelled{false};
static std::mutex slot;
static std::once_flag backend;
extern "C" void pg_cancel(void) { cancelled.store(true); }

extern "C" int pg_generate(const char *path, const char *prompt, int chatml, char *out, int capacity) {
    return pg_stream(path, prompt, chatml, out, capacity, nullptr, nullptr);
}

extern "C" int pg_stream(const char *path, const char *prompt, int chatml, char *out,
                         int capacity, pg_progress progress, void *opaque) try {
    if (!path || !prompt || !*prompt || !out || capacity < 2) return -1;
    std::unique_lock<std::mutex> lock(slot, std::try_to_lock);
    if (!lock.owns_lock()) return -2;
    cancelled.store(false);
    std::call_once(backend, []{ llama_backend_init(); });
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    mp.progress_callback = [](float, void*) -> bool { return !cancelled.load(); };
    std::unique_ptr<struct llama_model, decltype(&llama_model_free)> model(
        llama_model_load_from_file(path, mp), &llama_model_free);
    if (!model || cancelled.load()) return -3;
    const auto *vocab = llama_model_get_vocab(model.get());
    const char *tmpl = llama_model_chat_template(model.get(), nullptr);
    if (!tmpl && chatml) tmpl = "chatml";
    if (!tmpl || !vocab) return -4;
    llama_chat_message user{"user",prompt};
    std::vector<char> text(65536);
    int len = llama_chat_apply_template(tmpl, &user, 1, true, text.data(), (int)text.size());
    if (len <= 0 || len >= (int)text.size()) return -4;
    constexpr int context = 2048;
    std::vector<llama_token> ids(context);
    int count = llama_tokenize(vocab, text.data(), len, ids.data(), context, true, true);
    if (count < 1 || count >= context) return -5;
    auto cp = llama_context_default_params();
    cp.n_ctx = context;
    cp.n_batch = cp.n_ubatch = 128;
    cp.n_threads = cp.n_threads_batch = 3;
    std::unique_ptr<struct llama_context, decltype(&llama_free)> ctx(
        llama_init_from_model(model.get(), cp), &llama_free);
    if (!ctx) return -6;
    for (int i = 0; i < count; i += 128) {
        const int n = count - i < 128 ? count - i : 128;
        if (cancelled.load() || llama_decode(ctx.get(), llama_batch_get_one(ids.data()+i,n))) return -7;
    }
    std::unique_ptr<struct llama_sampler, decltype(&llama_sampler_free)> sampler(
        llama_sampler_init_greedy(), &llama_sampler_free);
    if (!sampler) return -6;
    int used = 0;
    for (int i = 0; i < 256 && count+i < context; ++i) {
        if (cancelled.load()) return -7;
        auto token = llama_sampler_sample(sampler.get(), ctx.get(), -1);
        if (llama_vocab_is_eog(vocab, token)) break;
        int n = llama_token_to_piece(vocab,token,out+used,capacity-used-1,0,false);
        if (n < 0 || n >= capacity-used) return -8;
        used += n;
        if (progress && n) progress(out, used, opaque);
        if (llama_decode(ctx.get(), llama_batch_get_one(&token,1))) return -7;
    }
    out[used] = 0;
    return cancelled.load() || !used ? -7 : used;
} catch (...) { return -9; }
